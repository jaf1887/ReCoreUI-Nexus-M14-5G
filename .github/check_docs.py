"""Validate local Markdown links, README theme assets and Nexus identity offline."""
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import struct
import subprocess
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
BRAND = ROOT / "assets/brand"
DOCS = sorted(ROOT.glob("*.md")) + sorted((ROOT / "docs").rglob("*.md"))
md = MarkdownIt("commonmark", {"html": True}).enable("table")


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ("href", "src", "srcset"):
                self.urls.append(value)


def check_doc(path):
    text = path.read_text(encoding="utf-8")
    require(text.startswith(("# ", "![", "<picture>")), f"missing introduction in {path}")
    require(text.count("~~~") % 2 == 0 and text.count("```") % 2 == 0,
            f"unclosed code block in {path}")
    parsed = Links()
    parsed.feed(md.render(text))
    for url in parsed.urls:
        link = urlsplit(url)
        if link.scheme:
            require(link.scheme == "https" and link.hostname, f"unexpected URL {url}")
            continue
        dest = (path.parent / unquote(link.path)).resolve() if link.path else path
        require(not link.netloc and dest.is_relative_to(ROOT) and dest.exists(),
                f"{path.name} points to missing or external file {url}")
        if link.fragment:
            headings = re.findall(r"^#+ (.+)$", dest.read_text(encoding="utf-8"), re.M)
            anchors = [re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings]
            require(unquote(link.fragment) in anchors, f"broken anchor {url} in {path.name}")
    return len(parsed.urls)


def check_art():
    for path in BRAND.glob("*.svg"):
        root = ET.parse(path).getroot()
        require(root.tag == "{http://www.w3.org/2000/svg}svg" and root.get("viewBox"), path)
        for node in root.iter():
            require(node.tag.split("}")[-1] not in {"script", "foreignObject", "image"}, path)
            require(all(not k.startswith("on") and not k.endswith("href") for k in node.attrib), path)
        subprocess.run(["rsvg-convert", str(path)], stdout=subprocess.DEVNULL, check=True)
    for stem, expected in {"banner-light": (1440, 456), "banner-dark": (1440, 456),
                           "social-preview": (1280, 640), "documentation-header": (1280, 144)}.items():
        file = BRAND / (stem + ".png")
        data = file.read_bytes()
        require(data.startswith(b"\x89PNG\r\n\x1a\n") and struct.unpack(">II", data[16:24]) == expected, file)
        require(data.endswith(b"IEND\xaeB\x60\x82"), f"truncated {file}")
    require((BRAND / "social-preview.png").stat().st_size < 1_000_000, "preview too large")


if __name__ == "__main__":
    count = sum(check_doc(path) for path in DOCS)
    check_art()
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for theme in ("dark", "light"):
        require(f"prefers-color-scheme: {theme}" in readme, f"missing {theme} theme")
    build = json.loads((ROOT / "BUILD_MANIFEST.json").read_text())
    progress = json.loads((ROOT / "PROGRESS.json").read_text())
    require(build["project"] == "ReCoreUI Nexus" and build["target"] == "m14x", "identity mismatch")
    require(build["display_names"]["Core"] == build["target_release"] == progress["target_release"],
            "Core release target mismatch")
    require(progress["rebrand"]["repository"] + "/actions/workflows/port9.yml/badge.svg?branch=" +
            progress["branch"] in readme, "wrong CI badge")
    print(f"Checked {len(DOCS)} Markdown files, {count} link and image references, artwork and metadata.")
