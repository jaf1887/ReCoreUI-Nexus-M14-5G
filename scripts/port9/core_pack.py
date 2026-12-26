"""Assemble private Core images from a checked data image, with no device access."""
import json
import os
from pathlib import Path
import shutil
import stat
import sys

import avb_trial
from core_image import assemble
from metadata import inventory
from super_trial import build

KEY_ID = "bbb362af76347e7f3161ff24ef5437a95c81bb6cacb628c36bd53626dac1fd65"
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


def pack(root, data, key):
    signed, output = data/"signed", data/"layout"
    if output.exists() or signed.exists():
        raise ValueError("use a fresh output, preserve earlier trials")
    if shutil.disk_usage(data).free < 16 << 30:
        raise ValueError("insufficient free space for private images")
    assemble(root, data, True)
    count = startup(inventory(data/"system.rebuilt"),
                    (root/"m14-tree/vendor/build.prop").read_text().splitlines())
    image = data/"system.img"
    sha = avb_trial.digest(image)
    if (data/"SHA256SUMS").read_text().split() != [sha, "system.img"]:
        raise ValueError("missing or invalid data image checksum")
    os.environ["PATH"] = str(root/"ota17174557/bin") + os.pathsep + os.environ["PATH"]
    avb_trial.trial(root, signed, key, image, sha)
    trial = json.loads((signed/"trial.json").read_text())
    if trial["test_key_sha256"] != KEY_ID:
        raise ValueError("unexpected test key")
    build(root, signed, output)
    report = json.loads((output/"readback.json").read_text())
    report.update(data_sha256=sha, startup_entries=count, hardware_verified=False,
                  profile="Core", target="M146BXXSFDZI1", system="M176BXXS8DZK6")
    (data/"core.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    pack(*(Path(x).resolve(strict=True) for x in sys.argv[1:]))
