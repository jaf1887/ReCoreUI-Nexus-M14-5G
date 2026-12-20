# Blur intensity slider, SystemUI side.
# Scales Samsung's panel / quick-panel / captured / controls blur by Settings.System "recore_blur_level"
# (0-100, default 100 = unchanged). Adds a tiny helper class com.recore.BlurLevel and points the blur-radius
# computations at it. Skips itself (no changes) if the expected code is not found in this firmware.
python3 - <<'PYEOF'
import glob, os, re, sys

def read(p):
    with open(p, encoding='utf-8') as f: return f.read()
def write(p, s):
    with open(p, 'w', encoding='utf-8', newline='\n') as f: f.write(s)

binder = glob.glob('smali*/com/android/systemui/blur/ui/viewbinder/SecPanelWindowBlurBinder.smali')
if not binder:
    print("   blur slider: SecPanelWindowBlurBinder not found, skipping SystemUI part"); sys.exit(0)

LEVEL_RE = re.compile(r'(const v\d+, )(0x[0-9a-f]+)(\n\s*)invoke-virtual \{([^}]*)\}, Landroid/content/res/Resources;->getInteger\(I\)I')
ids = {m.group(2) for m in LEVEL_RE.finditer(read(binder[0]))}
if len(ids) != 1:
    print("   blur slider: could not identify the blur-level resource id (%s), skipping" % sorted(ids)); sys.exit(0)
LEVEL_ID = ids.pop()

def sub_level(m):
    return m.group(1) + m.group(2) + m.group(3) + 'invoke-static {' + m.group(4) + '}, Lcom/recore/BlurLevel;->level(Landroid/content/res/Resources;I)I'

n_level = 0
for p in glob.glob('smali*/com/android/systemui/blur/**/*.smali', recursive=True):
    s = read(p)
    if LEVEL_ID not in s: continue
    cnt = [0]
    def repl(m):
        if m.group(2) != LEVEL_ID: return m.group(0)
        cnt[0] += 1
        return sub_level(m)
    s2 = LEVEL_RE.sub(repl, s)
    if cnt[0]:
        write(p, s2); n_level += cnt[0]

RAD_RE = re.compile(r'^([ \t]*)iget ([vp])(\d+), [vp]\d+, Lcom/android/systemui/blur/QSColorCurve;->radius:F\n', re.M)
def abs_reg(text, pos, kind, num):
    if kind == 'v': return num
    mstart = text.rfind('\n.method', 0, pos)
    m = re.search(r'\.locals (\d+)', text[mstart:pos])
    return (int(m.group(1)) + num) if m else 99

n_rad = 0
for pat in ('smali*/com/android/systemui/blur/domain/interactor/SecCapturedBlurInfoInteractor.smali',
            'smali*/com/android/systemui/blur/domain/interactor/SecCapturedBlurBitmapGenerator.smali',
            'smali*/com/android/systemui/controls/ui/util/BlurFacadeImpl.smali'):
    for p in glob.glob(pat):
        s = read(p); out = []; last = 0; cnt = 0
        for m in RAD_RE.finditer(s):
            if abs_reg(s, m.start(), m.group(2), int(m.group(3))) > 15:
                continue
            r = m.group(2) + m.group(3); ind = m.group(1)
            out.append(s[last:m.end()])
            out.append('%sinvoke-static {%s}, Lcom/recore/BlurLevel;->scale(F)F\n\n%smove-result %s\n' % (ind, r, ind, r))
            last = m.end(); cnt += 1
        if cnt:
            out.append(s[last:]); write(p, ''.join(out)); n_rad += cnt

if n_level + n_rad == 0:
    print("   blur slider: nothing to patch in this firmware, skipping"); sys.exit(0)

HELPER = r'''.class public final Lcom/recore/BlurLevel;
.super Ljava/lang/Object;

# Blur intensity (0-100, default 100) from Settings.System "recore_blur_level".
.method private static pct()I
    .locals 3

    const/16 v0, 0x64

    :try_start_0
    invoke-static {}, Landroid/app/ActivityThread;->currentApplication()Landroid/app/Application;

    move-result-object v1

    if-eqz v1, :cond_end

    invoke-virtual {v1}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v1

    const-string v2, "recore_blur_level"

    invoke-static {v1, v2, v0}, Landroid/provider/Settings$System;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I

    move-result v0
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    :cond_end
    if-gez v0, :cond_pos

    const/4 v0, 0x0

    :cond_pos
    const/16 v1, 0x64

    if-le v0, v1, :cond_ok

    move v0, v1

    :cond_ok
    return v0

    :catch_0
    const/16 v0, 0x64

    return v0
.end method

.method public static level(Landroid/content/res/Resources;I)I
    .locals 2

    invoke-virtual {p0, p1}, Landroid/content/res/Resources;->getInteger(I)I

    move-result v0

    invoke-static {}, Lcom/recore/BlurLevel;->pct()I

    move-result v1

    mul-int/2addr v0, v1

    div-int/lit8 v0, v0, 0x64

    return v0
.end method

.method public static scale(F)F
    .locals 2

    invoke-static {}, Lcom/recore/BlurLevel;->pct()I

    move-result v0

    int-to-float v0, v0

    const/high16 v1, 0x42c80000    # 100.0f

    div-float/2addr v0, v1

    mul-float/2addr p0, v0

    return p0
.end method
'''
dirs = sorted([d for d in glob.glob('smali_classes*') if os.path.isdir(d)], key=lambda d: int(d[len('smali_classes'):] or 0))
target = dirs[-1] if dirs else 'smali'
os.makedirs(os.path.join(target, 'com/recore'), exist_ok=True)
write(os.path.join(target, 'com/recore/BlurLevel.smali'), HELPER)
print("   blur slider (SystemUI): %d level sites, %d radius sites patched, helper in %s" % (n_level, n_rad, target))
PYEOF
true
