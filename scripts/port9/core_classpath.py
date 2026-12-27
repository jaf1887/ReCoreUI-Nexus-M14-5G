"""Read SDK 37 classpath fragments and check the DEX providers used by Core."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
from struct import unpack_from
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from avb_trial import digest
from apex_scan import payload
from metadata import inventory
import core_art

DECLARATIONS = "56b779d893fb902838889775189dededbf0322a8308bec2ba3b2dab23c20d0a4"

REQUIRED = {
    (1, "/apex/com.android.art/javalib/core-oj.jar"): {"java/lang/Object"},
    (1, "/apex/com.android.art/javalib/core-libart.jar"): {"dalvik/system/VMRuntime"},
    (1, "/apex/com.android.i18n/javalib/core-icu4j.jar"): {"android/icu/lang/UCharacter"},
    (1, "/system/framework/framework.jar"): {
        "com/android/internal/os/ZygoteInit", "android/app/ActivityThread"},
    (2, "/system/framework/services.jar"): {
        "com/android/server/SystemServer", "com/android/server/BatteryService",
        "com/android/server/am/ActivityManagerService", "com/android/server/power/PowerManagerService"},
    (2, "/system/framework/ssrm.jar"): {"com/android/server/ssrm/SSRMUtil"},
}


def varint(data, pos):
    value = 0
    for shift in range(0, 35, 7):
        if pos >= len(data):
            break
        b = data[pos]
        pos += 1
        value |= (b & 127) << shift
        if b < 128 and value < 1 << 32:
            return value, pos
    raise ValueError("invalid varint")


def fields(data):
    pos = 0
    while pos < len(data):
        key, pos = varint(data, pos)
        value, pos = varint(data, pos)
        if key & 7 == 2:
            end = pos + value
            if end > len(data):
                raise ValueError("truncated classpath field")
            value, pos = data[pos:end], end
        elif key & 7:
            raise ValueError("unsupported classpath encoding")
        yield key, value


def entries(data, boot, sdk=37):
    for tag, message in fields(data):
        if tag != 10:
            raise ValueError("unknown classpath message")
        row = {}
        for key, value in fields(message):
            if key in row or key not in (10, 16, 26, 34):
                raise ValueError("unexpected classpath field")
            row[key] = value
        path = row.get(10, b"").decode()
        kind = row.get(16)
        if kind not in ((1, 3) if boot else (2, 4)) or not re.fullmatch(
                r"/(?:system/framework|apex/[\w.]+/javalib)/[\w.-]+\.jar", path
        ) or ".." in path:
            raise ValueError("invalid classpath entry " + path)
        if int(row.get(26) or 0) <= sdk <= int(row.get(34) or 10000):
            yield kind, path


def classes(data):
    # DEX 041 offsets are container-relative even for later headers.
    def u32(offset):
        if offset + 4 > len(data):
            raise ValueError("DEX offset outside container")
        return unpack_from("<I", data, offset)[0]

    offset = 0
    result = set()
    if not data:
        raise ValueError("empty DEX")
    while offset < len(data):
        magic = data[offset:offset+8]
        if not re.fullmatch(rb"dex\n0(?:35|37|38|39|40|41)\x00", magic):
            raise ValueError("unsupported DEX")
        size, header = u32(offset+32), u32(offset+36)
        if size < header or offset + size > len(data):
            raise ValueError("bad DEX length")
        if magic[4:7] == b"041":
            if header != 120 or u32(offset+112) != len(data) or u32(offset+116) != offset:
                raise ValueError("bad DEX container geometry")
        elif offset or header != 112 or size != len(data):
            raise ValueError("unexpected standalone DEX layout")
        strings, types, defs = [u32(offset+i) for i in (60, 68, 100)]
        count = u32(offset+96)
        if not count or defs + 32*count > len(data):
            raise ValueError("bad class table")
        for i in range(count):
            t = u32(defs+32*i)
            if t >= u32(offset+64):
                raise ValueError("bad type index")
            s = u32(types+4*t)
            if s >= u32(offset+56):
                raise ValueError("bad string index")
            _, start = varint(data, u32(strings+4*s))
            name = bytes(data[start:data.index(b"\0", start)])
            if not name.startswith(b"L") or not name.endswith(b";") or name in result:
                raise ValueError("invalid or duplicate class")
            result.add(name)
        offset += size
    return result


def check_payloads(system, modules):
    # Compare the cached APEX files with the actual inventory-pinned containers.
    with tempfile.TemporaryDirectory() as tmp:
        image = Path(tmp)/"payload.img"
        for src, files in modules.items():
            image.write_bytes(payload(system/src[1:])[0])
            for rel, file in files.items():
                if not re.fullmatch(r"(?:etc/classpaths/[\w.]+\.pb|javalib/[\w.-]+\.jar)", rel):
                    raise ValueError("unexpected APEX member")
                raw = subprocess.check_output(["debugfs", "-R", "cat /"+rel, image],
                                              stderr=subprocess.PIPE)
                if not raw or sha256(raw).hexdigest() != digest(file):
                    raise ValueError("APEX extraction mismatch " + src + "/" + rel)


def system_provider(system, path, records, checked):
    file = system/path[1:]
    if not file.resolve(strict=True).is_relative_to(system) or file.parent.resolve() != file.parent:
        raise ValueError("external or redirected Core path " + path)
    mode, *_, expected = records[path]
    if stat.S_ISLNK(mode):
        # Both DZK6 ISAs link to one VDEX in the parent framework directory.
        if (not re.fullmatch(r"/system/framework/arm(?:64)?/boot[\w.-]*\.vdex", path)
                or not file.is_symlink() or str(file.readlink()) != "../"+file.name
                or sha256(bytes(file.readlink())).hexdigest() != expected):
            raise ValueError("unexpected Core VDEX link " + path)
        target = "/system/framework/"+file.name
        return system_provider(system, target, records, checked)
    if not stat.S_ISREG(mode) or file.is_symlink() or not file.is_file():
        raise ValueError("invalid Core file type " + path)
    if path not in checked:
        if digest(file) != expected:
            raise ValueError("Core inventory mismatch " + path)
        checked.add(path)
    return file


def audit(root, data):
    system, apex = root/"m17-fixed/system", root/"m17-fixed-apex-check"
    records = inventory(data/"system.rebuilt")
    active = {}
    for item in ET.parse(apex/"apex-info-list.xml").getroot():
        if item.get("isActive") == "true" and item.get("isFactory") == "true":
            name = item.attrib["moduleName"]
            if name in active:
                raise ValueError("ambiguous APEX " + name)
            active[name] = item.attrib["preinstalledModulePath"]
    checked = set()
    modules = {}

    def provider(path):
        if path.startswith("/apex/"):
            name = path.split("/")[2]
            src = active[name]
            if not re.fullmatch(r"/system/apex/[\w.-]+", src):
                raise ValueError("unexpected APEX source")
            provider(src)
            file = apex/path[6:]
            if not file.resolve(strict=True).is_relative_to(apex):
                raise ValueError("external APEX file")
            modules.setdefault(src, {})[path.split("/", 3)[3]] = file
            return file
        return system_provider(system, path, records, checked)

    paths = ["/system/etc/classpaths/"+f for f in ("bootclasspath.pb", "systemserverclasspath.pb")]
    paths += sorted("/apex/"+p.relative_to(apex).as_posix() for p in apex.glob("*/etc/classpaths/*.pb"))
    selected = []
    boot_order = []
    for path in paths:
        rows = list(entries(provider(path).read_bytes(), path.endswith("/bootclasspath.pb")))
        selected.extend(rows)
        if path.startswith("/apex/com.android.art/"):
            boot_order[0:0] = rows
        else:
            boot_order.extend(rows)
    if len(set(selected)) != len(selected) or REQUIRED.keys() - set(selected):
        raise ValueError("duplicate or missing critical classpath provider")
    signature = sha256(json.dumps(selected).encode()).hexdigest()
    if signature != DECLARATIONS or len(paths) != 54:
        raise ValueError("unexpected DZK6 classpath declaration set")
    jars = {path for _, path in selected}
    for path in sorted(jars):
        with ZipFile(provider(path)) as jar:
            dex = [n for n in jar.namelist() if re.fullmatch(r"classes\d*\.dex", n)]
            if "classes.dex" not in dex or len(dex) != len(set(dex)):
                raise ValueError("invalid DEX inventory " + path)
            definitions = set()
            for name in dex:
                definitions.update(classes(jar.read(name)))
            for (_, owner), names in REQUIRED.items():
                if owner == path and any(("L"+n+";").encode() not in definitions for n in names):
                    raise ValueError("missing startup class " + path)
    check_payloads(system, modules)
    art = core_art.audit(root, boot_order, provider, records)
    return dict(art=art, fragments=len(paths), jars=len(jars), groups=dict(Counter(k for k, _ in selected)),
                apex_containers=len(modules), apex_files=sum(map(len, modules.values())),
                critical_classes=sum(map(len, REQUIRED.values())), runtime_verified=False,
                declarations_sha256=signature)


if __name__ == "__main__":
    print(json.dumps(audit(*(Path(x).resolve() for x in sys.argv[1:])), indent=2))
