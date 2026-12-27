"""Check normal boot and recovery metadata against the private Core partition mix."""
from contextlib import redirect_stdout
from hashlib import sha256
import json
from pathlib import Path
import stat
import sys

from avb_trial import digest, inventory as avb_inventory
from csc_mounts import PINS, fragment, member
from logical_avb import EXPECTED, descriptors, load
from metadata import inventory

STOCK = "2704e75ed3a66b7074d9338bc213cb5f0e1c4403afa3cf0c1c3a8478966a3744"
TEST = "bbb362af76347e7f3161ff24ef5437a95c81bb6cacb628c36bd53626dac1fd65"


def erofs(text):
    result = {}
    for line in text.splitlines():
        fields = line.partition("#")[0].split()
        if len(fields) < 3 or fields[2] != "erofs":
            continue
        name, dest, _, mode, options = fields
        flags = options.split(",")
        avb = [f for f in flags if f == "avb" or f.startswith("avb=")]
        if (name in result or dest != "/"+name or mode != "ro" or len(avb) != 1
                or not {"first_stage_mount", "logical"} <= set(flags)):
            raise ValueError("invalid EROFS entry " + name)
        result[name] = avb[0]
    return result


def routes(normal, recovery, records):
    a, b = erofs(normal), erofs(recovery)
    if (a.keys() != EXPECTED or b.keys() != EXPECTED | {"system_ext"}
            or a["system"] != "avb=vbmeta_system" or b["system"] != "avb=vbmeta"):
        raise ValueError("unexpected DZI1 AVB mount route")
    link = records["/system_ext"]
    if (not stat.S_ISLNK(link[0]) or link[-1] != sha256(b"/system/system_ext").hexdigest()
            or not stat.S_ISDIR(records["/system/system_ext"][0])
            or not stat.S_ISREG(records["/system/system_ext/priv-app/SystemUI/SystemUI.apk"][0])):
        raise ValueError("incomplete embedded system_ext")
    return dict(normal=a["system"], recovery=b["system"], recovery_only_logical=["system_ext"])


def match(root, child, stock, footers, *, core03=False):
    if root != child or root[0] != TEST or stock[0] != STOCK:
        raise ValueError("unexpected signing identities or conflicting boot metadata")
    if any(keys != EXPECTED for keys in (root[1].keys(), stock[1].keys(), footers.keys())):
        raise ValueError("missing logical partition")
    for name, value in root[1].items():
        changed = name == "system" or (core03 and name == "product")
        if changed != (value != stock[1][name]):
            raise ValueError("unexpected descriptor delta " + name)
        if footers[name] != (TEST if changed else STOCK, {name: value}):
            raise ValueError("wrong signed footer " + name)


def audit(base, data, *, core03=False):
    signed, lp = data/"signed", base/"m14-lp"
    boot = base/"avb-f"
    for name in ("vendor_boot", "recovery", "vbmeta"):
        if digest(boot/(name+".img")) != PINS[name]:
            raise ValueError("wrong stock image " + name)
    normal = fragment((boot/"vendor_boot.img").read_bytes())
    recovery = fragment((boot/"recovery.img").read_bytes(), True)
    mounts = routes(member(normal, "first_stage_ramdisk/fstab.s5e8535"),
                    member(recovery, "system/etc/recovery.fstab"), inventory(data/"system.rebuilt"))
    tool = load(base/"avbtool.py")
    stock = descriptors(tool, boot/"vbmeta.img")
    if descriptors(tool, lp/"vbmeta_system.img") != stock:
        raise ValueError("stock system metadata mismatch")
    for src in (boot/"vbmeta.img", lp/"vbmeta_system.img"):
        if avb_inventory(tool, src, core03=core03) != avb_inventory(tool, signed/src.name, core03=core03):
            raise ValueError("changed rollback fields or unrelated descriptors")
    changed = {"system", "product"} if core03 else {"system"}
    footers = {n: descriptors(tool, (signed if n in changed else lp)/(n+".img"))
               for n in sorted(EXPECTED)}
    match(descriptors(tool, signed/"vbmeta.img"), descriptors(tool, signed/"vbmeta_system.img"),
          stock, footers, core03=core03)
    image = tool.ImageHandler(str(signed/"vbmeta.img"), read_only=True)
    _, _, entries, _ = tool.Avb()._parse_image(image)
    boot_parts = ["boot", "init_boot", "vendor_boot", "recovery"]
    for name in boot_parts:
        desc, = [d for d in entries if isinstance(d, tool.AvbHashDescriptor)
                 and d.partition_name == name]
        with redirect_stdout(sys.stderr):
            if desc.flags or not desc.verify(str(boot), ".img", {}, image, False):
                raise ValueError("boot image mismatch " + name)
    return dict(mounts=mounts, matched_boot_hashes=boot_parts,
                matched_footers=sorted(footers), stock_signer_matches=False,
                bootloader_acceptance_verified=False, recovery_verified=False, flashable=False)


if __name__ == "__main__":
    print(json.dumps(audit(*map(Path, sys.argv[1:])), indent=2))
