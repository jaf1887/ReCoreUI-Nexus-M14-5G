"""Private DZI1 AVB experiment. Never modifies input images or installs anything."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

from logical_avb import EXPECTED, descriptors, load


def digest(path):
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for chunk in iter(lambda: stream.read(4194304), b""):
            h.update(chunk)
        return h.hexdigest()


def inventory(tool, path, *, core03=False):
    image = tool.ImageHandler(str(path), read_only=True)
    _, header, entries, _ = tool.Avb()._parse_image(image)
    return (header.rollback_index, header.rollback_index_location, header.flags,
            sorted(d.encode() for d in entries
                   if not (isinstance(d, tool.AvbHashtreeDescriptor)
                           and (d.partition_name == "system" or
                                (core03 and d.partition_name == "product")))))


def trial(base, out, key, candidate=None, expected_sha=None):
    system_sha = "45e746d052112d1baffec743170f5dff52be66f72c09c5e5d32c9a1e74697ab3"
    if candidate is not None:
        if not expected_sha or digest(candidate) != expected_sha:
            raise ValueError("Core data image digest mismatch")
        system_sha = expected_sha
    stock = base / "m14-lp"
    lp = stock / "layout.json"
    if digest(lp) != "e31c7b906c676a96729eca7be55be62bcf1a6647fc7c81e5be7bb2788b533a6e":
        raise ValueError("unknown DZI1 layout")
    layout = json.loads(lp.read_text())
    avb = base / "avbtool.py"
    tool = load(avb)
    root = base / "avb-f/vbmeta.img"
    if (digest(root) != "401d743e37ea89aad7f799abf8c1e7d81a463f46f503a5bef1cf669fbe4c191a"
            or digest(stock / "vbmeta_system.img") != "97762af6bcc183988b7e73b773d83e567744f198eea11c1773d335700f098450"):
        raise ValueError("wrong DZI1 metadata")
    original = descriptors(tool, root)
    if original != descriptors(tool, stock / "vbmeta_system.img") or original[1].keys() != EXPECTED:
        raise ValueError("stock descriptor mismatch")
    out.mkdir(parents=True, exist_ok=False)
    system = out / "system.img"
    for name in sorted(EXPECTED):
        image = stock / (name + ".img")
        expected = layout["partitions"][name]
        if name == "system":
            shutil.copyfile(candidate or base / "oem-trial-1/system.img", system)
            image = system
            if digest(image) != system_sha:
                raise ValueError("unexpected HIDL trial")
        elif image.stat().st_size != expected["bytes"] or digest(image) != expected["sha256"]:
            raise ValueError("corrupt " + name)
        print("checked", name, flush=True)
        subprocess.run(["fsck.erofs", "--extract", image], check=True)

    def run(action, *args):
        subprocess.run([sys.executable, avb, action, *args], check=True)

    sign = ["--algorithm", "SHA256_RSA4096", "--key", key]
    run("add_hashtree_footer", "--image", system, "--partition_name", "system",
        "--partition_size", str(layout["partitions"]["system"]["bytes"]),
        "--salt", system_sha, "--hash_algorithm", "sha256",
        "--fec_num_roots", "2", *sign)
    run("verify_image", "--image", system, "--key", key)
    signing_key, replacement = descriptors(tool, system)
    wanted = original[1] | replacement
    for source in (stock / "vbmeta_system.img", root):
        dest = out / source.name
        run("make_vbmeta_image", "--output", dest, *sign,
            "--include_descriptors_from_image", source,
            "--include_descriptors_from_image", system)
        if inventory(tool, source) != inventory(tool, dest):
            raise ValueError("unexpected change outside system descriptor")
        if descriptors(tool, dest) != (signing_key, wanted):
            raise ValueError("logical descriptor mismatch")
    report = dict(flashable=False, system_fec=True, test_key_sha256=signing_key,
                  sha256={p.name: digest(p) for p in sorted(out.glob("*.img"))})
    (out / "trial.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    trial(*map(Path, sys.argv[1:]))
