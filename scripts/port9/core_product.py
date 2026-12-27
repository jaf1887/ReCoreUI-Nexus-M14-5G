"""Isolated Core03 product adaptation for DZI1 apps on DZK6."""
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from avb_trial import digest
from metadata import inventory, stream, compare

SOURCE = "ffcfe633cb84c757b107bac5b8a8196ff392988ce32657dd38fffe617d1df8fe"
XML = "etc/permissions/privapp-permissions-google-product.xml"
LOCK = "android.permission.SUBSCRIBE_TO_KEYGUARD_LOCKED_STATE"
EXEC = "android.permission.EXECUTE_APP_FUNCTIONS"
GMS = "com.google.android.gms"
SEARCH = "com.google.android.googlequicksearchbox"
GAPS = {GMS: {LOCK}, SEARCH: {LOCK, EXEC}}


def manifest(path):
    return subprocess.check_output(["aapt", "dump", "xmltree", path, "AndroidManifest.xml"],
                                   text=True, errors="replace")


def declarations(text, privileged=False):
    found = set()
    for block in re.split(r"(?m)^ +E: ", text):
        tag = block.split(" ", 1)[0]
        if tag not in ({"permission"} if privileged else {"uses-permission", "uses-permission-sdk-23"}):
            continue
        name = re.search(r'android:name\([^)]+\)="([^"]+)"', block)
        if not name:
            raise ValueError("unparsed permission")
        if privileged:
            level = re.search(r"protectionLevel.*?\)(0x[\da-f]+)", block)
            if not level or not int(level[1], 16) & 16:
                continue
        else:
            for attr, default in (("minSdkVersion", 1), ("maxSdkVersion", 10000)):
                value = re.search(attr + r".*?\)(0x[\da-f]+)", block)
                if attr in block and not value:
                    raise ValueError("unknown SDK constraint")
                sdk = int(value[1], 16) if value else default
                if (default == 1 and sdk > 37) or (default != 1 and sdk < 37):
                    break
            else:
                found.add(name[1])
            continue
        found.add(name[1])
    return found


def edit(raw, donor, gaps):
    if gaps != GAPS:
        raise ValueError("unexpected permission delta")
    text = raw.decode()
    for package, names in GAPS.items():
        marker = '<privapp-permissions package="' + package + '">'
        if text.count(marker) != 1:
            raise ValueError("ambiguous target package")
        path = f"./privapp-permissions[@package='{package}']"
        grants = {e.get("name") for e in donor.findall(path + "/permission")}
        existing = {e.get("name") for e in ET.fromstring(text).findall(path + "/*")}
        if not names <= grants or names & existing:
            raise ValueError("permission control mismatch")
        text = text.replace(marker, marker + "".join(
            f'\n        <deny-permission name="{n}"/>' for n in sorted(names)))
    ET.fromstring(text)
    return text.encode()


def patch(root):
    target, donor = root/"m14-tree/product", root/"m17-fixed/product"
    framework = donor.parent/"system/system/framework/framework-res.apk"
    if (digest(framework) != "f940583d2502e59727db70d79984a1b4146dedb72a4df8c813f614f0e40d6628"
            or digest(donor/XML) != "5ba44d02f01e76509b0062e6ad0254f0dadc6560ae1d01828cc4dcb07abb0204"):
        raise ValueError("unexpected donor permission inputs")
    props = (target.parent/"vendor/build.prop").read_text().splitlines()
    if {p for p in props if p.startswith("ro.control_privapp_permissions=")} != {
            "ro.control_privapp_permissions=enforce"}:
        raise ValueError("expected privileged permission enforcement")
    privileged = declarations(manifest(framework), True)
    if len(privileged) != 437:
        raise ValueError("unexpected SDK 37 framework")
    rules = {}
    for xml in (target/"etc/permissions").glob("*.xml"):
        for group in ET.parse(xml).findall("privapp-permissions"):
            rules.setdefault(group.get("package"), set()).update(
                e.get("name") for e in group if e.tag in ("permission", "deny-permission"))
    apps = {}
    for apk in (target/"priv-app").glob("*/*.apk"):
        text = manifest(apk)
        package = re.search(r'package="([^"]+)"', text)[1]
        requests = declarations(text)
        if package in apps or not requests:
            raise ValueError("unexpected product app " + package)
        apps[package] = (requests & privileged) - rules.get(package, set())
    if len(apps) != 15:
        raise ValueError("unexpected product package count")
    return edit((target/XML).read_bytes(), ET.parse(donor/XML),
                {k: v for k, v in apps.items() if v})


def assemble(root, out, verify):
    source = out/"product.source"
    if digest(source) != SOURCE:
        raise ValueError("wrong DZI1 product inventory")
    data = inventory(source)
    base = root/"m14-tree/product"
    overlay = out/"product-overlay"
    xml = overlay/XML
    name = "/"+XML
    if digest(base/XML) != data[name][-1]:
        raise ValueError("wrong target rules")
    expected = patch(root)
    if verify:
        if xml.read_bytes() != expected:
            raise ValueError("changed product overlay")
    else:
        xml.parent.mkdir(parents=True, exist_ok=False)
        xml.write_bytes(expected)
    data[name] = (*data[name][:-1], digest(xml))
    if verify:
        compare(data, inventory(out/"product.rebuilt"))
    else:
        stream(data, base, sys.stdout.buffer, {name: overlay})


if __name__ == "__main__":
    if sys.argv[1] not in ("tar", "verify"):
        raise SystemExit("expected tar or verify")
    assemble(Path(sys.argv[2]).resolve(strict=True), Path(sys.argv[3]).resolve(strict=True),
             sys.argv[1] == "verify")
