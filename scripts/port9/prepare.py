"""Resumable offline analysis of Samsung AP super images. No installation."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import time

import images
import intake
import logical


def sha(path):
    with path.open("rb") as f:
        return intake.digest(f)


def snapshot(root):
    h = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        name = str(path.relative_to(root))
        if path.is_symlink():
            value = ["link", os.readlink(path)]
        elif path.is_file():
            value = ["file", sha(path)]
        elif path.is_dir():
            value = ["directory"]
        else:
            raise ValueError("unsupported file " + name)
        h.update(json.dumps([name, value]).encode())
    return h.hexdigest()


def event(work, stage, status):
    print(stage, status, flush=True)
    with (work/"events.jsonl").open("a") as f:
        print(json.dumps(dict(stage=stage, status=status, time=time.time())), file=f)


def step(work, name, source, action):
    dest = work/name
    marker = dest/"checkpoint.json"
    if dest.exists():
        record = json.loads(marker.read_text())
        if (dest.is_symlink() or (dest/"data").is_symlink() or not (dest/"data").is_dir()
                or record["input"] != source or snapshot(dest/"data") != record["output"]):
            raise ValueError("stale or modified checkpoint " + name + ", choose a fresh workspace")
        event(work, name, "rechecked")
        return record["output"]
    event(work, name, "started")
    try:
        with tempfile.TemporaryDirectory(dir=work) as tmp:
            stage = Path(tmp)/name
            stage.mkdir()
            action(stage/"data")
            if not (stage/"data").is_dir():
                raise ValueError("missing stage output")
            result = snapshot(stage/"data")
            (stage/"checkpoint.json").write_text(json.dumps(dict(input=source, output=result)))
            stage.rename(dest)
        event(work, name, "finished")
        return result
    except BaseException:
        event(work, name, "failed")
        raise


def validate(role, digest):
    if role not in ("target", "primary") or not re.fullmatch("[0-9a-f]{64}", digest):
        raise ValueError("expected target or primary and a lowercase SHA-256")
    pin = intake.CAT[role]["sha256"]
    if pin and pin != digest:
        raise ValueError("reference digest mismatch")


def containers(role, archive, digest, output):
    report = intake.inspect(role, archive, digest, output)
    for name in ("AP-super.img.lz4", "AP-vbmeta_system.img.lz4"):
        info = report["images"][name]
        if role == "target" and info != intake.CAT[role]["containers"][name]:
            raise ValueError("unexpected target image " + name)


def split(source, output):
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        raw = Path(tmp)/"super.img"
        images.normalise(source/"AP-super.img.lz4", raw, 32 << 30)
        with raw.open("rb") as f:
            layout = logical.layout(f)
            if not {"system", "vendor", "product"} <= layout["partitions"].keys():
                raise ValueError("unexpected super layout")
            logical.extract(f, layout, output)
        images.normalise(source/"AP-vbmeta_system.img.lz4", output/"vbmeta_system.img", 16 << 20)


def run(role, archive, digest, work):
    validate(role, digest)
    work = work.resolve()
    if work.is_relative_to(intake.ROOT):
        raise ValueError("store firmware outside the repository")
    work.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (work/".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        identity = role + ":" + intake.CAT[role]["build"] + ":" + digest
        if (work/"containers").exists():
            with archive.open("rb") as f:
                verified = intake.archive_fingerprints(f, intake.CAT[role].get("catalogue_zip"))
            if verified["sha256"] != digest:
                raise ValueError("source archive changed")
        first = step(work, "containers", identity,
                     lambda dest: containers(role, archive, digest, dest))
        step(work, "logical", first, lambda dest: split(work/"containers/data", dest))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("role", choices=["target", "primary"])
    p.add_argument("archive", type=Path)
    p.add_argument("sha256")
    p.add_argument("workspace", type=Path)
    a = p.parse_args()
    run(a.role, a.archive, a.sha256, a.workspace)
