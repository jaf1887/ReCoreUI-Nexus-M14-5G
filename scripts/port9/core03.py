"""Private Core03 assembly. Reuse only the exact signed Core02 system."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import core_boot
import core_product
import super_trial
from avb_trial import digest
from csc_mounts import PINS

SYSTEM = "ffa70ffdbba8f69b3a141a04ce7266af8fcb21c30af8e2c3aef0f582b5f3ec76"
RECORDS = "5925b83044e58d580422f58a27d4f97abaaf0323d1ba5ca582d410b9283d1ae3"
PRODUCT = "83597fc7a8aac8b9aeca234af3fa98bb2e4d4e82774ece56c4980fd83ff75228"


def checked_copy(src, dst, expected):
    if dst.exists():
        raise ValueError("destination exists")
    shutil.copyfile(src, dst)
    if digest(dst) != expected:
        raise ValueError("unexpected " + dst.name)


def pack(base, prior, out, key):
    if shutil.disk_usage(out).free < 18 << 30:
        raise ValueError("need 18 GiB for private images")
    core_product.assemble(base, out, True)
    signed = out/"signed"
    signed.mkdir()
    os.environ["PATH"] = str(base/"ota17174557/bin") + os.pathsep + os.environ["PATH"]
    os.environ["TMPDIR"] = str(out)
    lp = base/"m14-lp"
    root = base/"avb-f/vbmeta.img"
    child = lp/"vbmeta_system.img"
    if (digest(root) != PINS["vbmeta"] or
            digest(child) != "97762af6bcc183988b7e73b773d83e567744f198eea11c1773d335700f098450"):
        raise ValueError("unknown stock metadata")
    system, product = signed/"system.img", signed/"product.img"
    checked_copy(prior/"system.rebuilt", out/"system.rebuilt", RECORDS)
    checked_copy(out/"product.partial", product, PRODUCT)
    checked_copy(prior/"signed/system.img", system, SYSTEM)

    def run(*args):
        subprocess.run([sys.executable, base/"avbtool.py", *args], check=True)

    sign = ["--algorithm", "SHA256_RSA4096", "--key", key]
    subprocess.run([base/"erofs/bin/fsck.erofs", "--extract", product], check=True)
    run("add_hashtree_footer", "--image", product, "--partition_name", "product",
        "--partition_size", "1646886912", "--salt", PRODUCT, "--hash_algorithm", "sha256",
        "--fec_num_roots", "2", *sign)
    for image in (product, system):
        run("verify_image", "--image", image, "--key", key)
    for src in (root, child):
        run("make_vbmeta_image", "--output", signed/src.name, *sign,
            "--include_descriptors_from_image", src,
            "--include_descriptors_from_image", system,
            "--include_descriptors_from_image", product)
    chain = core_boot.audit(base, out, core03=True)
    report = dict(flashable=False, system_fec=True, product_fec=True,
                  boot_metadata=chain, hardware_verified=False,
                  test_key_sha256=core_boot.TEST, profile="Core03",
                  sha256={p.name: digest(p) for p in sorted(signed.glob("*.img"))})
    (signed/"trial.json").write_text(json.dumps(report, indent=2)+"\n")
    super_trial.build(base, signed, out/"layout", core03=True)
    print((out/"layout/readback.json").read_text())


if __name__ == "__main__":
    pack(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
