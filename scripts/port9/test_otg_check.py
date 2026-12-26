from hashlib import sha256
import struct
import unittest
from unittest.mock import patch

import otg_check as otg


class OtgCheck(unittest.TestCase):
    def test_reject_inputs(self):
        item = (otg.MODULE, b"unknown")
        for entries in ([], [item], [item, item]):
            with self.assertRaises(ValueError):
                otg.inspect(entries)

    def test_static_evidence_only(self):
        data = bytearray(otg.PROBE + 0x800)
        for offset, word in ((0x780, 0xf9400bea), (0x79c, 0xf9400108),
                             (0x7c0, 0xb40000c8), (0x7d8, 0x90000009)):
            struct.pack_into("<I", data, otg.PROBE + offset, word)
        entries = [(otg.MODULE, data)]
        with patch.object(otg, "DIGEST", sha256(data).hexdigest()):
            self.assertFalse(otg.inspect(entries)["hardware_verified"])
        data[otg.PROBE + 0x79c] ^= 1
        with patch.object(otg, "DIGEST", sha256(data).hexdigest()):
            with self.assertRaises(ValueError):
                otg.inspect(entries)
