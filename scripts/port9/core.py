"""Check Core inputs independently of the historical ReCoreUI builder."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import apex_scan
import avb_audit
import intake
import native
import prepare
import thermal
import vintf

BASE = Path(__file__).resolve().parent


def write(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")


def check_images(directory, tool, role):
    result = {}
    avb_audit.inspect(tool, directory, "vbmeta_system", result)
    record = result["vbmeta_system"]
    layout = json.loads((directory/"layout.json").read_text())
    parts = layout["partitions"]
    if (record["flags"] or set(result) != {"vbmeta_system"} or
            set(record["checks"]) != set(parts) or not all(record["checks"].values())):
        raise ValueError("incomplete AVB logical partition verification")
    if role == "target" and layout != intake.CAT["target"]["layout"]:
        raise ValueError("unexpected target partition geometry or contents")
    for name, part in parts.items():
        if part["filesystem"] != "erofs":
            raise ValueError("review filesystem for " + name)
    return sorted(parts)


def extract(source, output, fsck, parts):
    output.mkdir()
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        tmp = Path(temp)
        shutil.copyfile(fsck, tmp/"fsck.erofs")
        (tmp/"fsck.erofs").chmod(0o555)
        tmp.chmod(0o711)
        for part in parts:
            cmd = ["./fsck.erofs", "--extract=tree", "partition.img"]
            tree = tmp/"tree"
            tree.mkdir()
            if os.geteuid() == 0:
                import pwd
                user = pwd.getpwnam("nobody")
                os.chown(tree, user.pw_uid, user.pw_gid)
                cmd = ["setpriv", "--reuid=nobody", "--regid="+str(user.pw_gid),
                       "--clear-groups", "--no-new-privs"] + cmd
            image = tmp/"partition.img"
            os.link(source/(part+".img"), image)
            try:
                subprocess.run(cmd, cwd=tmp, check=True)
            finally:
                image.unlink()
            if not any(tree.iterdir()) and part in ("system", "vendor", "product"):
                raise ValueError("empty " + part)
            tree.rename(output/part)


def require_props(root, path, required):
    lines = thermal.read(root, path).decode().splitlines()
    for key, value in required.items():
        if [line for line in lines if line.startswith(key+"=")] != [key+"="+value]:
            raise ValueError("review " + key)


def identity(root, role):
    info = intake.CAT[role]
    require_props(root, "vendor/build.prop", {"ro.product.vendor.model": info["model"],
                                             "ro.product.vendor.device": info["play_device"],
                                             "ro.soc.model": "s5e8535"})
    path = "system/system/build.prop"
    require_props(root, path, {"ro.build.PDA": info["build"],
                               "ro.build.version.security_patch": info["patch"],
                               "ro.build.version.release": str(info["android"])})
    if role == "primary":
        intake.properties(root/path)
    else:
        require_props(root, path, {"ro.build.version.sdk": "35", "ro.build.version.oneui": "70000"})
        if thermal.audit(root) != json.loads((BASE/"m14-f-thermal.json").read_text()):
            raise ValueError("stock thermal contract mismatch")


def recheck(work, name, expected):
    path = work/name
    record = json.loads((path/"checkpoint.json").read_text())
    if (path.is_symlink() or (path/"data").is_symlink() or not (path/"data").is_dir()
            or record["input"] != expected or prepare.snapshot(path/"data") != record["output"]):
        raise ValueError("checkpoint mismatch " + name)
    return record["output"]


def source(work, role, digest, tool, fsck):
    prepare.validate(role, digest)
    tag = role + ":" + intake.CAT[role]["build"] + ":" + digest
    first = json.loads((work/"containers/checkpoint.json").read_text())
    if first["input"] != tag:
        raise ValueError("wrong firmware role, build or digest")
    if role == "primary":
        inventory = json.loads((work/"containers/data/inventory.json").read_text())
        catalogue = intake.CAT["primary"]["catalogue_zip"]
        if (inventory.get("catalogue_md5") != catalogue["md5"] or inventory.get("bytes") != catalogue["bytes"]
                or inventory.get("sha256") != digest):
            raise ValueError("donor catalogue verification missing; prepare in a fresh workspace")
    lp = recheck(work, "logical", first["output"])
    directory = work/"logical/data"
    parts = check_images(directory, tool, role)
    tree = work/"tree/data"
    checksum = prepare.step(work, "tree", lp+":"+prepare.sha(fsck),
                            lambda dest: extract(directory, dest, fsck, parts))
    identity(tree, role)
    return tree, checksum


def budget(target, primary):
    sizes = {k: v["bytes"] for k, v in target["partitions"].items()}
    if ("system_ext" in primary["partitions"]) != ("system_ext" in sizes):
        raise ValueError("system_ext layout requires explicit migration")
    for name in ("system", "product", "system_ext"):
        if name in sizes:
            sizes[name] = primary["partitions"][name]["bytes"]
    groups = {}
    for group in target["groups"]:
        used = sum(size for part, size in sizes.items()
                   if target["partitions"][part]["group"] == group["name"])
        if used:
            groups[group["name"]] = dict(used=used, maximum=group["maximum"],
                                        remaining=group["maximum"]-used)
    return groups


def compare(target_work, donor_work, digest, avbtool, fsck):
    tool = avb_audit.load(avbtool)
    if donor_work:
        prepare.validate("primary", digest)
        tag = "primary:" + intake.CAT["primary"]["build"] + ":" + digest
        if json.loads((donor_work/"containers/checkpoint.json").read_text())["input"] != tag:
            raise ValueError("not the pinned primary firmware")
    target, target_hash = source(target_work, "target", intake.CAT["target"]["sha256"], tool, fsck)
    framework = target
    framework_hash = target_hash
    active = target_work
    if donor_work:
        active = donor_work
        framework, framework_hash = source(donor_work, "primary", digest, tool, fsck)
    device = vintf.scan(target)
    if device["target_level"] != "7":
        raise ValueError("unexpected M14 VINTF target level")
    matrix = ET.fromstring(thermal.read(framework, "system/system/etc/vintf/compatibility_matrix.7.xml"))
    if matrix.tag != "compatibility-matrix" or matrix.get("level") != "7" or matrix.get("type") != "framework":
        raise ValueError("missing framework level 7 matrix")
    sizes = budget(intake.CAT["target"]["layout"],
                   json.loads((active/"logical/data/layout.json").read_text()))
    prepare.step(active, "apex", framework_hash, lambda out: apex_scan.prepare(framework, out, tool))
    result = native.graph(target, framework, active/"apex/data")
    provenance = {path.name: prepare.sha(path) for path in sorted(BASE.glob("*.py"))
                  if not path.name.startswith("test_")}
    provenance.update(avbtool=prepare.sha(avbtool), fsck_erofs=prepare.sha(fsck),
                      firmware_manifest=prepare.sha(intake.ROOT/"FIRMWARE_MANIFEST.json"))
    report = dict(source_sha256=provenance, target_zip_sha256=intake.CAT["target"]["sha256"],
                  primary_zip_sha256=digest if donor_work else None,
                  inputs=[intake.CAT["target"]["build"]] + ([intake.CAT["primary"]["build"]] if donor_work else []),
                  mode="donor comparison" if donor_work else "stock control",
                  target_tree=target_hash, framework_tree=framework_hash,
                  groups=sizes, hardware_services=result["services"],
                  elf_files=result["unique_elfs"], missing=result["missing"],
                  unresolved=result["unresolved"], flashable=False)
    with tempfile.TemporaryDirectory(dir=active) as tmp:
        output = Path(tmp)/"report"
        output.mkdir()
        write(output/"summary.json", report)
        write(output/"native.json", result)
        write(output/"device.json", device)
        dest = active/("comparison-"+os.urandom(6).hex())
        output.rename(dest)
        print(dest/"summary.json", flush=True)
    if result["missing"] or result["unresolved"] or any(g["remaining"] < 0 for g in sizes.values()):
        raise ValueError("unresolved native dependencies or insufficient group capacity")
    print("Analysis only. No images built.")
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("target", type=Path)
    p.add_argument("avbtool", type=Path)
    p.add_argument("fsck", type=Path)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--stock-control", action="store_true")
    mode.add_argument("--primary", type=Path)
    p.add_argument("--sha256")
    args = p.parse_args()
    if args.primary and (not args.sha256 or args.target.resolve() == args.primary.resolve()):
        p.error("provide a separate primary workspace and its --sha256")
    locks = []
    for work in [args.target, args.primary]:
        if work:
            locks.append((work/".lock").open("a"))
            fcntl.flock(locks[-1], fcntl.LOCK_EX | fcntl.LOCK_NB)
    output = args.primary or args.target
    prepare.event(output, "comparison", "started")
    try:
        compare(args.target, args.primary, args.sha256, args.avbtool, args.fsck)
    except BaseException:
        prepare.event(output, "comparison", "failed")
        raise
    prepare.event(output, "comparison", "finished")
