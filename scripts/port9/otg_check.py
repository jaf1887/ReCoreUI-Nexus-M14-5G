"""Read-only comparison with the upstream OTG report on DZI1."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

from authon import module_entries
from module_graph import ramdisk

MODULE = "lib/modules/xhci-exynos.ko"
DIGEST = "1bd074ded8275aeeeca94ab6b83098e9c70ebf719778212754f6b01454c5f502"
# DZI1 readelf -SW and -sW: .text file offset plus xhci_exynos_probe value.
PROBE = 0x1000 + 0xbb8


def inspect(entries):
    hits = [data for name, data in entries if name == MODULE]
    if len(hits) != 1 or sha256(hits[0]).hexdigest() != DIGEST:
        raise ValueError("missing, duplicate or unexpected DZI1 xHCI module")
    data = hits[0]
    # Upstream 213c219 checks the entry and dereference. Also verify the
    # conditional branch in the second chain and its destination.
    for offset, word in ((0x780, 0xf9400bea), (0x79c, 0xf9400108),
                         (0x7c0, 0xb40000c8), (0x7d8, 0x90000009)):
        if struct.unpack_from("<I", data, PROBE + offset)[0] != word:
            raise ValueError("unexpected probe layout")
    return dict(module_sha256=DIGEST, upstream_pattern_present=True,
                reboot_reproduced=False, hardware_verified=False)


if __name__ == "__main__":
    print(json.dumps(inspect(module_entries(ramdisk(Path(sys.argv[1])))), indent=2))
