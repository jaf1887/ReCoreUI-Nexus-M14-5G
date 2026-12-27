import unittest
import xml.etree.ElementTree as ET

from core_product import declarations, edit, GAPS, GMS, LOCK, EXEC


class Product(unittest.TestCase):
    def setUp(self):
        target = ET.Element("permissions")
        donor = ET.Element("permissions")
        for package, names in GAPS.items():
            for root in (target, donor):
                group = ET.SubElement(root, "privapp-permissions", package=package)
                ET.SubElement(group, "permission", name="original")
                if root is donor:
                    for name in names:
                        ET.SubElement(group, "permission", name=name)
        self.raw = ET.tostring(target)
        self.donor = donor

    def test_denies_only(self):
        result = edit(self.raw, self.donor, GAPS)
        for group in ET.fromstring(result):
            self.assertEqual([e.get("name") for e in group.findall("permission")], ["original"])
            self.assertEqual({e.get("name") for e in group.findall("deny-permission")},
                             GAPS[group.get("package")])
        with self.assertRaises(ValueError):
            edit(result, self.donor, GAPS)

    def test_unexpected_rules(self):
        with self.assertRaises(ValueError):
            edit(self.raw, self.donor, {GMS: {LOCK, EXEC}})
        with self.assertRaises(ValueError):
            edit(self.raw, ET.Element("permissions"), GAPS)

    def test_sdk_and_namespace(self):
        data = """
      E: uses-permission (line=1)
        A: android:name(0x01010003)="a"
        A: android:minSdkVersion(0x0101020c)=(type 0x10)0x24
    E: uses-permission (line=2)
      A: android:name(0x01010003)="b"
      A: android:maxSdkVersion(0x0101020c)=(type 0x10)0x24
    E: uses-permission (line=3)
      A: android:name(0x01010003)="c"
      A: android:minSdkVersion(0x0101020c)=(type 0x10)0x26
    E: permission (line=4)
      A: android:name(0x01010003)="d"
      A: android:protectionLevel(0x01010009)=(type 0x11)0x4400012
"""
        self.assertEqual(declarations(data), {"a"})
        self.assertEqual(declarations(data, True), {"d"})
        with self.assertRaises(ValueError):
            declarations(data.replace("0x24", "invalid"))
