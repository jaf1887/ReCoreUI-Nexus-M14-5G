import unittest
from core_image import identity, PROPS
from core_pack import startup, BIN, FILES


class CoreImage(unittest.TestCase):
    def test_identity(self):
        lines = [k+"="+v for k, v in PROPS.items()]
        identity(lines)
        for wrong in (lines[:-1], lines+[lines[0]], lines+["ro.build.version.release=16"],
                      lines[:-1]+["ro.build.version.oneui=80500"]):
            with self.assertRaises(ValueError):
                identity(wrong)

    def test_startup(self):
        records = {"/system/bin/"+name: (0o100755,) for name in BIN}
        records.update({"/system/"+name: (0o100644,) for name in FILES})
        vendor = ["ro.zygote=zygote64_32"]
        self.assertEqual(startup(records, vendor), 24)
        with self.assertRaises(ValueError):
            startup(records, ["ro.zygote=zygote64"])
        for path in records:
            bad = records.copy()
            del bad[path]
            with self.assertRaises(ValueError):
                startup(bad, vendor)
        records["/system/bin/app_process32"] = (0o100644,)
        with self.assertRaises(ValueError):
            startup(records, vendor)
