from pathlib import Path
import unittest

from core_init import CRITICAL, declarations, validate, variants


class CoreInit(unittest.TestCase):
    def test_variants(self):
        files = list(map(Path, ("a/load.rc", "a/load.35rc", "a/load.38rc",
                                "b/load.rc", "b/other.34rc", "b/other.rc.bak")))
        self.assertEqual(variants(files, 37), [files[1], files[3], files[4]])
        self.assertEqual(variants(files, 33), [files[0], files[3]])

    def test_override_scope(self):
        text = ("service a /apex/a/bin/a \\\n --foo\n override\n"
                "service b /system/bin/b # override\non boot\n override\n")
        self.assertEqual(list(declarations(text)), [["a", "/apex/a/bin/a", True],
                                                    ["b", "/system/bin/b", False]])

    def setUp(self):
        stock = dict(unresolved={"init_dev_config": "$path"}, outside_imports=[])
        self.core = dict(stock, critical=CRITICAL.copy(), scripts=1, services=11,
                         exec_start=dict(CRITICAL, init_dev_config="$path"))
        self.cases = dict(stock14=stock, stock17=stock, core=self.core)

    def test_unresolved_preserved(self):
        self.assertEqual(validate(self.cases)["unresolved_exec_start"], ["init_dev_config"])
        self.core["unresolved"] = {"init_dev_config": "$other"}
        with self.assertRaisesRegex(ValueError, "new unresolved"):
            validate(self.cases)

    def test_placeholder_loader(self):
        self.core["critical"]["bpfloader"] = "/system/bin/false"
        with self.assertRaisesRegex(ValueError, "critical"):
            validate(self.cases)

    def test_missing_action(self):
        del self.core["exec_start"]["art_boot"]
        with self.assertRaisesRegex(ValueError, "startup action"):
            validate(self.cases)

    def test_missing_import(self):
        self.core["outside_imports"] = ["/missing.rc"]
        with self.assertRaisesRegex(ValueError, "init import"):
            validate(self.cases)
