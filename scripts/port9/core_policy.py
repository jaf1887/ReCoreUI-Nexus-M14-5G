"""Transform pinned CIL sources in a fresh build overlay. Never edit stock trees."""
import hashlib
from pathlib import Path
import sys

MAPPING = Path("system/system/system_ext/etc/selinux/mapping/33.0.cil")
VENDOR = Path("vendor/etc/selinux/vendor_sepolicy.cil")
PLATFORM = Path("system/system/etc/selinux/plat_sepolicy.cil")
PUBLIC = VENDOR.with_name("plat_pub_versioned.cil")
USB = b'(genfscon sysfs "/bus/usb/devices" (u object_r sysfs_ss_writable ((s0) (s0))))'
NAMES = (b"heatmap_default_33_0", b"heatmap_default_exec_33_0")


def read(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("unexpected stock source "+path.name)
    return data


def transform(mapping, vendor, platform, public):
    # DZK6 already declares telephony_prop_33_0 at mapping line 327.
    if mapping.splitlines().count(b"(typeattribute telephony_prop_33_0)") != 1:
        raise ValueError("unexpected telephony declaration")
    declarations = []
    for name in NAMES:
        line = b"(typeattribute "+name+b")"
        if line in public or line in mapping or line in vendor:
            raise ValueError("duplicate heatmap declaration")
        if mapping.splitlines().count(b"(expandtypeattribute ("+name+b") true)") != 1:
            raise ValueError("missing heatmap expansion")
        declarations.append(line)
    if vendor.count(b"\n"+USB+b"\n") != 1 or vendor.splitlines().count(USB) != 1 or platform.splitlines().count(
            USB.replace(b"sysfs_ss_writable", b"sysfs_usb")) != 1:
        raise ValueError("unexpected USB overlap")
    return (b"\n".join(declarations)+b"\n"+mapping,
            vendor.replace(b"\n"+USB+b"\n", b"\n", 1))


def target_transform(mapping, vendor, platform, public):
    # Resolve the single overlapping genfscon on the framework side.
    mapped, _ = transform(mapping, vendor, platform, public)
    donor = USB.replace(b"sysfs_ss_writable", b"sysfs_usb")
    if platform.count(donor+b"\n") != 1:
        raise ValueError("unexpected platform USB context")
    return mapped, platform.replace(donor+b"\n", b"", 1)


USB_GRANT = (b"(allow base_typeattr_221_33_0 sysfs_ss_writable "
             b"(file (ioctl read write getattr lock append map open watch watch_reads)))")


def restrict_writers(vendor):
    # Keep the existing attribute intact for all other target types and classes.
    if vendor.splitlines().count(USB_GRANT) != 1 or b"recore_usb_writers" in vendor:
        raise ValueError("unexpected DZI1 USB grant")
    limited = b"\n".join((
        b"(typeattribute recore_usb_writers)",
        b"(typeattributeset recore_usb_writers (and (base_typeattr_221_33_0) "
        b"(not (init_dev_config otapreopt_chroot))))",
        USB_GRANT.replace(b" write ", b" ").replace(b" append ", b" "),
        b"(allow recore_usb_writers sysfs_ss_writable (file (write append)))"))
    return vendor.replace(USB_GRANT, limited, 1)


def stage(root, dest, mode="trial"):
    if mode not in ("trial", "target-trial", "target-usb"):
        raise ValueError("unknown overlay mode")
    target = mode.startswith("target-")
    a, b = root/"m14-tree", root/"m17-fixed"
    vendor = read(a/VENDOR, "718bc2d8903f8c63c7a40be96076f359afa49d3a75029b041cdbe855c4d45e1a")
    mapping, changed = (target_transform if target else transform)(
        read(b/MAPPING, "03bae24b625a464e141068ff8b666f71d715064f70fd39e58b95950ed0894e05"),
        vendor,
        read(b/PLATFORM, "4f6ce8527bb38e8f2a9c859c2b24e08d5a5d8f3485fb13fdb67ef759213f263a"),
        read(a/PUBLIC, "cd14ee50cb3faf4fd3f4d4f1c9b664c4ea52f2d6fe146bcb932ad8f36d90dd7e"))
    if not target and USB in changed:
        raise ValueError("unresolved USB conflict")
    outputs = [(MAPPING, mapping), (PLATFORM if target else VENDOR, changed)]
    if mode == "target-usb":
        outputs.append((VENDOR, restrict_writers(vendor)))
    dest.mkdir()
    for path, data in outputs:
        out = dest/path
        out.parent.mkdir(parents=True)
        out.write_bytes(data)


if __name__ == "__main__":
    stage(Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:])
