"""Read-only triage of Revamp 8.5 candidates; never patches or approves firmware."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

LIMIT = 64 << 20
PIN = "222079cd19ef9878b4bb1dc030852c5fc9c62069"


def read(path):
    if not path.is_file() or path.is_symlink() or path.stat().st_size > LIMIT:
        raise ValueError("expected a bounded regular file: " + str(path))
    return path.read_bytes()


def module_review(path):
    """Recognise instruction sites in an extracted uncompressed ARM64 relocatable module."""
    data = read(path)
    if (len(data) < 64 or data[:6] != b"\x7fELF\x02\x01"
            or struct.unpack_from("<HH", data, 16) != (1, 183)):
        raise ValueError("expected little-endian ARM64 ELF relocatable module")
    shoff = struct.unpack_from("<Q", data, 40)[0]
    entsize, count = struct.unpack_from("<HH", data, 58)
    if entsize != 64 or not count or shoff < 64 or shoff + count * 64 > len(data):
        raise ValueError("unsupported ELF section table")
    sections = [struct.unpack_from("<IIQQQQIIQQ", data, shoff + i * 64) for i in range(count)]

    def section(i):
        if not 0 < i < count:
            raise ValueError("invalid section index")
        s = sections[i]
        if s[1] == 8 or s[4] + s[5] > len(data):
            raise ValueError("invalid file-backed section")
        return s, data[s[4]:s[4] + s[5]]

    hits = []
    for i, s in enumerate(sections):
        if s[1] != 2:  # SHT_SYMTAB
            continue
        _, symbols = section(i)
        strings, names = section(s[6])
        if strings[1] != 3 or s[9] != 24 or len(symbols) % 24:
            raise ValueError("invalid symbol table")
        for at in range(0, len(symbols), 24):
            name, info, _, idx, value, size = struct.unpack_from("<IBBHQQ", symbols, at)
            if name >= len(names):
                raise ValueError("invalid symbol name")
            end = names.find(b"\0", name)
            if end < 0:
                raise ValueError("unterminated symbol name")
            if names[name:end] == b"xhci_exynos_probe":
                sec, code = section(idx)
                if info & 15 != 2 or not sec[2] & 4 or size < 0x7dc or value + size > len(code):
                    raise ValueError("unsupported probe symbol extent")
                hits.append(struct.unpack_from("<I", code, value + 0x780)[0])
                hits.append(struct.unpack_from("<I", code, value + 0x79c)[0])
    if len(hits) != 2:
        status = "missing-or-ambiguous-probe"
    elif hits == [0xF9400BEA, 0xF9400108]:
        status = "upstream-instruction-sites-match"
    elif hits == [0x14000016, 0xF9400108]:
        status = "upstream-branch-pattern-present"
    else:
        status = "different-instructions"
    return dict(status=status, sha256=hashlib.sha256(data).hexdigest(),
                words=[hex(word) for word in hits], patch_authorised=False)


def one(root, suffix):
    matches = []
    for path in root.glob("smali*/" + suffix):
        if path.resolve().is_relative_to(root.resolve()):
            matches.append(path)
    if len(matches) != 1:
        return None
    return read(matches[0]).decode("utf-8")


def ssrm_review(root):
    prm = one(root, "com/android/server/ssrm/ProcessRestrictionManager.smali")
    return dict(status="inspect-parser" if prm and "/dev/freezer/abnormal/tasks" in prm
                else "missing-or-different-parser",
                stacktrace_call=bool(prm and "Ljava/lang/NumberFormatException;->printStackTrace()V" in prm),
                patch_authorised=False)


def blur_review(settings, systemui):
    base = "com/android/settings/accessibility/DaltonizerSaturationSeekbarPreferenceController"
    controller = one(settings, base + ".smali")
    observer = one(settings, base + "$1.smali")
    xml = settings / "res/xml/sec_display_settings.xml"
    display = read(xml).decode("utf-8") if xml.is_file() and xml.resolve().is_relative_to(settings.resolve()) else ""
    binder = one(systemui, "com/android/systemui/blur/ui/viewbinder/SecPanelWindowBlurBinder.smali")
    ids = set(re.findall(
        r"const v\d+, (0x[0-9a-f]+)\n\s*invoke-virtual \{[^}]*\}, Landroid/content/res/Resources;->getInteger\(I\)I",
        binder or ""))
    methods = ("getMax()I", "getMin()I", "getAvailabilityStatus()I",
               "updateState(Landroidx/preference/Preference;)V",
               "onStart(Landroidx/lifecycle/LifecycleOwner;)V",
               "onStop(Landroidx/lifecycle/LifecycleOwner;)V",
               "getLevelStateDescription(I)Ljava/lang/CharSequence;")
    checks = dict(controller=bool(controller and all(m in controller for m in methods)),
                  observer=bool(observer), display_anchor='android:key="screen_mode"' in display,
                  single_blur_resource=len(ids) == 1)
    return dict(status="anchors-present-review-required" if all(checks.values()) else "missing-or-different-anchors",
                checks=checks, patch_authorised=False)


def report(module=None, ssrm=None, settings=None, systemui=None):
    if (settings is None) != (systemui is None):
        raise ValueError("provide both decoded Settings and SystemUI trees")
    return dict(upstream=PIN, analysis_only=True, flashable=False,
                usb=module_review(module) if module else {"status": "not-inspected"},
                ssrm=ssrm_review(ssrm) if ssrm else {"status": "not-inspected"},
                blur=blur_review(settings, systemui) if settings else {"status": "not-inspected"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xhci-module", type=Path)
    parser.add_argument("--ssrm", type=Path, help="decoded ssrm.jar directory")
    parser.add_argument("--settings", type=Path, help="decoded SecSettings.apk directory")
    parser.add_argument("--systemui", type=Path, help="decoded SystemUI.apk directory")
    args = parser.parse_args()
    if not any(vars(args).values()):
        parser.error("provide at least one explicit local input")
    print(json.dumps(report(args.xhci_module, args.ssrm, args.settings, args.systemui), indent=2))
