import hashlib
import io
import json
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import intake


class Intake(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root / "test.zip"
        self.out = self.root / "out"
        catalogue = patch.dict(intake.CAT["primary"], {"catalogue_zip": None})
        catalogue.start()
        self.addCleanup(catalogue.stop)

    def fixture(self, member="super.img.lz4", keys=("AP", "BL", "CSC", "CP")):
        data = io.BytesIO()
        with tarfile.open(fileobj=data, mode="w") as tar:
            entry = tarfile.TarInfo(member)
            entry.size = 3
            tar.addfile(entry, io.BytesIO(b"abc"))
        with zipfile.ZipFile(self.file, "w") as z:
            for key in keys:
                z.writestr(key + "_M176BXXS8DZK6_test.tar", data.getvalue())
        with self.file.open("rb") as f:
            return intake.digest(f)

    def test_repeat(self):
        sha = self.fixture()
        a = intake.inspect("primary", self.file, sha, self.out)
        self.assertEqual(a["images"]["AP-super.img.lz4"]["bytes"], 3)
        self.assertEqual(a, intake.inspect("primary", self.file, sha, self.root / "second"))
        with self.assertRaises(FileExistsError):
            intake.inspect("primary", self.file, sha, self.out)

    def test_invalid(self):
        for role, sha in [("primary", "0"*64), ("target", self.fixture())]:
            with self.assertRaises(ValueError):
                intake.inspect(role, self.file, sha, self.out)
        for sha in [self.fixture("../boot.img")]:
            with self.assertRaises(ValueError):
                intake.inspect("primary", self.file, sha, self.out)
        with self.assertRaises(ValueError):
            intake.inspect("primary", self.file, self.fixture(keys=["AP"]), self.out)
        self.assertFalse(self.out.exists())

    def test_props(self):
        good = "ro.build.version.release=17\nro.build.version.sdk=37\nro.build.version.oneui=90000\nro.build.PDA=M176BXXS8DZK6"
        self.file.write_text(good)
        intake.properties(self.file)
        for bad in [good.replace("17\n", "16\n"), good.replace("90000", "80500"),
                    good.replace("37", "36"), good + "\nro.build.version.sdk=36"]:
            self.file.write_text(bad)
            with self.assertRaises(ValueError):
                intake.properties(self.file)

    def test_catalogue(self):
        data = b"synthetic donor"
        expected = {"bytes": len(data), "md5": hashlib.md5(data, usedforsecurity=False).hexdigest()}
        record = intake.archive_fingerprints(io.BytesIO(data), expected)
        self.assertEqual(record["sha256"], hashlib.sha256(data).hexdigest())
        with self.assertRaisesRegex(ValueError, "catalogue"):
            intake.archive_fingerprints(io.BytesIO(data + b"x"), expected)
        with self.assertRaisesRegex(ValueError, "catalogue"):
            intake.archive_fingerprints(io.BytesIO(b"x"*len(data)), expected)

    def test_profiles(self):
        cfg = json.loads((intake.ROOT / "BUILD_MANIFEST.json").read_text())
        self.assertEqual(cfg["profiles"]["Core"], ["target", "primary"])
        self.assertEqual(cfg["profiles"]["Ultra"], cfg["profiles"]["Core"] + ["secondary"])
        self.assertFalse(cfg["enabled_modules"])
        self.assertEqual(intake.CAT["target"]["binary"], "F")
