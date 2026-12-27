from struct import pack_into
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from core_art import check_oat, check_vdex, require_field
from core_classpath import system_provider


class Art(unittest.TestCase):
    entry = (b"/system/framework/test.jar", b"dex\n039\0", 123, b"x"*20)

    def test_shared_vdex(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            target = "/system/framework/boot.vdex"
            link = "/system/framework/arm64/boot.vdex"
            file = root/target[1:]
            alias = root/link[1:]
            alias.parent.mkdir(parents=True)
            file.write_bytes(b"shared")
            alias.symlink_to("../boot.vdex")
            records = {target: (0o100644, sha256(b"shared").hexdigest()),
                       link: (0o120644, sha256(b"../boot.vdex").hexdigest())}
            self.assertEqual(system_provider(root, link, records, set()), file)
            file.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "inventory mismatch"):
                system_provider(root, link, records, set())
            records[link] = (0o120644, "wrong")
            with self.assertRaisesRegex(ValueError, "VDEX link"):
                system_provider(root, link, records, set())

    def test_vdex(self):
        data = bytearray(64)
        data[:8] = b"vdex027\0"
        pack_into("<4I", data, 8, 4, 0, 60, 4)
        pack_into("<I", data, 60, 123)
        check_vdex(data, [self.entry])
        for offset in (4, 8, 12, 16, 20, 60):
            bad = data.copy()
            bad[offset] ^= 1
            with self.assertRaises(ValueError):
                check_vdex(bad, [self.entry])

    def test_oat(self):
        path, magic, crc, signature = self.entry
        data = bytearray(32+72+4+len(path)+72)
        data[:6] = b"\x7fELF\x02\x01"
        data[18] = 183
        data[32:40] = b"oat\n275\0"
        pack_into("<5I", data, 40, 55, 2, 0, 1, 72)
        pack_into("<I", data, 104, len(path))
        data[108:108+len(path)] = path
        pack_into("<8sI20s", data, 108+len(path), magic, crc, signature)
        self.assertEqual(check_oat(data, "arm64", [self.entry])[0], 55)
        with self.assertRaises(ValueError):
            check_oat(data, "arm", [self.entry])
        for offset in (44, 52, 56, 108, 108+len(path)+8, 108+len(path)+12):
            bad = data.copy()
            bad[offset] ^= 1
            with self.assertRaises(ValueError):
                check_oat(bad, "arm64", [self.entry])

    def test_context(self):
        require_field([b"classpath", b"PCL[]"], b"classpath", b"PCL[]")
        for fields in ([], [b"classpath"], [b"classpath", b"wrong"],
                       [b"classpath", b"PCL[]"]*2):
            with self.assertRaises(ValueError):
                require_field(fields, b"classpath", b"PCL[]")
