import struct
import tempfile
import unittest
from pathlib import Path

import revamp_review as review


def module(first, fault):
    """Minimal synthetic ELF with an ARM64 function and a symbol table."""
    data = bytearray(64 + 0x800 + 48 + 32 + 4 * 64)
    data[:6] = b"\x7fELF\x02\x01"
    struct.pack_into("<HH", data, 16, 1, 183)
    sym = 64 + 0x800
    names = sym + 48
    table = names + 32
    struct.pack_into("<Q", data, 40, table)
    struct.pack_into("<HH", data, 58, 64, 4)
    struct.pack_into("<I", data, 64 + 0x780, first)
    struct.pack_into("<I", data, 64 + 0x79c, fault)
    data[names:names+19] = b"\0xhci_exynos_probe\0"
    struct.pack_into("<IBBHQQ", data, sym+24, 1, 2, 0, 1, 0, 0x800)
    struct.pack_into("<IIQQQQIIQQ", data, table+64, 0, 1, 4, 0, 64, 0x800, 0, 0, 4, 0)
    struct.pack_into("<IIQQQQIIQQ", data, table+128, 0, 2, 0, 0, sym, 48, 3, 0, 8, 24)
    struct.pack_into("<IIQQQQIIQQ", data, table+192, 0, 3, 0, 0, names, 32, 0, 0, 1, 0)
    return bytes(data)


class RevampReviewTests(unittest.TestCase):
    def test_module_patterns_and_unchanged_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"xhci-exynos.ko"
            for first, state in [(0xF9400BEA, "upstream-instruction-sites-match"),
                                 (0x14000016, "upstream-branch-pattern-present"),
                                 (0, "different-instructions")]:
                before = module(first, 0xF9400108)
                p.write_bytes(before)
                result = review.module_review(p)
                self.assertEqual(result["status"], state)
                self.assertFalse(result["patch_authorised"])
                self.assertEqual(before, p.read_bytes())

    def test_reject_truncated_or_wrong_architecture(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"module"
            p.write_bytes(b"not ELF")
            with self.assertRaises(ValueError):
                review.module_review(p)
            p.write_bytes(module(0, 0)[:-1])
            with self.assertRaises(ValueError):
                review.module_review(p)

    def test_ssrm_and_blur_are_never_approved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = root/"smali/com/android/server/ssrm/ProcessRestrictionManager.smali"
            p.parent.mkdir(parents=True)
            p.write_text('/dev/freezer/abnormal/tasks\nLjava/lang/NumberFormatException;->printStackTrace()V')
            result = review.report(ssrm=root, settings=root, systemui=root)
            self.assertEqual(result["ssrm"]["status"], "inspect-parser")
            self.assertTrue(result["ssrm"]["stacktrace_call"])
            self.assertEqual(result["blur"]["status"], "missing-or-different-anchors")
            self.assertFalse(result["blur"]["patch_authorised"])
            self.assertFalse(result["flashable"])

    def test_blur_anchors_are_not_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def put(name, content):
                p = root/name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content)
            base = "smali/com/android/settings/accessibility/DaltonizerSaturationSeekbarPreferenceController"
            put(base+".smali", "\n".join((
                "getMax()I", "getMin()I", "getAvailabilityStatus()I",
                "updateState(Landroidx/preference/Preference;)V",
                "onStart(Landroidx/lifecycle/LifecycleOwner;)V",
                "onStop(Landroidx/lifecycle/LifecycleOwner;)V",
                "getLevelStateDescription(I)Ljava/lang/CharSequence;")))
            put(base+"$1.smali", "observer")
            put("res/xml/sec_display_settings.xml", '<Preference android:key="screen_mode" />')
            put("smali/com/android/systemui/blur/ui/viewbinder/SecPanelWindowBlurBinder.smali",
                "const v0, 0x7f010001\n    invoke-virtual {v1, v0}, Landroid/content/res/Resources;->getInteger(I)I")
            result = review.blur_review(root, root)
            self.assertEqual(result["status"], "anchors-present-review-required")
            self.assertFalse(result["patch_authorised"])

    def test_requires_both_blur_inputs(self):
        with self.assertRaises(ValueError):
            review.report(settings=Path("."))
