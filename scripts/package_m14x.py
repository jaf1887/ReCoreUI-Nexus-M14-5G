"""Create a local DZI1 development ZIP only after the stock module ABI check."""
import gzip
import json
import hashlib
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from check_release_abi import audit

AK3 = "41f04bdb4ee30a44e429c2c1131d5e8bb32b15f1"
SOURCE = "906601a25962356b037817ed5deaa483b44b9233"
RC3 = "239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb"
TEMPLATE = Path(__file__).resolve().parents[1]/"kernel/m14x/anykernel.sh"


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args])


def image_bytes(work):
    for tree, pin in (("bakasu", RC3), ("samsung", SOURCE), ("ak3", AK3)):
        if git(work/tree, "rev-parse", "HEAD").decode().strip() != pin:
            raise ValueError("unexpected revision "+tree)
    if (work/"samsung/drivers/kernelsu").resolve(strict=True) != (work/"bakasu/kernel").resolve():
        raise ValueError("incorrect source link")
    if git(work/"bakasu", "diff", "HEAD", "--name-only"):
        raise ValueError("BakaSU source changed")
    image = (work/"out/arch/arm64/boot/Image").read_bytes()
    if not 0 < len(image) < 64*1024**2-65536 or b"Linux version 5.15.211-" not in image:
        raise ValueError("unexpected image size or version")
    config = gzip.decompress(image.split(b"IKCFG_ST", 1)[1].split(b"IKCFG_ED", 1)[0])
    if config != (work/"out/.config").read_bytes():
        raise ValueError("embedded configuration mismatch")
    for item in ("ARM64", "ARCH_EXYNOS", "MODVERSIONS", "MODULES", "CFI_CLANG",
                 "SECURITY_SELINUX", "KSU", "KSU_TRACEPOINT_HOOK"):
        if ("CONFIG_"+item+"=y").encode() not in config.splitlines():
            raise ValueError("missing configuration "+item)
    for item in ("KSU_SUSFS", "KSU_DISABLE_POLICY", "KSU_DEBUG", "SECURITY_SELINUX_DISABLE",
                 "SECURITY_SELINUX_BOOTPARAM", "KSU_MULTI_MANAGER_SUPPORT"):
        if ("CONFIG_"+item+"=y").encode() in config.splitlines():
            raise ValueError("unapproved configuration "+item)
    return image


def package(work, stock, output):
    data = image_bytes(work)
    report = audit(stock, work/"out")
    if report["incompatible"]:
        raise ValueError(report)
    script = TEMPLATE.read_text().encode().replace(b"@IMAGE_SHA256@", hashlib.sha256(data).hexdigest().encode())
    subprocess.run(["sh", "-n"], input=script, check=True)
    files = {"Image":data, "anykernel.sh":script}
    for path in git(work/"ak3", "ls-tree", "-r", "--name-only", AK3, "tools", "META-INF", "LICENSE").decode().splitlines():
        files[path] = git(work/"ak3", "show", AK3+":"+path)
    if not {"LICENSE", "META-INF/com/google/android/update-binary", "tools/ak3-core.sh",
            "tools/magiskboot", "tools/busybox"} <= files.keys():
        raise ValueError("missing AnyKernel3 files")
    config = (work/"out/.config").read_bytes().splitlines()
    bbr = b"CONFIG_TCP_CONG_BBR=y" in config
    if bbr and b'CONFIG_DEFAULT_TCP_CONG="cubic"' not in config:
        raise ValueError("BBR profile must retain CUBIC as default")
    report.update(image_sha256=hashlib.sha256(data).hexdigest(), bbr_available=bbr,
                  source=SOURCE, bakasu=RC3, anykernel=AK3)
    write_package(files, output, bbr)
    evidence = output/"DZI1-module-report.json"
    evidence.write_bytes((json.dumps(report, indent=2, sort_keys=True)+"\n").encode())
    with (output/"SHA256SUMS").open("a") as sums:
        sums.write(hashlib.sha256(evidence.read_bytes()).hexdigest()+"  "+evidence.name+"\n")
    print(report)


def write_package(files, output, bbr=False):
    output.mkdir(parents=True, exist_ok=False)
    suffix = "-bbr" if bbr else ""
    archive = output/f"Nexus-M14x-DZI1-5.15.211-rc3-r2{suffix}-development.zip"
    with ZipFile(archive, "x") as z:
        for path, payload in sorted(files.items()):
            info = ZipInfo(path)
            info.create_system = 3
            info.external_attr = (0o100644 if path in ("Image", "LICENSE") else 0o100755) << 16
            z.writestr(info, payload, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(archive) as z:
        if z.testzip() or any(z.read(k) != v for k,v in files.items()):
            raise ValueError("archive verification failed")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (output/"SHA256SUMS").write_text(f"{digest}  {archive.name}\n")
    print(archive, digest)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--from-reviewed":
        source = Path(sys.argv[2])
        data = source.read_bytes()
        if hashlib.sha256(data).hexdigest() != "d4aefee77ea8b2030431a0753eb50fd2eb268b8f23796a8cb59857ff4b792b3e":
            raise ValueError("requires reviewed Nexus DZI1 development ZIP")
        from io import BytesIO
        with ZipFile(BytesIO(data)) as old:
            files = {name: old.read(name) for name in old.namelist()}
        digest = hashlib.sha256(files["Image"]).hexdigest()
        files["anykernel.sh"] = TEMPLATE.read_text().encode().replace(b"@IMAGE_SHA256@", digest.encode())
        subprocess.run(["sh", "-n"], input=files["anykernel.sh"], check=True)
        write_package(files, Path(sys.argv[3]))
    else:
        package(*(Path(p).resolve() for p in sys.argv[1:]))
