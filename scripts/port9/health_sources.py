"""Review the pinned DZK6 policy loader and enumerate packaged policy sources."""
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
from zipfile import ZipFile

import thermal
import thermal_limits
from thermal_names import ENUM, method, ordered, skin_consumer


def loader(text):
    hook = [line.strip() for line in method(text, "e").splitlines()
            if line.strip() and not line.strip().startswith((".", "#"))]
    if hook != ["const/4 p0, 0x0", "return-object p0"]:
        raise ValueError("alternate policy source needs review")
    ordered(method(text, "n"), "->k(Landroid/content/Context;)", "->g:Ljava/lang/String;",
            "->f(", "->e()", "if-nez", "->h:Ljava/lang/String;", "->f(", "->d(", "->m(", "->h(")
    ordered(method(text, "k"), '"ssrm_default"', "AssetManager;->list(", "List;->contains(",
            '"siop_default"', "->g:Ljava/lang/String;", '"siop_model"', "->h:Ljava/lang/String;")
    ordered(method(text, "f"), "->j(", "->b(Ljava/io/InputStream;")
    ordered(method(text, "j"), "Context;->getAssets()", "AssetManager;->open(", "Ln5/i0;->c:",
            "Ln5/a0;->a(", "AssetManager;->open(")
    ordered(method(text, "h"), "->i:Ljava/lang/String;", "->f(")


def overlay_target(manifest, temp):
    # Isolate binary XML from the APK's resource table, which old host aapt
    # cannot read for three DZI1 overlays. Never modify the input archive.
    with ZipFile(temp, "w") as out:
        out.writestr("AndroidManifest.xml", manifest)
    dump = subprocess.check_output(["aapt", "dump", "xmltree", temp, "AndroidManifest.xml"], text=True)
    targets = re.findall(r'android:targetPackage\([^)]*\)="([^"]+)"', dump)
    if len(targets) != 1:
        raise ValueError("ambiguous overlay target")
    return targets[0]


def inventory(root, temp):
    report = dict(apks=0, overlays=0, targeted=[], policy_archives=[])
    for apk in sorted(root.rglob("*.apk")):
        rel = apk.relative_to(root)
        if not apk.resolve().is_relative_to(root.resolve()):
            raise ValueError("external APK")
        with ZipFile(apk) as z:
            report["apks"] += 1
            if any("siop_" in s.lower() or "ssrm_default" in s.lower() for s in z.namelist()):
                report["policy_archives"].append(rel.as_posix())
            if "overlay" in rel.parts:
                report["overlays"] += 1
                if overlay_target(z.read("AndroidManifest.xml"), temp) == "com.sec.android.sdhms":
                    report["targeted"].append(rel.as_posix())
    return report


def audit(root, apk, digest):
    from health_callers import callbacks
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        raw = thermal.read(root/"m17-fixed", apk)
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("health APK changed")
        source = base/"donor.apk"
        source.write_bytes(raw)
        cp = str(root/"dex-tools/usr/share/java/*")+":/usr/share/java/*"
        name = "com/sec/android/sdhms/settings/k"
        subprocess.run(["java", "-cp", cp, "org.jf.baksmali.Main", "d", "--classes",
                        "L"+name+";,Lu0/d;,Lu0/f;,Lp3/d;,Lp3/e;,La0/b;,La1/g0;,La1/m;,La1/t;,La1/p;,Lj5/u;,Lj5/y;,Ln5/i0;,Lk5/a1;,Lk5/z0;,Lj5/d4;,Ln5/r0;,Lcom/sec/android/sdhms/settings/SiopExpression;,L"+ENUM+";", "-o", tmp, source], check=True)
        loader((base/(name+".smali")).read_text())
        scans = {tree: inventory(root/tree, base/"manifest.apk") for tree in ("m14-tree", "m17-fixed")}
        for tree, scan in scans.items():
            if ((scan["apks"], scan["overlays"]) != {"m14-tree": (397, 45), "m17-fixed": (413, 57)}[tree]
                    or scan["targeted"] or scan["policy_archives"] != [apk]):
                raise ValueError("policy sources changed in "+tree)
        return dict(limit_paths=thermal_limits.audit(base), subscriptions=subscriptions(root, base), callbacks=callbacks(base, True), inventory=scans, alternate_document="returns null", runtime_verified=False)


def transport(manifests):
    import xml.etree.ElementTree as ET
    found = set()
    for data in manifests:
        for hal in ET.fromstring(data).findall("hal"):
            name = hal.findtext("name")
            if name not in ("android.hardware.thermal", "vendor.samsung.hardware.thermal"):
                continue
            if hal.get("format") != "hidl" or hal.findtext("transport") != "hwbinder":
                raise ValueError("thermal transport changed")
            if name == "android.hardware.thermal":
                found.update(hal_list.text for hal_list in hal.findall("fqname"))
            elif (hal.findtext("version") == "1.0" and any(
                    i.findtext("name") == "ISehThermal" and i.findtext("instance") == "default"
                    for i in hal.findall("interface"))):
                found.add("@1.0::ISehThermal/default")
    if found != {"@1.0::IThermal/default", "@2.0::IThermal/default", "@1.0::ISehThermal/default"}:
        raise ValueError("unexpected thermal instances")
    return sorted(found)


def subscriptions(root, folder):
    def source(name):
        return (folder/(name+".smali")).read_text()
    selector = method(source("n5/i0"), "<clinit>")
    ordered(selector, 'const-string v2, "ssrm_default"',
            '"SEC_FLOATING_FEATURE_SYSTEM_CONFIG_SIOP_POLICY_FILENAME"',
            "SemFloatingFeature;->getString(", "move-result-object v5",
            "sput-object v5, Ln5/i0;->c:", "invoke-virtual {v5, v2}, Ljava/lang/String;->equals(",
            "if-eqz v5, :cond_1d5", 'const-string v5, "siop_a17x_s5e8535"',
            "sput-object v5, Ln5/i0;->c:", ":cond_1d5",
            "Ln5/i0;->x:Z", "Ln5/i0;->G0:Z", "sput-object v4, Ln5/i0;->c:",
            "Ln5/i0;->R0:Z", "sput-object v2, Ln5/i0;->c:")
    ordered(method(source("a1/g0"), "B"), "IThermal;->DESCRIPTOR", '"/default"',
            "ServiceManager;->isDeclared(", "move-result v0", "return v0")
    ordered(method(source("a0/b"), "e"), "Ln5/i0;->A1:Z", "if-nez v0, :cond_473",
            "La1/g0;->B()Z", "move-result v0", "if-eqz v0, :cond_46b",
            "new-instance v0, La1/g0;", "->j(Lb0/q;)", "goto :goto_473",
            ":cond_46b", "new-instance v0, La1/m;", "->j(Lb0/q;)", ":cond_473")
    hidl = source("a1/m")
    ordered(method(hidl, "I"), "V1_0/ISehThermal;->getService()")
    ordered(method(hidl, "R"), "ISehThermal;->sehRegisterThermalChangedCallback(")
    event = source("a1/t")
    ordered(method(event, "<clinit>"), "La1/p;-><init>()V", "La1/t;->c:La1/p;")
    ordered(method(event, "q"), "->containsKey(", "if-nez v0, :cond_b",
            "La1/t;->c:La1/p;", "return-object p0", ":cond_b", "->get(")
    ordered(source("a1/p").split(".method public constructor <init>()V", 1)[1].split(".end method")[0],
            "const/16 v0, -0x3e7", *["iput v0, p0, La1/p;->"+x+":I" for x in "abcd"])
    for getter, field in (("d", "a"), ("a", "c"), ("c", "d")):
        ordered(method(source("a1/p"), getter), "La1/p;->"+field+":I", "return p0")
    ordered(source("j5/u"), "Temperature;->c()", "aget-object v9, v1, v5", "Enum;->name()", "La1/t;->q(", "Temperature;->m(La1/p;)",
            "Temperature;->q:", "Temperature;->k()I", "move-result v3",
            "{v1 .. v8}, Lj5/y;->l(IIIIIII)V")
    ordered(method(source(ENUM), "k"), "->raw:I", "return p0")
    ordered(method(source("j5/y"), "l"), "const p4, 0x8000", "const/16 v0, -0x378",
            "const/16 v1, -0x3e7", "if-eq p2, v1, :cond_1c", "if-eq p2, v0, :cond_1c",
            "goto :goto_1d", ":cond_1c", "move p2, p4", ":goto_1d", "move p3, p2",
            "{p0 .. p6}, Lcom/android/internal/app/IBatteryStats;->setTemperatureNCurrent(IIIIII)V")
    result = {}
    for tree in ("m14-tree", "m17-fixed"):
        base = root/tree/"vendor/etc/vintf"
        paths = [base/"manifest.xml", *sorted((base/"manifest").glob("*.xml"))]
        result[tree] = transport(p.read_bytes() for p in paths)
    return dict(battery_stats_skin_invalid={"-999": 32768, "-888": 32768}, skin_update=skin_consumer(source(ENUM)), vendor_instances=result, missing_sample_fields_abcd=-999,
                runtime_registration_verified=False, policy_interchangeable=False)
