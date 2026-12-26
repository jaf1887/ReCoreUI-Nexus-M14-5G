import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from policy_probe import precompiled
from core_policy import target_transform, restrict_writers, USB_GRANT
from core_policy import NAMES, USB, transform


class CorePolicy(unittest.TestCase):
    mapping = b"(typeattribute telephony_prop_33_0)\n"+b"".join(
        b"(expandtypeattribute ("+name+b") true)\n" for name in NAMES)
    vendor = b"(neverallow test test (file (write)))\n"+USB+b"\n(allow a b (dir (read)))\n"
    platform = USB.replace(b"sysfs_ss_writable", b"sysfs_usb")

    def test_exact_delta(self):
        mapped, vendor = transform(self.mapping, self.vendor, self.platform, b"")
        self.assertEqual(mapped.splitlines()[:2], [b"(typeattribute "+n+b")" for n in NAMES])
        self.assertEqual(mapped.split(b"\n", 2)[2], self.mapping)
        self.assertEqual(vendor, self.vendor.replace(USB+b"\n", b""))
        with self.assertRaises(ValueError):
            transform(mapped, self.vendor, self.platform, b"")

    def test_target_overlay(self):
        platform = self.platform+b"\n(neverallow a b (file (write)))\n"
        mapped, result = target_transform(self.mapping, self.vendor, platform, b"")
        self.assertTrue(mapped.endswith(self.mapping))
        self.assertEqual(result, platform.split(b"\n", 1)[1])
        with self.assertRaises(ValueError):
            target_transform(mapped, self.vendor, result, b"")

    def test_usb_limit(self):
        result = restrict_writers(self.vendor+USB_GRANT+b"\n")
        self.assertTrue(result.startswith(self.vendor))
        self.assertEqual(result.count(b"(file (write append))"), 1)
        self.assertIn(b"(not (init_dev_config otapreopt_chroot))", result)
        self.assertIn(USB_GRANT.replace(b" write ", b" ").replace(b" append ", b" "), result)
        for invalid in (result, self.vendor, (USB_GRANT+b"\n")*2):
            with self.assertRaises(ValueError):
                restrict_writers(invalid)

    def test_target_product_identity(self):
        with TemporaryDirectory() as root:
            donor, stock = Path(root)/"donor", Path(root)/"stock"
            binary = stock/"vendor/etc/selinux/precompiled_sepolicy"
            binary.parent.mkdir(parents=True)
            binary.touch()
            digest = donor/"product/etc/selinux/product_sepolicy_and_mapping.sha256"
            digest.parent.mkdir(parents=True)
            digest.write_bytes(b"donor")
            self.assertFalse(precompiled(donor, stock)["eligible"])
            self.assertTrue(precompiled(donor, stock, stock)["eligible"])
            binary.with_name(binary.name+"."+digest.name).write_bytes(b"donor")
            self.assertFalse(precompiled(donor, stock, stock)["eligible"])

    def test_reject_drift(self):
        for args in [(self.mapping, self.vendor+USB, self.platform, b""),
                     (self.mapping, self.vendor, USB, b""),
                     (self.mapping, self.vendor, self.platform, b"(typeattribute heatmap_default_33_0)"),
                     (self.mapping.split(b"\n", 1)[1], self.vendor, self.platform, b"")]:
            with self.assertRaises(ValueError):
                transform(*args)
