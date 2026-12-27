import unittest
import core_boot as boot


class BootMetadata(unittest.TestCase):
    def setUp(self):
        self.stock = (boot.STOCK, {n: b"stock" for n in boot.EXPECTED})
        self.core = (boot.TEST, dict(self.stock[1], system=b"core"))
        self.parts = {n: (boot.TEST if n == "system" else boot.STOCK, {n: value})
                      for n, value in self.core[1].items()}

    def test_cross_partition(self):
        boot.match(self.core, self.core, self.stock, self.parts)
        for wrong in (self.stock, (boot.TEST, self.stock[1])):
            with self.assertRaises(ValueError):
                boot.match(self.core, wrong, self.stock, self.parts)
        for name in self.parts:
            bad = self.parts.copy()
            bad[name] = (boot.STOCK if name == "system" else boot.TEST, bad[name][1])
            with self.assertRaises(ValueError):
                boot.match(self.core, self.core, self.stock, bad)
            del bad[name]
            with self.assertRaises(ValueError):
                boot.match(self.core, self.core, self.stock, bad)

    def test_vendor_change(self):
        self.core[1]["vendor"] = b"other"
        self.parts["vendor"] = (boot.STOCK, {"vendor": b"other"})
        with self.assertRaises(ValueError):
            boot.match(self.core, self.core, self.stock, self.parts)

    def test_core03_changes_exactly_system_and_product(self):
        def check():
            boot.match(self.core, self.core, self.stock, self.parts, core03=True)
        with self.assertRaises(ValueError):
            check()
        self.core[1]["product"] = b"new"
        self.parts["product"] = (boot.TEST, {"product": b"new"})
        check()
        with self.assertRaises(ValueError):
            boot.match(self.core, self.core, self.stock, self.parts)
        self.core[1]["vendor"] = b"new"
        self.parts["vendor"] = (boot.TEST, {"vendor": b"new"})
        with self.assertRaises(ValueError):
            check()

    def test_recovery_routes(self):
        normal = "\n".join(f"{n} /{n} erofs ro logical,first_stage_mount,avb=vbmeta_system"
                           for n in sorted(boot.EXPECTED))
        recovery = normal.replace("=vbmeta_system", "=vbmeta")
        recovery += "\nsystem_ext /system_ext erofs ro logical,first_stage_mount,avb=vbmeta"
        files = {"/system_ext": (0o120777, boot.sha256(b"/system/system_ext").hexdigest()),
                 "/system/system_ext": (0o40755,),
                 "/system/system_ext/priv-app/SystemUI/SystemUI.apk": (0o100644,)}
        boot.routes(normal, recovery, files)
        for bad in (normal, recovery.replace(" ro ", " rw "), recovery.replace("avb=", "bad="),
                    recovery+"\n"+recovery.splitlines()[0]):
            with self.assertRaises(ValueError):
                boot.routes(normal, bad, files)
        files["/system_ext"] = (0o120777, "wrong")
        with self.assertRaises(ValueError):
            boot.routes(normal, recovery, files)
