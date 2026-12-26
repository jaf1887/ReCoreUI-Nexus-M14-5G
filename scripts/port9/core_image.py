"""Build a private M17 system with the M14 dm0 client and framework policy overlay."""
import json
from pathlib import Path
import sys
from avb_trial import digest
from core_policy import stage, MAPPING, PLATFORM
from metadata import inventory, stream, compare
from oem_client import APK, check, plan

SOURCE = "3845e573c60a00884ba1ec3214cf26719b014b7c24e22dd64a9ddc65858446ba"
PROPS = {"ro.build.version.incremental": "M176BXXS8DZK6", "ro.build.version.sdk": "37",
         "ro.build.version.release": "17", "ro.build.version.oneui": "90000"}


def identity(lines):
    for k, v in PROPS.items():
        if [s for s in lines if s.startswith(k+"=")] != [k+"="+v]:
            raise ValueError("unexpected donor " + k)


def assemble(root, out, verify):
    source = root/"oem-trial-1/system.source"
    if digest(source) != SOURCE:
        raise ValueError("unknown source inventory")
    data = plan(inventory(source))
    base = root/"m17-fixed/system"
    identity((base/"system/build.prop").read_text().splitlines())
    overlay = out/"overlay"
    if not verify:
        report = check(root)
        stage(root, overlay, "target-trial")
        (out/"inputs.json").write_text(json.dumps(dict(report, donor=PROPS), indent=2))
    overrides = {APK: root/"m14-tree/system"}
    for path in (MAPPING, PLATFORM):
        name = "/" + path.relative_to("system").as_posix()
        overrides[name] = overlay/"system"
        data[name] = (*data[name][:-1], digest(overlay/path))
    if verify:
        compare(data, inventory(out/"system.rebuilt"))
    else:
        stream(data, base, sys.stdout.buffer, overrides)


if __name__ == "__main__":
    if sys.argv[1] not in ("tar", "verify"):
        raise SystemExit("expected tar or verify")
    assemble(Path(sys.argv[2]).resolve(strict=True), Path(sys.argv[3]).resolve(strict=True),
             sys.argv[1] == "verify")
