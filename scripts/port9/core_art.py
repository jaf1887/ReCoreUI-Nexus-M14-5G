"""Cross-check DZK6 ART 119, OAT 275 and VDEX 027 against the Core JARs."""
from pathlib import PurePosixPath
from struct import unpack_from
from zipfile import ZipFile

APPS = (
    "system_ext/priv-app/SystemUI", "priv-app/SecSettings",
    "priv-app/SecSetupWizard_Global", "priv-app/TouchWizHome_2017",
)


def word(data, offset):
    if offset < 0 or offset + 4 > len(data):
        raise ValueError("truncated ART record")
    return unpack_from("<I", data, offset)[0]


def jar_records(path, file):
    result = []
    with ZipFile(file) as jar:
        i = 1
        while True:
            name = "classes.dex" if i == 1 else f"classes{i}.dex"
            if name not in jar.namelist():
                break
            data = jar.read(name)
            pos = 0
            while pos < len(data):
                size = word(data, pos+32)
                if size < 112 or pos+size > len(data):
                    raise ValueError("bad DEX length " + path)
                # A DEX 041 ZIP entry may hold several logical DEX files.
                suffix = f"!classes{len(result)+1}.dex" if result else ""
                result.append(((path+suffix).encode(), data[pos:pos+8], jar.getinfo(name).CRC,
                               data[pos+12:pos+32]))
                pos += size
            i += 1
    if not result:
        raise ValueError("missing DEX " + path)
    return result


def check_vdex(data, expected):
    if data[:8] != b"vdex027\0" or word(data, 8) != 4 or word(data, 12) != 0:
        raise ValueError("unexpected VDEX header")
    start, size = word(data, 16), word(data, 20)
    if start != 60 or size != 4*len(expected) or any(
            word(data, start+4*i) != entry[2] for i, entry in enumerate(expected)):
        raise ValueError("VDEX checksum table mismatch")


def oat_header(data, arch):
    elf, machine, isa = {"arm": (1, 40, 3), "arm64": (2, 183, 2)}[arch]
    if (data[:6] != b"\x7fELF"+bytes([elf, 1]) or data[18:20] != bytes([machine, 0])):
        raise ValueError("wrong OAT ELF architecture")
    oat = data[data.index(b"oat\n275\0"):]
    if word(oat, 12) != isa or not word(oat, 20):
        raise ValueError("wrong OAT ISA or empty DEX table")
    size = word(oat, 68)
    if 72+size > len(oat):
        raise ValueError("truncated OAT properties")
    return oat, oat[72:72+size].split(b"\0")


def check_oat(data, arch, expected):
    oat, fields = oat_header(data, arch)
    if word(oat, 20) != len(expected):
        raise ValueError("wrong OAT DEX count")
    pos = word(oat, 24)
    for location, magic, crc, signature in expected:
        length = word(oat, pos)
        pos += 4
        if oat[pos:pos+length] != location:
            raise ValueError("OAT location mismatch " + location.decode())
        pos += length
        if (oat[pos:pos+8] != magic or word(oat, pos+8) != crc
                or oat[pos+12:pos+32] != signature or pos+72 > len(oat)):
            raise ValueError("OAT DEX mismatch " + location.decode())
        pos += 72
    return word(oat, 8), fields


def require_field(fields, key, value):
    if fields.count(key) != 1 or fields[fields.index(key)+1:fields.index(key)+2] != [value]:
        raise ValueError("unexpected compiled " + key.decode())


def audit(root, paths, provider, records):
    props = []
    for tree in ("m14-tree", "m17-fixed"):
        lines = (root/tree/"vendor/build.prop").read_text().splitlines()
        props.append(sorted(x for x in lines if x.startswith(
            ("dalvik.vm.isa.", "ro.vendor.product.cpu.abilist", "ro.zygote="))))
    if props[0] != props[1] or len(props[0]) != 8 or "ro.zygote=zygote64_32" not in props[0]:
        raise ValueError("vendor runtime architecture mismatch")
    boot = [p for k, p in paths if k == 1]
    server = [p for k, p in paths if k == 2 and p.startswith("/system/")]
    jars = {p: jar_records(p, provider(p)) for p in boot+server}
    summary = {}
    for arch in ("arm", "arm64"):
        checks = []
        count = 0
        for i, path in enumerate(boot[:18]):
            name = "boot" if not i else "boot-"+PurePosixPath(path).stem
            base = "/system/framework/"+arch+"/"+name
            group = [path] if i < 17 else boot[17:]
            expected = [item for p in group for item in jars[p]]
            count += len(expected)
            check_vdex(provider(base+".vdex").read_bytes(), expected)
            checksum, fields = check_oat(provider(base+".oat").read_bytes(), arch, expected)
            art = provider(base+".art").read_bytes()
            if art[:8] != b"art\n119\0" or word(art, 28) != checksum:
                raise ValueError("ART/OAT header mismatch " + base)
            if i in (0, 17):
                components = 17 if i == 0 else len(group)
                if word(art, 12) != components:
                    raise ValueError("wrong boot image component count")
                require_field(fields, b"bootclasspath", ":".join(boot[:17]).encode())
                if i:
                    require_field(fields, b"bootclasspath-checksums", checks[0].encode())
                checks.append(f"i;{components}/{word(art,24):08x}")
        summary[arch] = dict(boot_dex=count, image_checks=checks)
    prior = []
    for path in server:
        base = "/system/framework/oat/arm64/"+PurePosixPath(path).stem
        check_vdex(provider(base+".vdex").read_bytes(), jars[path])
        _, fields = check_oat(provider(base+".odex").read_bytes(), "arm64", jars[path])
        require_field(fields, b"classpath", ("PCL["+":".join(prior)+"]").encode())
        # Each pinned platform server JAR uses a single ZIP DEX entry,
        # including services.jar with two logical DEX 041 sections.
        if len({item[2] for item in jars[path]}) != 1:
            raise ValueError("unexpected server JAR container layout")
        prior.append(f"{path}*{jars[path][0][2] ^ 1}")
    for arch in summary:
        summary[arch]["preopts"] = 0
    for path in sorted(records):
        if path.endswith(".odex"):
            arch = PurePosixPath(path).parent.name
            _, fields = oat_header(provider(path).read_bytes(), arch)
            require_field(fields, b"bootclasspath", ":".join(boot).encode())
            require_field(fields, b"bootclasspath-checksums",
                          ":".join(summary[arch]["image_checks"]).encode())
            summary[arch]["preopts"] += 1
    app_dex = {}
    for folder in APPS:
        name = PurePosixPath(folder).name
        path = f"/system/{folder}/{name}.apk"
        expected = jar_records(path, provider(path))
        base = f"/system/{folder}/oat/arm64/{name}"
        check_oat(provider(base+".odex").read_bytes(), "arm64", expected)
        check_vdex(provider(base+".vdex").read_bytes(), expected)
        app_dex[name] = len(expected)
    return dict(abis=summary, server_preopts=len(server), boot_jars=len(boot),
                app_dex=app_dex, runtime_verified=False)
