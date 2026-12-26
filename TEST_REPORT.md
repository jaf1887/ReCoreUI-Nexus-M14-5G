# Development evidence
Ubuntu 22.04 WSL2, Python 3.10.6. Six unittest cases passed with bash build.sh --check-port9. Synthetic archive checks include digest mismatch, unsafe paths, absent containers, wrong model and repeat output. Property rejection and profile separation passed. Synthetic EROFS and EXT4 round trips through sparse and LZ4 passed with byte comparison. Unknown images and insufficient capacity rejected. bash -n build.sh passed. Default entry returned 2.

No physical testing. Pending first boot, setup, reboot cycles, display and touch, fingerprint, camera and recording, audio, calls, mobile data, Wi-Fi, Bluetooth, OTG, charging, sleep, thermal readings, SSRM, Samsung apps, AI and long-duration stability.

## Binary F intake
All ten host cases passed after adding metadata corruption, range, overlap, group overflow, extent reconstruction and Odin trailer tests. On the local M146BXXSFDZI1 ZIP, all five Odin trailers and ZIP CRCs passed. SHA-256 was computed locally and verified on a second read. No independent publisher digest was available. Neither physical boot nor AVB trust has been established.

## Extracted reference
All 13 cases passed after adding SIOP mapping, duplicate entry and missing charging component tests. The binary F reference passed the static thermal baseline comparison. The LP reader reconstructed six partition images. Ubuntu erofs-utils 1.7.1 fsck.erofs extracted all six as an unprivileged user. The device VINTF scan recorded 79 declarations including overrides. This is an inventory only. No framework matrix check was possible.

## Binary F boot chain

17 of 19 partition checks passed with the embedded AVB key. The two CSC failures are detailed in SECURITY.md. This reference is unsuitable for release sign-off. The v4 vendor_boot ramdisk table contains platform and DLKM fragments. The latter contains 296 kernel modules with matching stock vermagic and 296 load-list lines. This includes mali_kbase, exynos_thermal_v2, dwc3-exynos-usb and M14x FT8720 and NT36672C panel modules. Matching vermagic does not establish runtime ABI compatibility.

## Android 17 kernel baseline and repeated CSC failure

17 host cases passed. Additional cases cover boot config extraction and truncation, conditional rule selection, source pin rejection and separate data and tree corruption.

The [Android 17 r1 matrix build](https://android.googlesource.com/platform/hardware/interfaces/+/android-17.0.0_r1/compatibility_matrices/Android.bp) includes level 7 in SYSTEM_MATRIX_DEPS_A17 and uses kernel_config_t_5.15 for that level. The binary F boot image SHA-256 is c273ebc54038e9eb6cec23fd7d8c155dcd2579659fe6fa5ab5c5435a503ea865. Its embedded 5.15.197 configuration met the [Android 13 kernel requirements in Android 17 r1](https://android.googlesource.com/kernel/configs/+/refs/tags/android-17.0.0_r1/t/android-5.15/) with 267 base rules, 6 applicable groups, 19 conditional rules and no discrepancies. The branch minimum is 5.15.41. These are configuration checks only.

The existing M146BODMGDZK3 binary G CSC archive had SHA-256 d13b420810c790053c49c66a1e1c4efe8640932d83245768fb1cf20269c0aee3. Its embedded Odin MD5 passed. The binary F and G CSC diagnostics each returned exit code 1. In both releases, prism failed only at block 0 of 165266 and optics only at block 0 of 7539. Stored tree levels matched each signed root. Binary G is a comparison sample only.

## Stock native baseline

22 local host tests passed. In binary F the runtime, ART and VNDK 33 APEX payloads passed embedded key and tree checks. The ELF graph reached 463 unique files from 47 hardware services and four SSRM library roots. It recorded 4,107 dependency edges and 52,149 distinct strong imports summed across files. No missing candidates remained in this model. Of these imports, 36 matched unversioned global exports in direct providers lacking version definitions. See check_symbol_version in [Android 17 Bionic](https://android.googlesource.com/platform/bionic/+/android-17.0.0_r1/linker/linker_soinfo.cpp) and [Android 15 Bionic](https://android.googlesource.com/platform/bionic/+/android-15.0.0_r1/linker/linker_soinfo.cpp). The report lists those matches separately. Runtime linkage and M17 compatibility remain unverified.

## DZK6 donor comparison

27 host tests passed. Four APEX payloads passed embedded AVB checks. Adding the tethering provider resolved the static libandroid_net.so import AConnectivityNative_getNetworkBlockedReason@LIBCONNECTIVITY_NATIVE. Across 47 HAL executables and SSRM roots, 461 ELF files had zero missing dependencies or unresolved strong imports under the model. Runtime namespace visibility remains untested. Physical acceptance blocked.

## DZK6 metadata and policy checkpoint

41 WSL tests passed. All six DZK6 logical partition hash trees and signed descriptor comparisons passed with embedded keys. Both compressed validation images passed filesystem checks and matched 7,504 original entries. Before AVB, 1,927,282,688 aligned bytes remain with M14 hardware partitions. No flashable build exists. Strict combined SELinux compilation failed, as detailed in SECURITY.md. No physical tests ran.

## Expanded policy and power checks

49 WSL host tests passed. Added tests for self targets, type intersections, generated attribute differences, policy identifier pairs, graph traversal and literal extraction. The independent C writer enumeration matched SETools exactly on the original M14 ODM binary for sysfs_usb (10) and sysfs_ss_writable (244). The reconstructed policy counts differ from this precompiled binary. See SECURITY.md. Strict policy failures and physical acceptance remain open.

## Diagnostic client rebuild

55 WSL host tests passed. The system-only ModemLogging trial passed EROFS verification and all 7,096 expected entries matched. The output differs from the donor in exactly six paths confined to the app directory, including its link count. The 3,994,390,528-byte unsigned image and checksum remain in private WSL storage. No device operations or diagnostic logging were performed. Signature continuity alone does not guarantee package installation or runtime service access.

## Health service compatibility

60 host tests passed. The real health review returned 2 as expected. Binary F matched 22,836 DEX members against its own selected classpath and DZK6 matched 27,278. The cross-version check found 21 missing type or member references. The original DZK6 model and default thermal documents differ from M14. No device tests or thermal changes were performed.

### SSRM interface checkpoint
66 tests passed with bash build.sh --check-port9. Two --check-ssrm reports
matched byte for byte. --check-health returned 2 with both candidates blocked.
Windows and WSL adb get-state found no devices. Stock power probe failed
closed. Physical acceptance remains BLOCKED.

### Mercury calibration checkpoint
69 tests passed with bash build.sh --check-port9. The DZI1 thermal baseline
and --check-ssrm passed. --check-health returned 2. Removing only the new
sections reproduced both prior JSON reports structurally. No physical tests.

### LRP2 name routing
73 WSL host tests passed. Both pinned services and APKs matched the
reviewed eight keys. The --check-health result remained exit 2. Excluding
the new lrp2 report, the JSON matched health-expanded.json. Physical
sensor delivery remains unverified.

### DZI1 health caller analysis
76 host tests passed with bash build.sh --check-port9. The health review
returned 2. All 21 missing descriptors were mapped. Removing stock_callers
from the result reproduced the previous report structurally. No device test.

### INS thermal control comparison
83 WSL host tests passed with bash build.sh --check-port9. The expanded
health review returned 2. Removing component_review reproduced the prior
health-callers report structurally. No change was applied to a phone or image.

### Android CI VINTF and policy sources
90 host tests passed with bash build.sh --check-port9 and bash -n build.sh
passed. Two --check-health reports were byte-identical, both exit 2.
The three --check-vintf invocations of checkvintf each returned 65.
Stock M14, stock M17 and mixed Core respectively reported 7, 8 and 13
undeclared instances. No runtime tests were performed.

### Service dispatch and CSC parity
96 WSL tests passed with bash build.sh --check-port9. bash -n build.sh
passed. The dispatch check returned 2 on four differences across both
ABIs. Both CSC checks returned 1. All four comparisons found the exact
signed leaf through parity while retaining the raw verification failure.
No runtime or recovery acceptance was attempted.

### First-stage and recovery CSC mounts

99 WSL host tests passed with bash build.sh --check-port9.
python3 scripts/port9/csc_mounts.py "$HOME/recore9" returned 2.
The JSON chain entries reproduced avb-raw-parity.json with the expected
rollback locations. vendor_boot and recovery each passed the signed
hash check against pinned DZI1 vbmeta. No phone test or flash occurred.

### DZI1 module graph
105 WSL tests passed with bash build.sh --check-port9. Bash syntax passed.
Two --check-modules runs produced identical JSON and returned 2 for
six unresolved soft dependency names. All 585 hard provider edges had
matching versioned imports. No kernel code was loaded on host or device.

DZI1 board audit passed twice with byte-identical JSON. Bash syntax
passed and 110 host tests passed including five board parser tests.
Physical revision, charger binding and thermal behavior remain unverified.

Power supply comparison passed all five paired file hashes. Both
attribute parser tests passed within the 112-test WSL suite. String
presence cannot verify sysfs registration, access or actual readings.

113 WSL tests passed including wireless branch inversion and wrong-target
rejection. Two power_supply.py runs produced identical reports against
the original DZI1 and DZK6 files. No device or HAL calls were made.

115 WSL tests passed, including half-open try ranges and caller-level
handlers. The stock-image health audit returned 2 as expected. The
DZI1 control and DZK6 app each had zero missing descriptors on their
own frameworks. DZI1 on DZK6 had 21. Six startup paths were reviewed.

116 host tests passed. Two real --check-health runs returned 2 and
produced identical JSON. Donor selector positive controls passed for
all three documents. Zero parsed with the target selector. Both vendor
thermal manifests passed the HIDL inventory check. Runtime untested.

The DZK6 health audit returned 2 with both candidates blocked. DZI1
and DZK6 threshold arrays differed in five hot and five cold slots.
119 WSL tests passed including SIMD vector splitting, changed opcodes,
unknown service hashes and package-private method parsing.

122 WSL tests passed including early sentinel return, absent versus
empty tempType and value precedence. Two --check-health runs produced
identical reports, exit 2. Both health candidates remain blocked.

125 host tests passed. The DZI1 reader tests use simulated output for
cached entries, private names, invalid readings and the wrong device.
Both ADB hosts reported zero authorized devices. Physical testing remains
blocked. The DZK6 controller audit returned 2 with both candidates blocked.

128 WSL tests passed including strict resolution, SONAME mismatch and
dynamic lookup classification. Running `bash build.sh --check-dispatch
~/recore9` returned 2. Four same-name direct paths resolved statically,
two dynamic paths are unverified and six paths use different names.

130 WSL tests passed. Stock SELinux service lookup audit found 11 of
12 unconditional lookup combinations on each build. The missing pair
was sbauth with HIDL VaultKeeper on both. Physical operation unverified.

133 host tests passed with `bash build.sh --check-port9`. Two startup
reports compared byte-identically with cmp. The newc parser distinguishes
module contents from filenames and rejects truncated records. Duplicate
start declarations do not prove repeated execution. Hardware tests blocked.

134 host tests passed, including rejection of an empty modules.load. Two extended startup reports matched.

135 WSL tests passed. Two startup reports matched. Stock baksmali
rejected DEX 041. BatteryTrace validated the original container and
decoded both selectors without changing firmware. Trace hashes are
in BUILD_MANIFEST.json. Branch comparison was manual.

139 host tests passed. bash -n build.sh succeeded. Repeated counter
reports matched byte for byte, including the build.sh entry point.
Tests cover conflicting launch properties, prefix and API boundaries,
redirected paths, and stock sample scope. No USB device appeared in
WSL adb devices. Physical battery counter acceptance remains blocked.

141 host tests passed. The strict Core trial still reported neverallow
conflicts. Python SETools could not iterate extended permission type 3
in the in-memory trial. The libsepol 3.9 reader queried ordinary
unconditional grants and agreed with SETools on both pinned stock
binaries. The trial matched both. A negative control reported execute
missing on DZI1 app_efs_file. No SELinux policy or EFS data was changed.

143 host tests passed. The reduced declaration overlay produced the
same USB and battery counter probe reports. Strict compilation exited
1 with 211 assertions and the same 368 distinct diagnostic pairs.
Both heatmap probes repeated identically. DZK6 exited 0 and Core
trial exited 2. No runtime denial or physical charging test observed.

146 WSL tests passed. Two --check-heatmap reports matched and returned
2 on donor-only batt_heatmap and four EFS mode requests. The prior
service_startup report remained byte-identical after sharing the newc
iterator. Model branch cases include m14x and a17x. No hardware tests.

## DZI1 product and vendor with DZK6 system

The raw init probe failed at system_ext mapping 33.0.cil line 432.
The temporary framework overlay added two heatmap declarations and
removed the competing platform USB genfscon. The DZI1 vendor remained
unchanged. Both stock and trial ODM precompiled policy identifiers
differed for plat and system_ext. Both product identifiers were absent.

In-memory compilation produced policy version 30 with zero permissive
domains. Both probes labelled /bus/usb/devices sysfs_ss_writable.
Possible file writers increased from 252 to 253, with init_dev_config
and otapreopt_chroot added and one removed. Conditional branches count
as possibilities. Strict compilation exited 255 with 211 assertions and
368 distinct textual pairs, none new against trial-min-check.log.
Keep this overlay out of images pending review.

Rechecked both ARM ABIs using service_dispatch.dispatch. DZI1 uses HIDL
getService for all four Core-only diagnostics. DZK6 uses AIDL getService
for VaultKeeper V1 and Engmode V1, and checkService for ICCC V3 and UCM
V1. Changing XML alone cannot reconcile these client bindings.

152 WSL tests passed before adding the OTG tests and normalizing health
inventory paths. On Windows 153 of 154 passed after those changes.
test_filesystems could not start mkfs.erofs. The final WSL run passed all 154 tests,
including filesystem round trips. The pinned vendor_boot OTG check matched
the xHCI pattern. The reboot remains unverified.
No device tests or flashable build.

The libsepol 3.9 helper built with -Wall -Werror and reproduced the same
253 possible USB writers as the original binary. Its optional source
argument returned file write rules on sysfs_ss_writable for init_dev_config
and otapreopt_chroot. The removed writer was charonservice. Compiled rules
can reflect expanded attributes. Source attribution remains open.

## Core02 assembly

158 WSL tests passed. The private DZK6 system with DZI1 modem client and
target-trial framework policy passed fsck.erofs and matched 7,096 expected
entries. All 24 selected startup files were present. Both vendor ramdisk
fstab copies matched the installed vendor reference after whitespace and
comment normalization. The six EROFS mounts retain stock AVB selection.

The AVB test key verified the system footer and hashtree. lpmake logged a
sparse magic warning for each raw input and exited successfully. Readback
matched the DZI1 geometry and all six partition hashes. Independent Windows
SHA-256 values matched for all four outputs. No M14 or ADB interface was
detected. Physical boot, runtime encryption and hardware remain unverified.
