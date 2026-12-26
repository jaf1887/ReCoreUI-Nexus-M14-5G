"""Offline init graph for the pinned M14, M17 and Core partition sets."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
import sys

from metadata import inventory

CRITICAL = {
    "zygote": "/system/bin/app_process64",
    "zygote_secondary": "/system/bin/app_process32",
    "apexd-bootstrap": "/system/bin/apexd",
    "art_boot": "/apex/com.android.art/bin/art_boot",
    "derive_classpath": "/apex/com.android.sdkext/bin/derive_classpath",
    "derive_sdk": "/apex/com.android.sdkext/bin/derive_sdk",
    "bpfloader": "/apex/com.android.tethering/bin/netbpfload",
    "servicemanager": "/system/bin/servicemanager",
    "surfaceflinger": "/system/bin/surfaceflinger",
    "vold": "/system/bin/vold",
}


def variants(paths, sdk):
    chosen = {}
    for path in paths:
        m = re.fullmatch(r"(.+)\.([0-9]*)rc", path.name)
        if m:
            key = path.parent/m[1]
            version = int(m[2] or 0)
            if version <= sdk and (key not in chosen or chosen[key][0] < version):
                chosen[key] = (version, path)
    return sorted(path for _, path in chosen.values())


def declarations(text):
    current = None
    for line in text.replace("\\\n", " ").splitlines():
        parts = line.partition("#")[0].split()
        if not parts:
            continue
        if parts[0] in ("service", "import", "on"):
            if current:
                yield current
            current = None
        if parts[0] == "service":
            current = [parts[1], parts[2], False]
        elif parts[0] == "override" and current:
            current[2] = True
    if current:
        yield current


def collect(root, system, vendor, records=None):
    base = root/system/"system"
    parts = {"system": base/"system", "system_ext": base/"system/system_ext",
             "apex": root/(system+"-apex-check")}
    parts.update({k: root/vendor/k for k in ("vendor", "product", "odm")})
    sdk = 37 if system == "m17-fixed" else 35
    props = (parts["vendor"]/"build.prop").read_text().splitlines()
    if "ro.zygote=zygote64_32" not in props:
        raise ValueError("unexpected zygote")
    seen, imports, starts, services, overrides = set(), set(), set(), {}, {}

    def locate(name):
        path = PurePosixPath(name)
        if path.root != "/" or ".." in path.parts or len(path.parts) < 2:
            raise ValueError("invalid init path " + name)
        first = path.parts[1]
        candidate = parts.get(first, base/first).joinpath(*path.parts[2:])
        if not candidate.parent.resolve().is_relative_to(root):
            raise ValueError("unexpected host redirect")
        return candidate

    def read(path):
        if path in seen:
            return
        if not path.resolve(strict=True).is_relative_to(root):
            raise ValueError("external init script")
        seen.add(path)
        raw = path.read_bytes()
        if records is not None and path.is_relative_to(base):
            key = "/"+path.relative_to(base).as_posix()
            if records[key][-1] != hashlib.sha256(raw).hexdigest():
                raise ValueError("Core init script mismatch " + key)
        text = raw.decode(errors="replace")
        for name, exe, override in declarations(text):
            if name in services:
                if not override:
                    raise ValueError("duplicate service " + name)
                overrides[name] = [services[name], exe]
            services[name] = exe
        for line in text.splitlines():
            words = line.partition("#")[0].split()
            if words[:1] == ["exec_start"]:
                starts.add(words[1])
            if words[:1] == ["import"]:
                name = words[1].replace("${ro.zygote}", "zygote64_32")
                if "$" in name or name.startswith("/prism/") or not locate(name).is_file():
                    imports.add(name)
                else:
                    read(locate(name))

    read(parts["system"]/"etc/init/hw/init.rc")
    for name in ("system", "system_ext", "vendor", "odm", "product"):
        for path in sorted((parts[name]/"etc/init").glob("*.rc")):
            read(path)
    for path in variants(parts["apex"].glob("*/etc/*rc"), sdk):
        read(path)
    missing = {}
    for name, exe in services.items():
        if "$" in exe:
            missing[name] = exe
            continue
        path = locate(exe)
        if not path.resolve().is_relative_to(root):
            raise ValueError("external service link " + name)
        if not path.is_file() or not path.stat().st_mode & 0o111:
            missing[name] = exe
        elif records is not None and path.is_relative_to(base):
            if path.is_symlink():
                link = records["/"+path.relative_to(base).as_posix()]
                if not stat.S_ISLNK(link[0]) or link[-1] != hashlib.sha256(bytes(path.readlink())).hexdigest():
                    raise ValueError("Core service link mismatch " + exe)
            key = "/"+path.resolve().relative_to(base).as_posix()
            mode, *_, sha = records[key]
            if not stat.S_ISREG(mode) or not mode & 0o111 or hashlib.sha256(path.read_bytes()).hexdigest() != sha:
                raise ValueError("Core executable mismatch " + key)
    return dict(scripts=len(seen), services=len(services), unresolved=missing,
                critical={k: services.get(k) for k in CRITICAL},
                outside_imports=sorted(imports), overrides=overrides,
                exec_start={k: services.get(k) for k in sorted(starts)})


def validate(reports):
    core = reports["core"]
    if core["critical"] != CRITICAL or CRITICAL.keys() & core["unresolved"].keys():
        raise ValueError("incomplete critical Core startup services")
    baseline = reports["stock14"], reports["stock17"]
    for name, path in core["unresolved"].items():
        if not any(r["unresolved"].get(name) == path for r in baseline):
            raise ValueError("new unresolved service " + name)
    if set(core["outside_imports"]).difference(*(r["outside_imports"] for r in baseline)):
        raise ValueError("new unresolved init import")
    starts = core["exec_start"]
    if not {"art_boot", "derive_classpath", "derive_sdk", "bpfloader", "apexd-bootstrap"} <= starts.keys():
        raise ValueError("missing startup action")
    if any(not path or (name in core["unresolved"] and name != "init_dev_config")
           for name, path in starts.items()):
        raise ValueError("missing exec_start executable")
    return dict(scripts=core["scripts"], services=core["services"], exec_start=len(starts),
                unresolved_exec_start=sorted(starts.keys() & core["unresolved"].keys()),
                unresolved_services=sorted(core["unresolved"]), runtime_verified=False)


def audit(root, data):
    a, b = "m14-tree", "m17-fixed"
    reports = dict(stock14=collect(root, a, a), stock17=collect(root, b, b),
                   core=collect(root, b, a, inventory(data/"system.rebuilt")))
    return dict(summary=validate(reports), cases=reports)


if __name__ == "__main__":
    print(json.dumps(audit(*[Path(a).resolve() for a in sys.argv[1:]]), indent=2))
