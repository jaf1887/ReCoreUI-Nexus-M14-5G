"""Offline Samsung archive intake. No mounting or device writes."""
import argparse
from odin import verify
import hashlib
import json
import re
import shutil
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CAT = json.loads((ROOT / "FIRMWARE_MANIFEST.json").read_text())
PART = re.compile(r"([a-z0-9_]+)\.img(?:\.lz4)?")
PACK = re.compile(r"(HOME_CSC|AP|BL|CP|CSC)_[\w.-]+\.tar(?:\.md5)?")
LIMIT = 48 << 30


def digest(f):
    h = hashlib.sha256()
    for block in iter(lambda: f.read(4 << 20), b""):
        h.update(block)
    return h.hexdigest()


def archive_fingerprints(f, catalogue=None):
    sha = hashlib.sha256()
    md5 = hashlib.md5(usedforsecurity=False)
    size = 0
    for block in iter(lambda: f.read(4 << 20), b""):
        sha.update(block)
        md5.update(block)
        size += len(block)
    record = dict(bytes=size, sha256=sha.hexdigest(), md5=md5.hexdigest())
    if catalogue and (record["bytes"] != catalogue["bytes"] or record["md5"] != catalogue["md5"]):
        raise ValueError("archive differs from pinned catalogue size or MD5")
    return record


def properties(path):
    props = {}
    for line in path.read_text().splitlines():
        k, sep, v = line.strip().partition("=")
        if sep and not k.startswith("#"):
            if k in props and props[k] != v:
                raise ValueError("conflicting " + k)
            props[k] = v
    for key, value in {"ro.build.version.release": "17",
                       "ro.build.version.sdk": "37",
                       "ro.build.version.oneui": "90000",
                       "ro.build.PDA": CAT["primary"]["build"]}.items():
        if props.get(key) != value:
            raise ValueError("review property " + key)
    return "property checks only"


def inspect(role, archive, expected, dest):
    info = CAT[role]
    with archive.open("rb") as f:
        fingerprints = archive_fingerprints(f, info.get("catalogue_zip"))
        if fingerprints["sha256"] != expected:
            raise ValueError("SHA-256 mismatch")
        f.seek(0)
        with zipfile.ZipFile(f) as z:
            packs = {}
            for item in z.infolist():
                match = PACK.fullmatch(item.filename)
                if not match or match[1] in packs or item.file_size < 1:
                    raise ValueError("unexpected or repeated package")
                packs[match[1]] = item
            if not {"AP", "BL", "CP", "CSC"} <= packs.keys():
                raise ValueError("incomplete firmware")
            for key in ("AP", "BL"):
                if not packs[key].filename.startswith(key + "_" + info["build"] + "_"):
                    raise ValueError("wrong model or build")
            total = sum(i.file_size for i in packs.values())
            if total > LIMIT or total * 2 > shutil.disk_usage(dest.parent).free:
                raise ValueError("size or space limit")
            if dest.exists():
                raise FileExistsError(dest)
            with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
                out = Path(tmp) / "verified"
                out.mkdir()
                images = {}
                size = 0
                for key, item in packs.items():
                    raw = out / item.filename
                    with z.open(item) as src, raw.open("xb") as dst:
                        shutil.copyfileobj(src, dst, 4 << 20)
                    if raw.name.endswith('.md5'):
                        verify(raw)
                    with tarfile.open(raw, "r:") as tar:
                        for member in tar:
                            name = member.name.removeprefix("./")
                            if member.isdir() and name == "meta-data":
                                continue
                            if member.isfile() and name in ("meta-data/fota.zip", "meta-data/download-list.txt"):
                                continue
                            if not member.isfile() or "/" in name or "\\" in name:
                                raise ValueError("unsafe tar entry")
                            if not PART.fullmatch(name):
                                continue
                            size += member.size
                            if size > LIMIT or member.size <= 0:
                                raise ValueError("invalid image size")
                            image = out / (key + "-" + name)
                            with tar.extractfile(member) as src, image.open("xb") as dst:
                                shutil.copyfileobj(src, dst, 4 << 20)
                            with image.open("rb") as src:
                                images[image.name] = dict(bytes=member.size, sha256=digest(src))
                if not any(k.startswith("AP-") for k in images):
                    raise ValueError("no AP images")
                report = dict(role=role, build=info["build"], sha256=expected,
                              bytes=fingerprints["bytes"], images=images, status="containers only")
                if info.get("catalogue_zip"):
                    report["catalogue_md5"] = fingerprints["md5"]
                (out / "inventory.json").write_text(json.dumps(report, indent=2, sort_keys=True))
                out.rename(dest)
                return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(required=True, dest="mode")
    arc = commands.add_parser("archive")
    arc.add_argument("role", choices=CAT)
    arc.add_argument("file", type=Path)
    arc.add_argument("sha256")
    arc.add_argument("output", type=Path)
    commands.add_parser("properties").add_argument("file", type=Path)
    commands.add_parser("verify-donor").add_argument("file", type=Path)
    args = parser.parse_args()
    if args.mode == "archive":
        print(json.dumps(inspect(args.role, args.file, args.sha256, args.output)))
    elif args.mode == "verify-donor":
        with args.file.open("rb") as f:
            result = archive_fingerprints(f, CAT["primary"]["catalogue_zip"])
        result["status"] = "catalogue match only; independent trust and SHA-256 verification still required"
        print(json.dumps(result, indent=2))
    else:
        print(properties(args.file))
