# Core input validation
Use Ubuntu x86_64 with Python 3.10+, e2fsprogs, erofs-utils, android-sdk-libsparse-utils and lz4. Run from the repository root. Put all firmware on private Linux storage. Check underlying host free space as WSL reports virtual capacity.

```sh
bash build.sh --check-port9
mkdir -p ~/recore9
python3 scripts/port9/intake.py archive primary "$M17_ZIP" "$TRUSTED_SHA256" ~/recore9/m17
python3 scripts/port9/images.py ~/recore9/m17/AP-super.img.lz4 ~/recore9/super.raw "$SOURCE_LIMIT_BYTES"
python3 scripts/port9/intake.py properties "$SYSTEM_BUILD_PROP"
```

Use a separately trusted digest. ZIP CRC and local hashes alone cannot authenticate a source. Repeat archive intake with target and secondary roles in separate directories. Strict filename rules may require review for regional packages. The AP image example assumes that name exists in inventory.json. Set a positive expansion ceiling from verified layout evidence. Never infer M14 capacity from M17 geometry.

Before the property check, review LP metadata and unpack logical images using verified tools. Locate unmodified system properties. SDK 37 and Samsung encoding 90000 are expected values pending extraction. Missing or partition-specific keys require manual reconciliation. Do not rewrite properties. The check alone cannot prove authenticity.

The inherited 8.5 path is blocked. No packaging command is available. Preserve originals and resume in fresh output paths after failures.

## Dynamic partition inspection

After normalising a single-device raw super image, run the following in WSL with a fresh output directory.

```sh
python3 scripts/port9/logical.py ~/recore9/m14.raw --extract ~/recore9/m14-lp
```

The reader checks geometry, slot zero metadata and its backup, table hashes, extents, capacity and group usage. It requires 4096-byte logical blocks and one physical device. Other slots are unexamined. Review layout.json and validate each filesystem separately. Do not build to the donor layout.

Use erofs-utils 1.7.1 or a reviewed newer version supporting --extract=DIR. For each EROFS partition extract into a new private directory as an unprivileged user. These analysis trees do not preserve all labels or ownership for rebuilding.

```sh
for part in vendor odm vendor_dlkm system_dlkm system product; do
  fsck.erofs --extract="$TREE/$part" "$LP/$part.img" || exit 1
done
python3 scripts/port9/vintf.py "$TREE" > "$HOME/recore9/m14-vintf.json"
python3 scripts/port9/thermal.py "$TREE" --baseline scripts/port9/m14-f-thermal.json
```

The loop assumes the binary F layout only. Set TREE and LP to the new extraction directory and logical image directory before running. The inventory does not merge overrides, select SKU manifests or replace Android checkvintf.

## Stock kernel and CSC checks

Use a decompressed M14 F boot image. The first command fetches two pinned config files from the Android 17 r1 tag. Omit --fetch on later offline runs. The second command takes a directory containing raw prism.img and optics.img and the pinned AOSP tool from the AVB instructions.

```sh
python3 scripts/port9/kernel_check.py ~/recore9/boot-f/boot.img ~/recore9/kernel-refs --fetch
python3 scripts/port9/csc_check.py ~/recore9/avbtool.py ~/recore9/avb-raw
```

The kernel comparison applies only to the arm64 Android 13 5.15 kernel line and the two pinned requirement files. It does not evaluate Samsung-specific requirements. The CSC diagnostic expects one signed SHA-256 tree per raw partition, validates every tree level and reports 4096-byte data block indices. It exits nonzero on any mismatch. Never treat a matching embedded key as independent proof of provenance.

## Native dependency comparison

Use WSL on Linux storage with binutils, e2fsprogs, util-linux and the pinned AOSP avbtool.py. Use fresh output paths. Keep the two M14 arguments for the stock reference. For the donor comparison, replace only the framework tree and its APEX directory with their M17 equivalents.

```sh
R="$HOME/recore9"
python3 scripts/port9/apex_scan.py "$R/m14-tree" "$R/verified-apex-f" "$R/avbtool.py" &&
python3 scripts/port9/native.py "$R/m14-tree" "$R/m14-tree" "$R/verified-apex-f" > "$R/elf-f.json"
```

The APEX reader checks the embedded key and AVB payload before unprivileged debugfs extraction. It supports the observed Android runtime, ART and VNDK 33 packaging. It does not establish trust in the APK certificate or mount an APEX. A missing VNDK 33 package requires explicit compatibility review.

The ELF tool uses readelf without executing target binaries. It scans vendor/bin/hw ELF roots and both bitness variants of the two SSRM libraries. It checks candidate providers, ARM class and strong dynamic imports. Missing names or symbols return a nonzero status. It approximates library search paths, including vendor hw directories and shared LLNDK lists. It does not model every linker namespace, load order, runtime dlopen, Java binding, ABI layout or SELinux rule. Verify actual services on hardware.
# M17 split Odin input

Use fresh Linux output paths. Compare all five SHA-256 values with the local baseline in FIRMWARE_MANIFEST.json before extracting. The files in this set have already been inspected for plain relative member names. Do not use these commands on arbitrary archives. No publisher signature is inferred.

```bash
set -eo pipefail
R=~/recore9
P=$PWD/scripts/port9
cd "$R/firmware/m17"
python3 "$P/odin.py" *.tar.md5 | tee ../checked.txt
diff -w m17-sha256.txt ../checked.txt
mkdir "$R/m17-parts"
for f in *.tar.md5; do
 d="$R/m17-parts/${f%%_M176*}"
 mkdir "$d"
 tar -xf "$f" -C "$d" --no-same-owner --no-same-permissions
done
cd "$R/m17-parts/AP"
lz4 -dc super.img.lz4 > super.sparse
file super.sparse
simg2img super.sparse super.raw
python3 "$P/logical.py" super.raw --extract "$R/m17-lp" > "$R/m17-lp.json"
file "$R"/m17-lp/*.img
cd "$R"
test -f m17-lp/layout.json
python3 "$P/core_size.py" m14-lp/layout.json m17-lp/layout.json > core-size.json || test $? = 2
tail -6 core-size.json
# Start with a configured, compiled 1.7.1 source directory under $R.
cp -a erofs-utils-1.7.1 erofs-holes
patch -d erofs-holes -p1 < "$P/erofs-1.7.1-holes.patch"
make -C erofs-holes/fsck
mkdir m17-fixed
for name in system vendor product odm system_dlkm vendor_dlkm; do
 mkdir m17-fixed/$name
 chown nobody m17-fixed/$name
 setpriv --reuid=nobody --regid=nogroup --clear-groups ./erofs-holes/fsck/fsck.erofs --extract=m17-fixed/$name m17-lp/$name.img
done
python3 "$P/intake.py" properties m17-fixed/system/system/build.prop
python3 "$P/vintf.py" m17-fixed > m17-fixed-vintf.json
python3 "$P/apex_scan.py" "$R/m17-fixed" "$R/verified-core" "$R/avbtool.py" --tethering
python3 "$P/native.py" "$R/m14-tree" "$R/m17-fixed" "$R/verified-core" > elf-core-v2.json
```

The 1.7.1 patch preserves holes in chunked EROFS files. Without it the health APK lost 20,480 bytes. Use fresh extraction directories. The setpriv commands assume WSL root with relative paths accessible to nobody. Core sizing returns 2 for negative aligned headroom. Successful sizing alone cannot establish AVB, layout or runtime compatibility.

## Size experiment only

From ~/recore9 in WSL, use fresh output paths. Both images passed decompression checks and leave 2,025,848,832 bytes after partition alignment before AVB. The binary F kernel has CONFIG_EROFS_FS_ZIP=y. Ownership, labels, capabilities and verified boot metadata are incomplete. Never flash these images. Hashes identify this run only.

```sh
./erofs/bin/mkfs.erofs -zlz4 -T 1640995200 --quiet system-estimate.img m17-fixed/system
./erofs/bin/mkfs.erofs -zlz4hc,9 -T 1640995200 --quiet product-estimate.img m17-fixed/product
for image in system-estimate.img product-estimate.img; do
  ./erofs/bin/fsck.erofs --extract "$image" || exit 1
done
sha256sum system-estimate.img product-estimate.img
```

## M17 original partition verification

Use the pinned avbtool.py recorded in scripts/port9/avb_audit.py. From the repository root in WSL run

```bash
set -eo pipefail
P=$PWD/scripts/port9
cd ~/recore9
mkdir m17-avb
for n in vbmeta vbmeta_system; do
  lz4 -dc m17-parts/AP/$n.img.lz4 > m17-avb/$n.img
done
for f in m17-lp/*.img; do ln -s "../$f" m17-avb/; done
python3 "$P/logical_avb.py" avbtool.py m17-avb > m17-descriptors.json
python3 avbtool.py verify_image --image m17-avb/vbmeta_system.img | tee m17-logical-verify.log
```

The first check compares signatures, keys and logical descriptors. The second reads the six data trees. Neither verifies a publisher trust anchor or authorizes a donor boot image.

## Metadata-preserving donor rebuild

Use the configured erofs-holes source from the extraction step, GCC, make, libssl-dev, uuid-dev, liblz4-dev and zlib1g-dev. Run in WSL from the repo root. Use fresh paths and Linux storage. The EROFS tar writer temporarily uses a sparse scratch range up to 2 TiB. Never copy an in-progress output.

```bash
set -eo pipefail
P=$PWD/scripts/port9
R=~/recore9
cp -a "$R/erofs-holes" "$R/erofs-wide"
patch -d "$R/erofs-wide" -p1 < "$P/erofs-1.7.1-offset.patch"
make -C "$R/erofs-wide" -j4
bash "$P/roundtrip.sh" "$R" "$R/roundtrip-new"
python3 "$P/matrix_kernel.py" "$R/boot-f/boot.img" "$R/m17-fixed/system/system/etc/vintf/compatibility_matrix.7.xml"
python3 "$P/hal_delta.py" "$R/m14-tree" "$R/m17-fixed"
```

The offset patch checks the full lseek return value when compression falls back to uncompressed storage. Truncating it to int broke libincident.so beyond 2 GiB with both index formats. The roundtrip checks source partition hashes and compares file or symlink hashes, paths, modes, owners, timestamps, link counts and extended attributes after rebuilding. It rejects unsupported hard links, special files and unexpected attributes. SHA256SUMS appears only after both filesystems pass. Images are unsigned donor validation outputs. Do not flash.

## Strict SELinux diagnostics

Ubuntu Jammy secilc 3.3 cannot parse the M17 nlmsg permissions. Use the signed Ubuntu Resolute source indexes for libsepol 3.9-2 and secilc 3.9-1. Build locally without installing system libraries. The source build needs GCC, make, flex and bison. From the repository root in WSL run

```bash
set -eo pipefail
P=$PWD/scripts/port9
R=~/recore9
mkdir -p "$R/policy-tools"
cd "$R/policy-tools"
echo 'deb-src http://archive.ubuntu.com/ubuntu resolute main universe' > resolute.list
opts=(-o Dir::Etc::sourcelist="$PWD/resolute.list" -o Dir::Etc::sourceparts=- -o APT::Get::List-Cleanup=0)
apt-get "${opts[@]}" update
apt-get "${opts[@]}" source libsepol=3.9-2 secilc=3.9-1
make -C libsepol-3.9/src -j4 libsepol.a
gcc -O2 -D_GNU_SOURCE -D_FILE_OFFSET_BITS=64 -Ilibsepol-3.9/include secilc-3.9/secilc.c libsepol-3.9/src/libsepol.a -o secilc39
cd "$R"
for n in stock14 stock17 mixed trial; do
  if ! bash "$P/policy_check.sh" "$R" "$n" > "$n-check.log" 2>&1; then
    echo "Policy check failed for $n" >&2
  fi
done
python3 "$P/policy_delta.py" stock14-check.log stock17-check.log trial-check.log > policy-delta.json
```

This is a diagnostic comparison with policy version 30 and neverallow checks enabled. A successful report means the logs could be compared. It cannot certify a policy, establish runtime enforcement or replace the device-specific Android policy build. The trial uses a temporary copy only. It adds two missing heatmap attribute declarations and selects the platform USB label for analysis. No compiled policy is saved.

## Expanded policy and power checks

Use the libsepol 3.9 source tree from the strict checks and Ubuntu python3-setools. Run the strict checks first to create the three complete logs. Use WSL from the repository root.

```bash
set -eo pipefail
P=$PWD/scripts/port9
R=~/recore9
cd "$R/policy-tools/libsepol-3.9"
gcc -Wall -O2 -Iinclude -Icil/include -Icil/src "$P/cil_members.c" src/libsepol.a -o ../cil_members
gcc -Wall -O2 -Iinclude "$P/policy_writers.c" src/libsepol.a -o ../policy_writers
cd "$R"
python3 "$P/policy_members.py" "$R" stock14-check.log stock17-check.log trial-check.log > policy-members.json
for n in stock14 stock17 trial; do
  bash "$P/policy_check.sh" "$R" "$n" init-probe > "$n-init.json"
done
python3 "$P/power_paths.py" "$R" > power-paths.json
```

The probe uses Linux memfd to discard the analysis policy after inspection. The unmodified mixed mode fails to resolve the heatmap attribute. Use the default strict check separately. Never substitute the probe for a release gate. The power comparison requires the stock elf-f.json, Core elf-core-v2.json and corresponding extracted APEX directories.

## M14 diagnostic client trial

Use the patched EROFS tools above, JDK 17, Ubuntu libsmali-java 2.4.0, libguava-java, and the apksigner and libapksig-java packages extracted with dpkg-deb into ~/apkcheck. The local apksigner is 31.0.2-1. Keep the verified M17 ART APEX available. Use fresh Linux output paths with room for both temporary data and the final image.

```bash
set -eo pipefail
R=~/recore9
python3 scripts/port9/client_contract.py "$R" > "$R/client-contract.json"
bash scripts/port9/oem_trial.sh "$R" "$R/oem-trial-new"
```

The build checks both signed APKs, framework certificates, dm0 declarations, vendor app domain, source system digest and selected DEX references. It uses the stock M14 diagnostic APK at the same M17 path. The only other changes are the removal of the app-specific oat subtree and its parent link count adjustment. The APK still contains classes.dex. ART regeneration has not been tested. To revert, select the unmodified roundtrip output. Neither image is for installation.

The separate client_contract analysis reads imports and exports without executing ARM code. It models four M14 security clients plus their generated bindings with the M17 runtime. The list of consumer binaries is limited. Symbol overlap cannot establish interface semantics or security service compatibility.

## Offline health compatibility check

Use the existing APEX tools, Ubuntu python3-cryptography, JDK 17, dexlib2 and Guava. Use fresh output directories for extraction. The SDK scan selects system framework JARs from bootclasspath.pb and specific verified ART, permission, Wi-Fi, Bluetooth, connectivity and stats JARs. This is a descriptor comparison with parent-first lookup. It cannot verify runtime class loaders or Binder semantics.

```bash
set -eo pipefail
R=~/recore9
for pair in m14-tree:verified-health-f m17-fixed:verified-health; do
  python3 scripts/port9/apex_scan.py "$R/${pair%:*}" "$R/${pair#*:}" "$R/avbtool.py" --tethering --health
done
bash build.sh --check-health "$R" > "$R/health-contract.json"
```

Exit 2 with a complete JSON report means compatibility review failed. Missing inputs and analysis errors are separate failures. Keep this report private. No policy files or firmware are emitted. This diagnostic is independent of the isolated modem client experiment.

### SSRM static comparison

After health analysis dependencies are installed, run
`bash build.sh --check-ssrm "$HOME/recore9" > "$HOME/recore9/ssrm-contract.json"`
in WSL with JDK 17, dexlib2, Guava, baksmali and GNU readelf.
Exit zero confirms the checked static contracts only. Keep the separate
health review mandatory.

Optional stock baseline with one authorised USB phone and adb on PATH
uses `python3 scripts/port9/stock_power.py`. Restricted to enforcing
M146BXXSFDZI1 with matching bootloader. Compare unplugged and normal
charging samples locally. A failed read can indicate shell access limits.

Check the original M14 calibration in WSL with
`python3 scripts/port9/thermal.py "$HOME/recore9/m14-tree" --baseline scripts/port9/m14-f-thermal.json`.
The baseline includes the vendor Mercury inventory and hash. Do not
regenerate it from a mixed tree. The health audit reports both donor maps.

The health review also requires baksmali with --classes support and its
Java dependencies in ~/recore9/dex-tools/usr/share/java or /usr/share/java.
It disassembles only the two relevant classes per pinned APK in temporary
storage. Inspect lrp2 in the JSON even when the review returns 2.

The --check-health review uses aapt dump xmltree and a temporary full
baksmali disassembly of the pinned DZI1 APK on case-sensitive Linux storage.
Inspect stock_callers.sites for possible Android application startup paths
and callback_dispatch_candidate for the separately reviewed virtual edge.

For the INS declaration comparison run
`bash build.sh --check-health "$HOME/recore9" > "$HOME/recore9/health-controls.json"`.
Inspect component_review. The ordinary and scenarios tables resolve the
model skin alias. Overheat compares literal formulas. The fallback is a
separate input. Exit 2 requires review and prevents health acceptance.

### Android CI VINTF comparison

Place [otatools.zip from Android CI 17174557](https://ci.android.com/builds/submitted/17174557/aosp_cf_x86_64_only_phone-userdebug/latest/view/otatools.zip)
under ~/recore9/ota17174557. The script requires SHA-256
94a1d7e36851598f730ddba6521d1631928ba3190fa1a089336113ddfbb82ecd.
Use WSL Linux storage with lz4, Python 3.10+, boot-f/boot.img,
m17-parts/AP/boot.img.lz4 and both corrected trees. Run from the repo.

```bash
R=$HOME/recore9
bash build.sh --check-vintf "$R" > "$R/vintf-comparison.json"
```

The check extracts pinned tools and stages factory APEXes in temporary
directories. It checks all three configurations using their vendor launch
API and matching boot kernel config. Default hardware and vendor SKU
properties are assumed. Logs remain under ~/recore9/checkvintf-*.log.
An incompatible result returns 2. Unexpected errors stop the comparison.
Stock findings remain failures. The core_only list helps isolate differences.

### Security client and CSC evidence

Use GNU readelf and c++filt on the WSL host. The first check returns 2
on transport differences. The other two return 1 for the stock block-zero
mismatches. These are separate diagnostic commands.

```bash
R=$HOME/recore9
bash build.sh --check-dispatch "$R" > "$R/security-dispatch.json"
python3 scripts/port9/csc_check.py "$R/avbtool.py" "$R/avb-raw" > "$R/avb-raw-parity.json"
python3 scripts/port9/csc_check.py "$R/avbtool.py" "$R/csc-g" > "$R/csc-g-parity.json"
```

Use GNU cpio and lz4 for the DZI1 ramdisk review. Run
`python3 scripts/port9/csc_mounts.py "$HOME/recore9" > "$HOME/recore9/csc-mounts.json"`
with the stock avb-raw directory, pinned avbtool.py and both extracted
trees. The checker reads vendor_boot v4 and recovery v2 with separate
header layouts. A CSC mismatch returns 2. Keep the original images.

### DZI1 module compatibility

Use a WSL Linux temporary directory, Python 3.10+, GNU nm, kmod, cpio
and lz4. From the development branch with boot-f and m14-tree populated,
run `bash build.sh --check-modules "$HOME/recore9" > "$HOME/recore9/modules-f-1.json"`.
The command verifies pinned boot and vendor_boot inputs and reads the
DLKM fragment in temporary storage. It never inserts modules. The kernel
export offsets apply only to the SHA-256 pinned DZI1 arm64 image.
Exit 2 indicates outstanding dependency review. Invalid geometry, missing
hard providers or CRC mismatches abort before a report is accepted.

Run `bash build.sh --check-board ~/recore9` in WSL with the module
checker dependencies and device-tree-compiler (tested with 1.6.1).
Use original DZI1 boot-f/{vendor_boot,dtbo}.img. Temporary overlay
merges are discarded. The JSON describes static evidence only.

On an authorized USB-connected SM-M146B running stock M146BXXSFDZI1,
run `python3 scripts/port9/stock_thermal.py` from the host with ADB.
It checks model, device, PDA, bootloader and enforcing status before
reading thermalservice. It prints type 3 values and a literal SKIN name
match flag only. Keep the live sample outside Git. A missing live section
or invalid value prevents a result. This does not validate throttling.

Run `/usr/bin/python3 scripts/port9/service_policy.py ~/recore9`
with Ubuntu python3-setools. The read-only checker uses the DZI1 and
DZK6 ODM precompiled policies and vendor service contexts. Exit 2
means an unconditional lookup rule was absent. Review the affected
domain before considering any provider change.

Run `python3 -B scripts/port9/service_startup.py ~/recore9` with lz4
and both stock image sets. Compare selected init declarations, pinned
daemon strings and module contents offline. No services are executed.

Trace the stock battery selector with the existing dexlib2 installation.
Run from the repository root in WSL.

```bash
R=~/recore9
javac -cp '/usr/share/java/*' -d "$R/dex-tools" scripts/port9/BatteryTrace.java
for t in m14-tree m17-fixed; do
  java -DbatterySelector=true -cp "$R/dex-tools:/usr/share/java/*" BatteryTrace \
    "$R/$t/system/system/framework/services.jar" > "$R/$t-selector.txt"
  test -s "$R/$t-selector.txt" || exit 1
done
sha256sum "$R"/*-selector.txt
```

Run `bash build.sh --check-battery-counters ~/recore9` with the same
JDK and dexlib2 as BatteryTrace. This compiles into temporary storage,
checks both services archives and DZK6 framework.jar, then inspects
build.prop files across Core system, product, vendor and ODM.
Changed traces require review. On an authorized stock DZI1 USB phone,
`python3 -B scripts/port9/stock_counters.py` checks the support_functions
response for BFSU. It reads no QR codes, EFS files or device identifiers.
A failed read leaves support unknown.

### Offline battery policy comparison

Use the existing libsepol 3.9 build, matchpathcon from policycoreutils
and python3-setools. From the repository root run

```bash
set -eo pipefail
R=~/recore9
P=$PWD/scripts/port9
L=$R/policy-tools/libsepol-3.9
gcc -Wall -Wextra -Werror -O2 -I"$L/include" "$P/counter_access.c" "$L/src/libsepol.a" -o "$R/policy-tools/counter_access"
RECORE_COUNTER_PROBE=1 bash "$P/policy_check.sh" "$R" trial init-probe > "$R/core-counter-policy.json"
/usr/bin/python3 -B "$P/counter_policy.py" "$R" "$R/core-counter-policy.json" > "$R/stock-counter-policy.json"
```

The temporary init probe tests access in memory. Strict compilation
remains a separate mandatory gate. No device filesystem is read.

### Core mapping and battery heatmap

The trial now stages two source files into a fresh directory using
`python3 scripts/port9/core_policy.py ~/recore9 NEW_DIRECTORY`.
The wrapper manages this directory automatically. The output is
diagnostic only. Rebuild counter_access as above before running

```bash
RECORE_HEATMAP_PROBE=1 bash scripts/port9/policy_check.sh ~/recore9 stock17 init-probe
RECORE_HEATMAP_PROBE=1 bash scripts/port9/policy_check.sh ~/recore9 trial init-probe
```

Exit 2 indicates missing unconditional permissions. Keep the strict
compiler gate independent. Discard the overlay to revert the source trial.

Run `bash build.sh --check-heatmap ~/recore9` with llvm-objdump-23,
lz4 and the pinned stock trees. Exit 2 flags a donor-only module name
or an EFS mode request granting write to others. This is a standalone
diagnostic. It does not start the service, load modules or access EFS.

## Offline DZI1 product comparison

From WSL at the repository root use a verified D-drive work directory.
The analysis root must contain the pinned extractions and policy-tools.

```bash
export TMPDIR="$PWD/work" PYTHONDONTWRITEBYTECODE=1
mkdir -p "$TMPDIR"
python3 -B scripts/port9/otg_check.py ~/recore9
bash scripts/port9/policy_check.sh ~/recore9 target-raw init-probe
bash scripts/port9/policy_check.sh ~/recore9 target-trial init-probe
bash scripts/port9/policy_check.sh ~/recore9 target-trial strict
```

Run the probes separately. Raw and strict currently fail. The trial
changes only temporary framework inputs. See [results](TEST_REPORT.md).

For a compiled policy accessible to the host, the optional third argument
to policy_writers filters rules by concrete source. For example, run
`policy_writers "$policy" sysfs_ss_writable init_dev_config`. Without the
source argument it lists all possible writers. Both conditional branches
are included. An allow rule alone does not demonstrate a device write.

## M14 Core private assembly

Use the pinned DZI1 and DZK6 trees, layout, source inventory and compiled
inventory reader from the earlier OEM trial. Run from the repository in
WSL with a new D-drive output path and at least 24 GiB free. Keep the test
key private. No installation scripts or device operations are involved.

```bash
base=$HOME/recore9
out=$PWD/work/core02
mkdir -p "$PWD/work"
export TMPDIR="$PWD/work" PYTHONDONTWRITEBYTECODE=1
bash build.sh --core-data "$base" "$out" &&
    bash build.sh --core-pack "$base" "$out" "$base/build/avb_keys/test_key.pem"
```

The first step checks the actual version properties, signed modem client,
metadata and content hashes. It uses target-trial for the two framework CIL
files. The separate target-usb experiment is excluded. The second step
checks startup files, AVB, FEC, partition layout and readback. Only a
completed core.json records assembly success. Keep partial output separate
and use a new path for a clean rebuild. The test key has no demonstrated
bootloader trust. Never flash these development images.
