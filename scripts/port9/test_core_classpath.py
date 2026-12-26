from struct import pack_into
import unittest

from core_classpath import classes, entries


def message(path, kind, extra=b""):
    row = bytes([10, len(path)]) + path + bytes([16, kind]) + extra
    return bytes([10, len(row)]) + row


def section(start, name):
    data = bytearray(168)
    data[:8] = b"dex\n041\0"
    pack_into("<II", data, 32, len(data), 120)
    pack_into("<4I", data, 56, 1, start+120, 1, start+124)
    pack_into("<II", data, 96, 1, start+128)
    pack_into("<III", data, 112, 336, start, start+160)
    data[160:165] = b"\x03L"+name+b";\0"
    return data


class Classpath(unittest.TestCase):
    def test_wire_length_and_versions(self):
        path = b"/apex/com.android.wifi/javalib/service-wifi.jar"
        self.assertEqual(len(path), 47)
        raw = message(path, 4, b"\x1a\x0237\x22\x0237")
        self.assertEqual(list(entries(raw, False)), [(4, path.decode())])
        for sdk in (36, 38):
            self.assertEqual(list(entries(raw, False, sdk)), [])

    def test_invalid_fragments(self):
        valid = message(b"/system/framework/framework.jar", 1)
        for raw in (valid[:-1], b"\x80"*6, message(b"/system/framework/../bad.jar", 1),
                    message(b"/system/framework/services.jar", 2),
                    message(b"/system/framework/framework.jar", 1, b"\x10\x01")):
            with self.assertRaises(ValueError):
                list(entries(raw, True))

    def test_container_offsets(self):
        data = section(0, b"A")+section(168, b"B")
        self.assertEqual(classes(data), {b"LA;", b"LB;"})
        for pos in (112, 168+116, 168+124, 168+128):
            bad = data.copy()
            pack_into("<I", bad, pos, 999999)
            with self.assertRaises(ValueError):
                classes(bad)

    def test_truncation_and_duplicate(self):
        for data in (b"", section(0, b"A"), section(0, b"A")+section(168, b"A")):
            with self.assertRaises(ValueError):
                classes(data)
