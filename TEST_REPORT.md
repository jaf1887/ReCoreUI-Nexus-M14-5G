# Development evidence

## Core02 progress · 27 December 2026

The following results come from the [port branch at 7870af0](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/blob/7870af036adb78d9e0d01d4851fe7410caf88b3e/docs/DEVELOPMENT_CHECKPOINT.md). Counts are successive suite totals.

| Check | Result | Limit |
| --- | --- | --- |
| [Assembly](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/blob/7870af036adb78d9e0d01d4851fe7410caf88b3e/TEST_REPORT.md#core02-assembly) | 158 tests passed. The system matched 7,096 entries and all six partition hashes matched on readback. | Private image only |
| [Boot metadata](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/blob/7870af036adb78d9e0d01d4851fe7410caf88b3e/docs/DEVELOPMENT_CHECKPOINT.md#core02-boot-metadata) | 161 tests passed. Both metadata files agreed with the logical footers. | Test signer trust and recovery unverified |
| [Init graph](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/blob/7870af036adb78d9e0d01d4851fe7410caf88b3e/docs/DEVELOPMENT_CHECKPOINT.md#core02-startup-graph) | 167 tests passed. The scan selected 229 services across 213 scripts. | Eleven unresolved paths, including a property dependency for `init_dev_config` |
| [Java startup](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/blob/7870af036adb78d9e0d01d4851fe7410caf88b3e/docs/DEVELOPMENT_CHECKPOINT.md#core02-java-startup-providers) | 171 tests passed. SDK 37 startup lists referenced 89 distinct JARs. | Runtime service initialisation untested |
| [Android Runtime](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/blob/7870af036adb78d9e0d01d4851fe7410caf88b3e/docs/DEVELOPMENT_CHECKPOINT.md#art-comparison) | 175 tests passed. Checks covered 56 boot JARs, 62 DEX records per ABI and startup apps on ARM and ARM64. | No physical boot evidence |

The default branch passed [source and fixture checks](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/actions/runs/50890247707) at `fc9db74`. The separate [26 December kernel comparison](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/actions/runs/51954446587) failed at the asset verification and comparison step. Neither workflow runs the private ROM on hardware.

## Earlier stock and fixture tests

Ubuntu 22.04 WSL2, Python 3.10.6. Six unittest cases passed with bash build.sh --check-port9. Synthetic archive checks include digest mismatch, unsafe paths, absent containers, wrong model and repeat output. Property rejection and profile separation passed. Synthetic EROFS and EXT4 round trips through sparse and LZ4 passed with byte comparison. Unknown images and insufficient capacity rejected. bash -n build.sh passed. Default entry returned 2.

No physical testing. Pending first boot, setup, reboot cycles, display and touch, fingerprint, camera and recording, audio, calls, mobile data, Wi-Fi, Bluetooth, OTG, charging, sleep, thermal readings, SSRM, Samsung apps and long-duration stability. Galaxy AI testing is deferred.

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

## End-to-end stock control

The local suite reached 28 passing synthetic cases with checkpoint recovery, group capacity and model validation included. A fresh run of `--prepare-port9 target` and `--compare-core --stock-control` reproduced the previous layout and six logical image hashes. The report lists 47 hardware services, 463 unique ELF files and no missing candidates or unresolved strong imports in the model. The only firmware input was M146BXXSFDZI1. The output is explicitly non-flashable. This run does not resolve the separate CSC integrity failures.
