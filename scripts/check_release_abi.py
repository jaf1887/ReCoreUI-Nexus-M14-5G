"""Read-only M146B DZI1 module ABI check for release 483961387. Never loads modules."""
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import zipfile


def pinned(data, digest):
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("unreviewed image or package")
    return data


def exports(image, start, end, count):
    if image[56:60] != b"ARMd" or end-start != count*12:
        raise ValueError("unexpected arm64 export layout")
    names = []
    for pos in range(start, end, 12):
        addr = pos+4+struct.unpack_from("<i", image, pos+4)[0]
        if not end+4*count <= addr < len(image):
            raise ValueError("invalid symbol pointer")
        name = image[addr:addr+256].partition(b"\0")[0]
        if not re.fullmatch(rb"[A-Za-z0-9_]{1,255}", name):
            raise ValueError("invalid symbol")
        names.append(name)
    if len(set(names)) != count or sum(a >= b for a, b in zip(names, names[1:])) != 1:
        raise ValueError("unexpected PREL32 export groups")
    return dict(zip(names, struct.unpack_from(f"<{count}I", image, end)))


def compiled(out):
    # Cross-check the actual arm64 Image, not only the text build outputs.
    symbols = {}
    for row in (out/"System.map").read_text().splitlines():
        address, _, name = row.split(maxsplit=2)
        if name in ("_text", "__start___ksymtab", "__stop___ksymtab_gpl", "__start___kcrctab"):
            if name in symbols:
                raise ValueError("duplicate boundary")
            symbols[name] = int(address, 16)
    start = symbols["__start___ksymtab"] - symbols["_text"]
    end = symbols["__stop___ksymtab_gpl"] - symbols["_text"]
    if end != symbols["__start___kcrctab"] - symbols["_text"] or not 0 < start < end:
        raise ValueError("unexpected CRC layout")
    image = (out/"arch/arm64/boot/Image").read_bytes()
    table = exports(image, start, end, (end-start)//12)
    expected = {name: int(crc, 16) for crc, name, owner, *_ in
                (line.split() for line in (out/"Module.symvers").read_bytes().splitlines())
                if owner == b"vmlinux"}
    if table != expected:
        raise ValueError("Image and Module.symvers disagree")
    return table


def audit(root, archive):
    if archive.is_dir():
        return compare(root, compiled(archive))

    data = archive.read_bytes()
    if hashlib.sha256(data).hexdigest() == "2c0b01c3562fd56c882f55708231c9db0d4dc06b3549cb5c078336ffce3cf58f":
        with zipfile.ZipFile(archive) as z:
            image = pinned(z.read("Image"), "864f311c4a871fc298c8c161273ed15daf5f6201d7d6d4226c2f8dde465e2b41")
            installer = z.read("anykernel.sh").splitlines()
        result = compare(root, exports(image, 0x222cdd8, 0x225ad20, 15686))
        result["installer_device_check"] = b"do.devicecheck=1" in installer
        return result

    pinned(data, "bce1e627312e5891fbf5a84a4d88f52adacf1662cb4b534ef1b1c1e8270a27ad")
    with zipfile.ZipFile(archive) as z:
        image = pinned(z.read("./Image"), "58f9468e3d6c6632bf85bf8151b861f166c34b83db2f2d223983c972cb4f2fb1")
        installer = z.read("./anykernel.sh").splitlines()
    result = compare(root, exports(image, 0x222cf18, 0x225ae60, 15686))
    result["installer_device_check"] = b"do.devicecheck=1" in installer
    return result


def compare(root, candidate):
    boot = pinned((root/"boot-f/boot.img").read_bytes(),
                  "c273ebc54038e9eb6cec23fd7d8c155dcd2579659fe6fa5ab5c5435a503ea865")
    stock = exports(boot[4096:], 0x1b64038, 0x1b7bbdc, 8099)
    modules = sorted((root/"stock-f-modules/lib/modules").glob("*.ko"))
    modules += sorted((root/"m14-tree/vendor_dlkm/lib/modules").glob("*.ko"))
    if len(modules) != 297:
        raise ValueError("expected full stock module inventory")
    failed, missing, mismatches = [], set(), set()
    records = 0
    for path in modules:
        rows = subprocess.check_output(["modprobe", "--dump-modversions", str(path)]).splitlines()
        refs = {name: int(crc, 16) for crc, name in (row.split() for row in rows)}
        if b"module_layout" not in refs:
            raise ValueError("missing module version data")
        bad = False
        for name in refs.keys() & stock.keys():
            if refs[name] != stock[name]:
                raise ValueError("DZI1 control failed")
            records += 1
            if name not in candidate:
                missing.add(name)
                bad = True
            elif candidate[name] != refs[name]:
                mismatches.add(name)
                bad = True
        if bad:
            failed.append(path.name)
    if records != 13633:
        raise ValueError("stock import count changed")
    return dict(candidate_exports=len(candidate), checked=len(modules), stock_records=records, incompatible=len(failed),
                absent_exports=len(missing), mismatched_exports=len(mismatches),
                stock_layout=hex(stock[b"module_layout"]), candidate_layout=hex(candidate[b"module_layout"]),
                physical_boot_verified=False)


if __name__ == "__main__":
    report = audit(Path(sys.argv[1]), Path(sys.argv[2]))
    print(json.dumps(report, indent=2))
    sys.exit(2 if report["incompatible"] or report.get("installer_device_check") is False else 0)
