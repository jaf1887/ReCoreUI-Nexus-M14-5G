"""Exercise installer guards with fake getprop and no block devices or recovery tools."""
import struct
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from check_release_abi import exports

SCRIPT = Path(__file__).resolve().parents[1]/"kernel/m14x/anykernel.sh"


class Installer(unittest.TestCase):
    def test_simulated_install(self):
        source = SCRIPT.read_text()
        self.assertIn("do.devicecheck=1", source)
        self.assertIn("PATCH_VBMETA_FLAG=0", source)
        self.assertEqual(source.count("flash_boot"), 1)
        source = source.replace("/dev/block/by-name/", "./mock/").replace("[ -b ", "[ -f ")
        self.assertNotIn("/dev/", source)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"tools").mkdir()
            (root/"mock").mkdir()
            for name in ("boot", "vendor_boot", "dtbo", "init_boot"):
                (root/"mock"/name).touch()
            (root/"tools/ak3-core.sh").write_text("""
AKHOME=.
BOOTIMG=./mock/boot
abort() { echo "rejected"; }
getprop() {
  case "$1" in
    ro.product.vendor.model) echo "$MODEL";;
    ro.product.vendor.device) echo "$DEVICE";;
    ro.boot.flash.locked) echo "$LOCKED";;
    ro.boot.bootloader) echo "$BUILD";;
  esac
}
split_boot() { :; }
flash_boot() { echo simulated; }
ui_print() { :; }
boot_attributes
""")
            for line in source.splitlines():
                if line.startswith("check_digest "):
                    source = source.replace(line.split()[-1], "expected")
            source = 'sha256sum() { if [ "$1" = "$BAD" ]; then echo wrong; else echo expected; fi; }\n'+source
            for override in ({}, {"LOCKED":"1"}, {"LOCKED":""}, {"DEVICE":"m17x"}, {"MODEL":"SM-M176B"}, {"BUILD":"unknown"},
                             *({"BAD":"./mock/"+p} for p in ("vendor_boot","dtbo","boot","init_boot")),
                             {"BAD":"./Image"}):
                env = dict(LOCKED="0", MODEL="SM-M146B", DEVICE="m14x", BUILD="M146BXXSFDZI1")
                result = subprocess.run([shutil.which("sh") or "/bin/sh", "-c", source], cwd=tmp, env=env | override,
                                        text=True, capture_output=True)
                self.assertEqual(result.returncode, int(bool(override)), result.stderr)
                self.assertEqual(result.stdout.strip(), "rejected" if override else "simulated")


class Abi(unittest.TestCase):
    def test_export_crc(self):
        image = bytearray(128)
        image[56:60] = b"ARMd"
        struct.pack_into("<i", image, 68, 32)
        struct.pack_into("<i", image, 80, 24)
        struct.pack_into("<II", image, 88, 111, 222)
        image[100:106] = b"xyz\0a\0"
        self.assertEqual(exports(bytes(image), 64, 88, 2), {b"xyz":111, b"a":222})
        struct.pack_into("<i", image, 80, 1)
        with self.assertRaises(ValueError):
            exports(bytes(image), 64, 88, 2)


class ModuleReport(unittest.TestCase):
    def test_profile_and_report(self):
        import hashlib
        import json
        import package_m14x as pkg
        from unittest.mock import patch

        def fake_git(repo, *args):
            if args[0] == "ls-tree":
                return b"LICENSE\nMETA-INF/com/google/android/update-binary\ntools/ak3-core.sh\ntools/magiskboot\ntools/busybox"
            return b"fixture"

        with tempfile.TemporaryDirectory() as tmp, patch.object(pkg, "git", fake_git), \
                patch.object(pkg, "image_bytes", return_value=b"fixture"), \
                patch.object(pkg, "audit", return_value={"incompatible": 0}) as audit:
            root = Path(tmp)
            (root/"out").mkdir()
            config = root/"out/.config"
            config.write_text("CONFIG_TCP_CONG_BBR=y\n")
            with self.assertRaises(ValueError):
                pkg.package(root, root, root/"bad")
            config.write_text('CONFIG_TCP_CONG_BBR=y\nCONFIG_DEFAULT_TCP_CONG="cubic"\n')
            dest = root/"good"
            pkg.package(root, root, dest)
            self.assertTrue(next(dest.glob("*-bbr-development.zip")).is_file())
            self.assertTrue(json.loads((dest/"DZI1-module-report.json").read_bytes())["bbr_available"])
            for row in (dest/"SHA256SUMS").read_text().splitlines():
                digest, name = row.split()
                self.assertEqual(digest, hashlib.sha256((dest/name).read_bytes()).hexdigest())
            audit.return_value = {"incompatible": 1}
            with self.assertRaises(ValueError):
                pkg.package(root, root, root/"incompatible")
