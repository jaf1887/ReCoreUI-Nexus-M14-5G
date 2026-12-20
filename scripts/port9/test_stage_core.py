import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import stage_core


def layouts():
    def part(payload):
        return dict(bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest(),
                    filesystem="erofs", group="group_basic", attributes=1)
    t = {name: bytes([i])*4096 for i, name in enumerate(
        ("system", "product", "vendor", "odm", "vendor_dlkm"), 1)}
    d = {name: bytes([i])*4096 for i, name in enumerate(
        ("system", "product", "vendor", "odm", "vendor_dlkm"), 11)}
    def layout(data):
        return dict(device="super", slot=0, slots=2, metadata_size=65536,
                    alignment=4096, capacity=1048576,
                    groups=[dict(name="group_basic", maximum=655360)],
                    partitions={name: part(payload) for name, payload in data.items()})
    return t, d, layout(t), layout(d)


class Staging(unittest.TestCase):
    def test_separation_and_copy(self):
        t, d, target, donor = layouts()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            td, dd, out = root/"target", root/"donor", root/"draft"
            td.mkdir()
            dd.mkdir()
            for path, data in [(td, t), (dd, d)]:
                for name, payload in data.items():
                    (path/(name+".img")).write_bytes(payload)
            plan = stage_core.selection(target, donor)
            report = stage_core.stage(td, dd, out, plan, {"mode": "donor comparison"})
            self.assertFalse(report["flashable"])
            self.assertEqual((out/"logical/system.img").read_bytes(), d["system"])
            self.assertEqual((out/"logical/product.img").read_bytes(), d["product"])
            self.assertEqual((out/"logical/vendor.img").read_bytes(), t["vendor"])
            self.assertEqual((out/"logical/vendor_dlkm.img").read_bytes(), t["vendor_dlkm"])
            self.assertTrue((out/"NOT_FLASHABLE.txt").is_file())
            self.assertFalse((out/"super.img").exists())
            self.assertFalse((out/"logical/vbmeta.img").exists())
            self.assertFalse(json.loads((out/"manifest.json").read_text())["flashable"])
            with self.assertRaises(FileExistsError):
                stage_core.stage(td, dd, out, plan, {})

    def test_reject_unreviewed_layout_and_group_overflow(self):
        _, _, target, donor = layouts()
        donor["partitions"]["system_ext"] = donor["partitions"]["system"]
        with self.assertRaisesRegex(ValueError, "layout"):
            stage_core.selection(target, donor)
        donor["partitions"].pop("system_ext")
        donor["partitions"]["mystery"] = donor["partitions"]["system"]
        with self.assertRaisesRegex(ValueError, "role"):
            stage_core.selection(target, donor)
        donor["partitions"].pop("mystery")
        target["groups"][0]["maximum"] = 4096
        with self.assertRaisesRegex(ValueError, "group capacity"):
            stage_core.selection(target, donor)

    def test_aligned_capacity_checked(self):
        _, _, target, donor = layouts()
        target["capacity"] = 280000
        with self.assertRaisesRegex(ValueError, "physical capacity"):
            stage_core.selection(target, donor)

    def test_tamper_and_atomic_failure(self):
        t, d, target, donor = layouts()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            td, dd, out = root/"target", root/"donor", root/"draft"
            td.mkdir()
            dd.mkdir()
            for path, data in [(td, t), (dd, d)]:
                for name, payload in data.items():
                    (path/(name+".img")).write_bytes(payload)
            (dd/"system.img").write_bytes(b"x"*4096)
            with self.assertRaisesRegex(ValueError, "digest"):
                stage_core.stage(td, dd, out, stage_core.selection(target, donor), {})
            self.assertFalse(out.exists())
            (dd/"system.img").unlink()
            (dd/"system.img").symlink_to(td/"system.img")
            with self.assertRaisesRegex(ValueError, "linked"):
                stage_core.stage(td, dd, out, stage_core.selection(target, donor), {})
            self.assertFalse(out.exists())

    def test_comparison_failure_never_stages(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target, donor = root/"target", root/"donor"
            target.mkdir()
            donor.mkdir()
            out = root/"draft"
            with patch.object(stage_core.core, "compare", side_effect=ValueError("incompatible")), \
                    patch.object(stage_core, "stage") as stage:
                with self.assertRaisesRegex(ValueError, "incompatible"):
                    stage_core.run(target, donor, "a"*64, root/"avb", root/"fsck", out)
                stage.assert_not_called()
            self.assertFalse(out.exists())
