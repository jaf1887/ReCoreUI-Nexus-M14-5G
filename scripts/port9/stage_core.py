"""Stage verified logical inputs for offline Core migration. Never creates a flashable package."""
import argparse
from contextlib import ExitStack
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

import core
import intake
import prepare

FRAMEWORK = {"system", "product", "system_ext"}
HARDWARE = {"vendor", "odm", "system_dlkm", "vendor_dlkm", "odm_dlkm"}
BLOCK = 4096


def align(value, boundary):
    return (value + boundary - 1) // boundary * boundary


def selection(target, donor):
    """Select only the explicitly known logical partitions; no donor hardware."""
    t = target["partitions"]
    d = donor["partitions"]
    if not {"system", "product", "vendor", "odm"} <= t.keys():
        raise ValueError("incomplete target layout")
    if set(t) - (FRAMEWORK | HARDWARE) or set(d) - (FRAMEWORK | HARDWARE):
        raise ValueError("unreviewed logical partition role")
    if (set(t) & FRAMEWORK) != (set(d) & FRAMEWORK):
        raise ValueError("framework partition layout requires explicit migration")
    if target["device"] != "super" or target["slot"] != 0:
        raise ValueError("unsupported target metadata")
    alignment = target["alignment"]
    if alignment < BLOCK or alignment % BLOCK or alignment & (alignment - 1):
        raise ValueError("unsupported target alignment")
    # Conservative packing estimate, not an lpmake layout. Include the metadata
    # copies and worst-case padding between selected logical partitions.
    reserved = align(12288 + 2 * target["slots"] * target["metadata_size"], alignment)
    cursor = reserved
    groups = {g["name"]: {"used": 0, "maximum": g["maximum"]} for g in target["groups"]}
    if len(groups) != len(target["groups"]):
        raise ValueError("duplicated groups")
    selected = {}
    for name, part in t.items():
        role = "primary" if name in FRAMEWORK else "target"
        source = d[name] if role == "primary" else part
        length = source["bytes"]
        if (not isinstance(length, int) or length <= 0 or length % BLOCK
                or source["filesystem"] != "erofs"
                or not re.fullmatch("[0-9a-f]{64}", source["sha256"])):
            raise ValueError("invalid logical image " + name)
        if part["group"] not in groups or not groups[part["group"]]["maximum"]:
            raise ValueError("unbounded or unknown target group")
        groups[part["group"]]["used"] += length
        cursor = align(cursor, alignment) + length
        selected[name] = dict(role=role, bytes=length, sha256=source["sha256"],
                              filesystem="erofs", group=part["group"], attributes=part["attributes"])
    for group in groups.values():
        group["remaining"] = group["maximum"] - group["used"]
        if group["remaining"] < 0:
            raise ValueError("target group capacity exceeded")
    if cursor > target["capacity"]:
        raise ValueError("conservative aligned physical capacity exceeded")
    return dict(partitions=selected, groups=groups, conservative_physical_bytes=cursor,
                physical_capacity_bytes=target["capacity"], estimated_only=True)


def copy_verified(source, destination, record):
    if source.is_symlink() or not source.is_file() or source.stat().st_size != record["bytes"]:
        raise ValueError("missing, linked or wrong-size logical source")
    h = hashlib.sha256()
    length = 0
    with source.open("rb") as src, destination.open("xb") as dst:
        for block in iter(lambda: src.read(4 << 20), b""):
            length += len(block)
            if length > record["bytes"]:
                raise ValueError("logical source grew during copy")
            h.update(block)
            dst.write(block)
        dst.flush()
        os.fsync(dst.fileno())
    if length != record["bytes"] or h.hexdigest() != record["sha256"] or prepare.sha(destination) != record["sha256"]:
        raise ValueError("logical source or staged image digest mismatch")


def stage(target_dir, donor_dir, output, plan, comparison):
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    if shutil.disk_usage(output.parent).free < sum(p["bytes"] for p in plan["partitions"].values()) + (16 << 20):
        raise ValueError("insufficient staging space")
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        draft = Path(tmp)/"core-inputs"
        draft.mkdir(mode=0o700)
        logical = draft/"logical"
        logical.mkdir()
        for name, record in plan["partitions"].items():
            source = (donor_dir if record["role"] == "primary" else target_dir)/(name+".img")
            copy_verified(source, logical/(name+".img"), record)
        manifest = dict(status="unmodified migration inputs; NOT a ROM or release",
                        flashable=False, source_comparison=comparison, **plan)
        core.write(draft/"manifest.json", manifest)
        (draft/"NOT_FLASHABLE.txt").write_text(
            "Unmodified logical migration inputs only. Mixed source AVB signatures are NOT a valid M14 chain.\n"
            "No installer, super, boot, vbmeta, modem or recovery is produced. Do not flash.\n"
            "Complete target thermal/SELinux/VINTF/driver and framework migration before packaging.\n")
        if output.exists() or output.is_symlink():
            raise FileExistsError(output)
        draft.rename(output)
    return manifest


def run(target, donor, digest, avbtool, fsck, output):
    target, donor, output = map(Path.resolve, (target, donor, output))
    if (target == donor or target.is_relative_to(donor) or donor.is_relative_to(target)
            or output.is_relative_to(target) or output.is_relative_to(donor)
            or output.is_relative_to(intake.ROOT)
            or target.is_relative_to(intake.ROOT) or donor.is_relative_to(intake.ROOT)):
        raise ValueError("use separate private target, primary and output locations outside the repository")
    if output.exists() or not output.parent.is_dir():
        raise ValueError("use a fresh output in an existing private directory")
    prepare.validate("primary", digest)
    with ExitStack() as stack:
        for work in sorted((target, donor)):
            if not work.is_dir():
                raise ValueError("prepared input workspace missing")
            lock = stack.enter_context((work/".lock").open("a"))
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        # Re-run comparison under both locks; do not trust supplied JSON as approval.
        report = core.compare(target, donor, digest, avbtool, fsck)
        if report["mode"] != "donor comparison" or report["missing"] or report["unresolved"]:
            raise ValueError("donor comparison did not pass")
        td, dd = target/"logical/data", donor/"logical/data"
        plan = selection(json.loads((td/"layout.json").read_text()),
                         json.loads((dd/"layout.json").read_text()))
        return stage(td, dd, output, plan, report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("target", type=Path)
    p.add_argument("primary", type=Path)
    p.add_argument("sha256")
    p.add_argument("avbtool", type=Path)
    p.add_argument("fsck", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    report = run(a.target, a.primary, a.sha256, a.avbtool, a.fsck, a.output)
    print(json.dumps({"status": report["status"], "partitions": list(report["partitions"]),
                      "flashable": False}, indent=2))
