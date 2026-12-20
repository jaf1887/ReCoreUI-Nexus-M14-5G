# Blur intensity slider, Settings side: adds a 0-100 slider ("Blur intensity") to Settings > Display that writes
# Settings.System "recore_blur_level" (read by the SystemUI patch). The controller is cloned at build time from
# Samsung's own Daltonizer-saturation slider controller so it matches this firmware's base classes exactly.
# Needs the SecSettings resources decoded (see the .needs_res marker next to this script).
python3 - <<'PYEOF'
import glob, os, re, sys

def read(p):
    with open(p, encoding='utf-8') as f: return f.read()
def write(p, s):
    with open(p, 'w', encoding='utf-8', newline='\n') as f: f.write(s)

OLD = 'Lcom/android/settings/accessibility/DaltonizerSaturationSeekbarPreferenceController'
NEW = 'Lcom/recore/settings/BlurLevelPreferenceController'
tmpl = glob.glob('smali*/com/android/settings/accessibility/DaltonizerSaturationSeekbarPreferenceController.smali')
inner = glob.glob('smali*/com/android/settings/accessibility/DaltonizerSaturationSeekbarPreferenceController$1.smali')
xml = 'res/xml/sec_display_settings.xml'
if not tmpl or not inner:
    print("   blur slider: template slider controller not found, skipping Settings part"); sys.exit(0)
if not os.path.isfile(xml):
    print("   blur slider: res/xml/sec_display_settings.xml missing (resources not decoded?), skipping Settings part"); sys.exit(0)
xs = read(xml)
if 'recore_blur_level' in xs:
    print("   blur slider: already present, nothing to do"); sys.exit(0)
anchor = re.search(r'^[ \t]*<[^\n]*android:key="screen_mode"[^\n]*\n', xs, re.M)
if not anchor:
    print("   blur slider: anchor preference screen_mode not found in sec_display_settings.xml, skipping"); sys.exit(0)

def replace_method(t, sig, body):
    pat = re.compile(r'\.method [^\n]*?' + re.escape(sig) + r'\n.*?\.end method\n', re.S)
    if not pat.search(t): raise ValueError('method not found: ' + sig)
    return pat.sub(lambda m: body, t, count=1)

def drop_method(t, sig):
    pat = re.compile(r'\.method [^\n]*?' + re.escape(sig) + r'\n.*?\.end method\n', re.S)
    return pat.sub('', t, count=1)

try:
    t = read(tmpl[0])
    t = t.replace(OLD, NEW)
    t = t.replace('Landroid/provider/Settings$Secure;->', 'Landroid/provider/Settings$System;->')
    t = t.replace('accessibility_display_daltonizer_saturation_level', 'recore_blur_level')
    t, n = re.subn(r'(const-string [vp]\d+, "recore_blur_level"\s+)const/4 (v\d+), 0x7\b', r'\1const/16 \2, 0x64', t)
    if n != 2: raise ValueError('default-value sites: expected 2, found %d' % n)
    t = replace_method(t, 'getMax()I', '.method public getMax()I\n    .locals 0\n\n    const/16 p0, 0x64\n\n    return p0\n.end method\n')
    t = replace_method(t, 'getMin()I', '.method public getMin()I\n    .locals 0\n\n    const/4 p0, 0x0\n\n    return p0\n.end method\n')
    t = replace_method(t, 'getAvailabilityStatus()I', '.method public getAvailabilityStatus()I\n    .locals 0\n\n    const/4 p0, 0x0\n\n    return p0\n.end method\n')
    t = replace_method(t, 'updateState(Landroidx/preference/Preference;)V',
        '.method public updateState(Landroidx/preference/Preference;)V\n    .locals 0\n\n    if-nez p1, :cond_0\n\n    return-void\n\n    :cond_0\n    const/4 p0, 0x1\n\n    invoke-virtual {p1, p0}, Landroidx/preference/Preference;->setEnabled(Z)V\n\n    return-void\n.end method\n')
    t = replace_method(t, 'onStart(Landroidx/lifecycle/LifecycleOwner;)V',
        '.method public onStart(Landroidx/lifecycle/LifecycleOwner;)V\n    .locals 3\n\n'
        '    iget-object p1, p0, ' + NEW + ';->mContentResolver:Landroid/content/ContentResolver;\n\n'
        '    const-string v0, "recore_blur_level"\n\n'
        '    invoke-static {v0}, Landroid/provider/Settings$System;->getUriFor(Ljava/lang/String;)Landroid/net/Uri;\n\n    move-result-object v0\n\n'
        '    const/4 v1, 0x0\n\n'
        '    iget-object p0, p0, ' + NEW + ';->mContentObserver:Landroid/database/ContentObserver;\n\n'
        '    invoke-virtual {p1, v0, v1, p0}, Landroid/content/ContentResolver;->registerContentObserver(Landroid/net/Uri;ZLandroid/database/ContentObserver;)V\n\n    return-void\n.end method\n')
    t = replace_method(t, 'onStop(Landroidx/lifecycle/LifecycleOwner;)V',
        '.method public onStop(Landroidx/lifecycle/LifecycleOwner;)V\n    .locals 0\n\n'
        '    iget-object p1, p0, ' + NEW + ';->mContentResolver:Landroid/content/ContentResolver;\n\n'
        '    iget-object p0, p0, ' + NEW + ';->mContentObserver:Landroid/database/ContentObserver;\n\n'
        '    invoke-virtual {p1, p0}, Landroid/content/ContentResolver;->unregisterContentObserver(Landroid/database/ContentObserver;)V\n\n    return-void\n.end method\n')
    t = replace_method(t, 'getLevelStateDescription(I)Ljava/lang/CharSequence;',
        '.method private getLevelStateDescription(I)Ljava/lang/CharSequence;\n    .locals 2\n\n'
        '    new-instance v0, Ljava/lang/StringBuilder;\n\n    invoke-direct {v0}, Ljava/lang/StringBuilder;-><init>()V\n\n'
        '    invoke-virtual {v0, p1}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;\n\n'
        '    const-string v1, "%"\n\n    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;\n\n'
        '    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;\n\n    move-result-object v0\n\n    return-object v0\n.end method\n')
    t = drop_method(t, 'shouldSeekBarEnabled()Z')
    for bad in ('shouldSeekBarEnabled', 'DaltonizerPreferenceUtil', 'Settings$Secure', 'daltonizer'):
        if bad in t: raise ValueError('leftover reference: ' + bad)
    u = read(inner[0])
    u = u.replace(OLD, NEW)
    u = u.replace('Landroid/provider/Settings$Secure;->', 'Landroid/provider/Settings$System;->')
    u = u.replace('accessibility_display_daltonizer_saturation_level', 'recore_blur_level')
    for bad in ('Settings$Secure', 'daltonizer'):
        if bad in u: raise ValueError('leftover reference in observer: ' + bad)
except ValueError as e:
    print("   blur slider: template does not match this firmware (%s), skipping Settings part" % e); sys.exit(0)

dirs = sorted([d for d in glob.glob('smali_classes*') if os.path.isdir(d)], key=lambda d: int(d[len('smali_classes'):] or 0))
target = dirs[-1] if dirs else 'smali'
pkg = os.path.join(target, 'com/recore/settings'); os.makedirs(pkg, exist_ok=True)
write(os.path.join(pkg, 'BlurLevelPreferenceController.smali'), t)
write(os.path.join(pkg, 'BlurLevelPreferenceController$1.smali'), u)

row = ('    <com.samsung.android.settings.accessibility.base.widget.A11ySeekBarPreference android:persistent="false" '
       'android:layout="@layout/preference_accessibility_seek_bar_layout" android:title="Blur intensity" '
       'android:key="recore_blur_level" settings:controller="com.recore.settings.BlurLevelPreferenceController" />\n')
write(xml, xs[:anchor.end()] + row + xs[anchor.end():])
print("   blur slider (Settings): slider added to Display settings, controller in %s" % pkg)
PYEOF
true
