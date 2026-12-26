"""Assemble private Core images from a checked data image, with no device access."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import sys

import avb_trial
import core_boot
import core_classpath
import core_init
from csc_mounts import PINS, fragment, member
from logical_avb import EXPECTED
from core_image import assemble
from metadata import inventory
from super_trial import build

BIN = ("init", "app_process32", "app_process64", "servicemanager", "surfaceflinger", "vold")
FILES = ("etc/init/hw/init.rc", "etc/init/hw/init.zygote64.rc", "etc/init/hw/init.zygote64_32.rc",
         "lib/libandroid_runtime.so", "lib64/libandroid_runtime.so", "framework/services.jar",
         "framework/framework.jar", "framework/framework-res.apk", "framework/ssrm.jar",
         "apex/com.android.runtime.apex", "apex/com.google.android.art_compressed.apex",
         "apex/com.google.android.permission_compressed.apex", "apex/com.android.i18n.apex",
         "priv-app/TouchWizHome_2017/TouchWizHome_2017.apk", "priv-app/SecSettings/SecSettings.apk",
         "priv-app/SettingsProvider/SettingsProvider.apk", "priv-app/SecSetupWizard_Global/SecSetupWizard_Global.apk",
         "system_ext/priv-app/SystemUI/SystemUI.apk")


def startup(records, vendor):
    if [v for v in vendor if v.startswith("ro.zygote=")] != ["ro.zygote=zygote64_32"]:
        raise ValueError("unexpected vendor zygote")
    paths = ["bin/"+b for b in BIN] + list(FILES)
    for name in paths:
        mode = records.get("/system/"+name, (0,))[0]
        if not stat.S_ISREG(mode) or (name.startswith("bin/") and not mode & 0o111):
            raise ValueError("missing startup component or incorrect mode " + name)
    return len(paths)


FSTAB_SHA = "2745dc57ac73c5938d18ce830b40cf82c881d4f04dca918c7fd8cd69a0467c64"


def mount_table(text):
    rows = [line.partition("#")[0].split() for line in text.splitlines()]
    norm = "\n".join(" ".join(row) for row in rows if row)
    if hashlib.sha256(norm.encode()).hexdigest() != FSTAB_SHA:
        raise ValueError("changed DZI1 mount or encryption configuration")
    found = set()
    for row in rows:
        if len(row) != 5 or row[2] != "erofs" or row[0] not in EXPECTED:
            continue
        name, dest, _, options, flags = row
        avb = "avb=vbmeta_system" if name in ("system", "vendor") else "avb"
        if (dest != "/"+name or options != "ro" or name in found or
                not {"logical", "first_stage_mount", avb} <= set(flags.split(","))):
            raise ValueError("unexpected logical partition " + name)
        found.add(name)
    if found != EXPECTED:
        raise ValueError("incomplete EROFS mount set")
    return sorted(found)


def first_stage(root):
    raw = (root/"avb-f/vendor_boot.img").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS["vendor_boot"]:
        raise ValueError("unexpected DZI1 vendor boot image")
    archive = fragment(raw)
    for path in ("fstab.s5e8535", "first_stage_ramdisk/fstab.s5e8535"):
        mount_table(member(archive, path))
    return mount_table((root/"m14-tree/vendor/etc/fstab.s5e8535").read_text())


def pack(root, data, key):
    signed, output = data/"signed", data/"layout"
    if output.exists() or signed.exists():
        raise ValueError("use a fresh output, preserve earlier trials")
    if shutil.disk_usage(data).free < 16 << 30:
        raise ValueError("insufficient free space for private images")
    mounts = first_stage(root)
    assemble(root, data, True)
    init = core_init.audit(root, data)["summary"]
    classpath = core_classpath.audit(root, data)
    count = startup(inventory(data/"system.rebuilt"),
                    (root/"m14-tree/vendor/build.prop").read_text().splitlines())
    image = data/"system.img"
    sha = avb_trial.digest(image)
    if (data/"SHA256SUMS").read_text().split() != [sha, "system.img"]:
        raise ValueError("missing or invalid data image checksum")
    os.environ["PATH"] = str(root/"ota17174557/bin") + os.pathsep + os.environ["PATH"]
    avb_trial.trial(root, signed, key, image, sha)
    trial = json.loads((signed/"trial.json").read_text())
    if trial["test_key_sha256"] != core_boot.TEST:
        raise ValueError("unexpected test key")
    chain = core_boot.audit(root, data)
    build(root, signed, output)
    report = json.loads((output/"readback.json").read_text())
    report.update(classpath=classpath, init_graph=init, boot_metadata=chain, first_stage_erofs=mounts,
                  data_sha256=sha, startup_entries=count, hardware_verified=False,
                  profile="Core", target="M146BXXSFDZI1", system="M176BXXS8DZK6")
    (data/"core.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    pack(*(Path(x).resolve(strict=True) for x in sys.argv[1:]))
