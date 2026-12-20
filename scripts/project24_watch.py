"""Compare published M14x kernels. Never run downloaded code or extract ZIP paths."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import urllib.request
import zipfile
import zlib

UP = "MrPankaj24/Project-24"
OURS = "jaf1887/ReCoreUI-Nexus-M14-5G"
LIMIT = 96 * 1024 * 1024


def api(repo, path):
    url = "https://api.github.com/repos/" + repo + "/" + path
    with urllib.request.urlopen(url, timeout=30) as response:
        return json.load(response)


def latest(repo, pattern):
    for page in range(1, 6):
        rows = api(repo, f"releases?per_page=50&page={page}")
        for release in rows:
            for asset in release["assets"]:
                if re.fullmatch(pattern, asset["name"], re.I):
                    return release, asset
        if len(rows) < 50:
            break
    raise RuntimeError("Missing m14x release in " + repo)



def module_layout(image):
    """Find the arm64 PREL32 export table and adjacent symbol CRC table."""
    import struct

    def target(offset):
        return offset + struct.unpack_from("<i", image, offset)[0]

    def valid(offset):
        if not 0 < offset < len(image) - 4:
            return False
        name = target(offset)
        return offset < name < offset + 1200000 and re.match(
            rb"[A-Za-z0-9_]{1,255}\0", image[name:name+256])

    for match in re.finditer(b"\0module_layout\0", image):
        name = match.start()+1
        for pos in range(max(4, name-1200000) & ~3, name, 4):
            if target(pos) != name:
                continue
            left = right = pos
            while valid(left-12):
                left -= 12
            while valid(right+12):
                right += 12
            while left < pos and image[target(left)-1] != 0:
                left += 12
            count = (right-left)//12 + 1
            if not 1000 < count < 50000:
                continue
            crc = right+8
            offsets = [target(k) for k in range(left, right+1, 12)]
            names = [image[k:k+256].partition(b"\0")[0] for k in offsets]
            if (min(offsets) >= crc+4*count and len(set(names)) == count
                    and sum(a >= b for a, b in zip(names, names[1:])) == 1):
                return hex(struct.unpack_from("<I", image, crc+(pos-left)//3)[0])
    raise ValueError("Unknown module CRC layout")

def inspect(repo, pattern):
    release, asset = latest(repo, pattern)
    url = asset["browser_download_url"]
    if not url.startswith(f"https://github.com/{repo}/releases/download/"):
        raise ValueError("Unexpected asset location")
    with urllib.request.urlopen(url, timeout=60) as response:
        data = response.read(LIMIT + 1)
    digest = "sha256:" + hashlib.sha256(data).hexdigest()
    if len(data) > LIMIT or digest != asset["digest"]:
        raise ValueError("Unverified download")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        def read(name, limit):
            matches = [i for i in archive.infolist() if i.filename.removeprefix("./") == name]
            if len(matches) != 1 or matches[0].file_size > limit:
                raise ValueError("Invalid " + name)
            return archive.read(matches[0])
        image = read("Image", LIMIT)
        script = read("anykernel.sh", 128 * 1024)
    if image[56:60] != b"ARMd":
        raise ValueError("Expected arm64 kernel")
    start = image.index(b"IKCFG_ST") + 8
    gzip = zlib.decompressobj(31)
    config = gzip.decompress(image[start:start+1048576], 2097152)
    if not gzip.eof or not gzip.unused_data.startswith(b"IKCFG_ED"):
        raise ValueError("Invalid kernel configuration")
    options = set(config.splitlines())
    version = re.search(rb"Linux version ([0-9]+\.[0-9]+\.[0-9]+)", image)
    return dict(module_layout=module_layout(image), tag=release["tag_name"], published=release["published_at"],
                archive=digest, image=hashlib.sha256(image).hexdigest(),
                linux=version[1].decode(), device_check=b"do.devicecheck=1" in script.splitlines(),
                modules=[a["digest"] for a in release["assets"] if "modules" in a["name"].lower()],
                managers=[a["digest"] for a in release["assets"] if a["name"].endswith(".apk")],
                **{key: ("CONFIG_"+key+"=y").encode() in options for key in
                   ("MODULES", "MODVERSIONS", "CFI_CLANG", "SECURITY_SELINUX", "KSU", "TCP_CONG_BBR3")})


def snapshot():
    return dict(project24=inspect(UP, r"Project24-Kernel-m14x-BakaSU\.zip"),
                nexus=inspect(OURS, r"Nexus-M14x-DZI1-.*\.zip"),
                project24_head=api(UP, "commits/main")["sha"],
                kernel_head=api("devhunter1/android_kernel_samsung_s5e8535", "commits/lineage-24.0")["sha"],
                workflow=api(UP, "contents/.github/workflows/op_.yml")["sha"])


def validate(current, baseline):
    nexus = current["nexus"]
    failures = [key for key in ("device_check", "MODVERSIONS", "MODULES", "CFI_CLANG",
                                "SECURITY_SELINUX", "KSU") if not nexus[key]]
    if nexus["module_layout"] != "0x222dd63":
        failures.append("DZI1 module_layout")
    if failures:
        raise SystemExit("Nexus safety checks failed: " + ", ".join(failures))
    changes = [key for key in current if current[key] != baseline.get(key)]
    if changes:
        raise SystemExit("Review changes before updating baseline: " + ", ".join(changes))


if __name__ == "__main__":
    current = snapshot()
    report = json.dumps(current, indent=2, ensure_ascii=True)
    print(report)
    if "GITHUB_STEP_SUMMARY" in os.environ:
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf8") as out:
            out.write("## M14x daily comparison\n\n")
            for project in ("project24", "nexus"):
                info = current[project]
                state = "matches" if info["module_layout"] == "0x222dd63" else "INCOMPATIBLE with"
                out.write(f"* {project} Linux {info['linux']} module_layout {state} stock DZI1\n")
            out.write("\nA matching CRC does not prove bootability. Review all 297 modules before packaging.\n\n")
            out.write("~~~json\n" + report.replace("~", r"\u007e") + "\n~~~\n")
    validate(current, json.loads(Path(__file__).with_suffix(".json").read_bytes()))
