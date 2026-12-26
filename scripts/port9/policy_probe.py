"""Inspect a transient AOSP init compilation in memory, never install or save it."""
import json
import os
from pathlib import Path
import subprocess
import sys

def inspect(path, fd):
    import setools
    policy = setools.SELinuxPolicy(path)
    labels = [str(g.context.type_) for g in policy.genfscons()
              if g.fs == "sysfs" and g.path == "/bus/usb/devices"]
    if len(labels) != 1 or policy.version != 30 or policy.permissives_count:
        raise ValueError("unexpected USB context, policy version or permissive types")
    label = labels[0]
    writers = sorted(subprocess.check_output(["./policy-tools/policy_writers", path, label],
                                             pass_fds=(fd,), text=True).splitlines())
    return dict(version=policy.version, permissive=policy.permissives_count,
                usb_label=label, usb_possible_file_writers=writers)


def precompiled(framework, hardware, product=None):
    candidates = [hardware/p/"etc/selinux/precompiled_sepolicy" for p in ("odm", "vendor")]
    binary = next(p for p in candidates if p.is_file())
    ids = {}
    for key, folder in [("plat", "system/system"), ("system_ext", "system/system/system_ext"),
                        ("product", "product")]:
        suffix = key + "_sepolicy_and_mapping.sha256"
        source = product if key == "product" and product is not None else framework
        actual = source/folder/"etc/selinux"/suffix
        expected = binary.with_name(binary.name + "." + suffix)
        if not actual.exists() and not expected.exists():
            ids[key] = "both absent"
        elif not actual.is_file() or not expected.is_file():
            ids[key] = "missing counterpart"
        else:
            a, b = (p.read_bytes().splitlines()[0] for p in (actual, expected))
            ids[key] = "match" if a and a == b else "different"
    return dict(location=str(binary.relative_to(hardware)), identifiers=ids,
                eligible=all(v in ("match", "both absent") for v in ids.values()))


def probe(framework, hardware, files):
    # Mirror OpenSplitPolicy only for offline analysis. Strict compilation is independent.
    fd = os.memfd_create("init-policy-probe")
    try:
        path = "/proc/self/fd/" + str(fd)
        subprocess.run(["./policy-tools/secilc39", "-m", "-M", "true", "-G", "-N",
                        "-c", "30", "-o", path, "-f", "/dev/null", *files],
                       pass_fds=(fd,), check=True)
        if os.environ.get("RECORE_HEATMAP_PROBE") == "1":
            from counter_policy import heatmap_access
            return dict(missing_unconditional=heatmap_access("./policy-tools/counter_access", path, fd),
                        strict_policy_verified=False, runtime_verified=False)
        if os.environ.get("RECORE_COUNTER_PROBE") == "1":
            import setools
            from counter_policy import inspect_counter
            policy = setools.SELinuxPolicy(path)
            if policy.version != 30 or policy.permissives_count:
                raise ValueError("unexpected policy version or permissive types")
            return dict(counter_probe=inspect_counter(policy, framework, hardware, path, fd),
                        strict_policy_verified=False)
        return dict(precompiled=precompiled(framework, hardware, Path(os.getenv("RECORE_PRODUCT_ROOT", str(framework)))),
                    init_probe=inspect(path, fd))
    finally:
        os.close(fd)


if __name__ == "__main__":
    result = probe(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:])
    print(json.dumps(result, indent=2))
    if any(result.get("missing_unconditional", {}).values()):
        sys.exit(2)
