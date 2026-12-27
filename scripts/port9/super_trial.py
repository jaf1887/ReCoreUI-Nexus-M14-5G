"""Construct and read back a private raw super image against the pinned DZI1 layout."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from avb_trial import digest
from logical import layout, require


def verify(stream, stock, hashes):
    actual = layout(stream)
    expected = json.loads(json.dumps(stock))
    for part in expected["partitions"].values():
        part.pop("sha256")
        part.pop("filesystem")
    require(json.loads(json.dumps(actual)) == expected, "DZI1 layout changed")
    for name, part in actual["partitions"].items():
        check = hashlib.sha256()
        for offset, size in part["runs"]:
            stream.seek(offset)
            while size:
                block = stream.read(min(size, 4194304))
                require(block, "short partition")
                check.update(block)
                size -= len(block)
        require(check.hexdigest() == hashes[name], "readback mismatch " + name)


def build(base, trial, out, *, core03=False):
    source = base / "m14-lp"
    lp = source / "layout.json"
    require(digest(lp) == "e31c7b906c676a96729eca7be55be62bcf1a6647fc7c81e5be7bb2788b533a6e",
            "unknown layout")
    stock = json.loads(lp.read_text())
    report = json.loads((trial / "trial.json").read_text())
    require(report["system_fec"] is True and report["flashable"] is False, "wrong trial")
    require(("product.img" in report["sha256"]) == core03, "product profile mismatch")
    out.mkdir(parents=True, exist_ok=False)
    image = out / "super.raw"
    args = ["lpmake", "--device-size", str(stock["capacity"]), "--metadata-size",
            str(stock["metadata_size"]), "--metadata-slots", str(stock["slots"]),
            "--alignment", str(stock["alignment"]), "--group", "group_basic:8283750400",
            "--output", image]
    hashes = {}
    for name, part in stock["partitions"].items():
        changed = name == "system" or (core03 and name == "product")
        path = (trial if changed else source) / (name + ".img")
        hashes[name] = report["sha256"][path.name] if changed else part["sha256"]
        require(path.stat().st_size == part["bytes"], "wrong partition size")
        args.extend(["--partition", f'{name}:readonly:{part["bytes"]}:group_basic',
                     "--image", f"{name}={path}"])
    subprocess.run(args, check=True)
    with image.open("rb") as stream:
        verify(stream, stock, hashes)
    report["sha256"][image.name] = digest(image)
    (out / "readback.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
