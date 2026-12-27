# Core input validation
Use Ubuntu x86_64 with Python 3.10+, e2fsprogs, erofs-utils, android-sdk-libsparse-utils and lz4. Run from the repository root. Put all firmware on private Linux storage. Check underlying host free space as WSL reports virtual capacity.

## Resumable Core analysis

These commands produce analysis trees and static reports only. Supply original archives, a separately established donor SHA-256, AOSP avbtool.py pinned in scripts/port9/avb_audit.py and fsck.erofs 1.7.1 with directory extraction. Run inside WSL in a private Linux directory outside the repository for outputs. Use the repository root for the commands. Prefer an unprivileged user. The shell refuses a legacy build by default.

```sh
set -eu
R="$HOME/recore9"
F_SHA=8ccf6b18d40c3c6b4b7e9745306858eca0978f9f8759a2abb889bb2e2942f707
bash build.sh --check-port9
bash build.sh --prepare-port9 target "$M14_ZIP" "$F_SHA" "$R/prepared-f"
bash build.sh --compare-core "$R/prepared-f" "$R/avbtool.py" "$R/erofs/bin/fsck.erofs" --stock-control
bash build.sh --prepare-port9 primary "$M17_ZIP" "$TRUSTED_SHA256" "$R/prepared-m17"
bash build.sh --compare-core "$R/prepared-f" "$R/avbtool.py" "$R/erofs/bin/fsck.erofs" --primary "$R/prepared-m17" --sha256 "$TRUSTED_SHA256"
```

The local F digest pins the inspected sample only. Its CSC AVB failures remain open. The preparation stage checks archive identity, unpacks containers and reconstructs logical images. Reuse the same arguments to resume. Each stage publishes a directory only after completing its output fingerprint. A modified checkpoint requires investigation and a fresh destination. Keep the workspace private. Fingerprints detect accidental changes and cannot authenticate a compromised cache. Do not move or edit checkpoint directories. Events are recorded in events.jsonl.

The comparison stage checks the logical partitions against embedded vbmeta_system, extracts EROFS, checks the two firmware identities, compares the target thermal baseline and looks for the level 7 framework matrix. The provider search combines the target hardware with the chosen framework. Read the generated summary.json, native.json and device.json together. The estimate substitutes source system and product sizes in the target layout. It excludes future patches, alignment and regeneration overhead. Missing platform packages or incompatible formats stop analysis. A passed comparison cannot authorise installation or substitute for checkvintf, kernel testing or physical acceptance. This branch pins catalogue metadata for intake. The [separate Core02 experiment](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/blob/7870af036adb78d9e0d01d4851fe7410caf88b3e/docs/DEVELOPMENT_CHECKPOINT.md#core02-private-assembly) used extracted DZK6 files. Its assembly tools are on `9.0-m17-ultra`.

## Stage verified Core migration inputs

The pinned M17 INS archive is listed at [SamFW](https://samfw.com/firmware/SM-M176B/INS/M176BXXS8DZK6) and [SamMobile](https://www.sammobile.com/samsung/galaxy-m17-5g/firmware/SM-M176B/INS/download/M176BXXS8DZK6/2245664/), both reporting MD5 `aaf89008b4b5db265b8489ae2250fb31`. SamMobile specifies 7,312,516,424 bytes. This is a catalogue cross-check, not an authenticated SHA-256. Obtain the archive from an authorised source and independently establish its SHA-256 before preparing it. Check the actual local input with:

```sh
python3 scripts/port9/intake.py verify-donor "$M17_ZIP"
```

An existing donor workspace from before catalogue validation must be prepared into a fresh directory if its inventory lacks the pinned catalogue check.

After both `--prepare-port9` commands, stage the first offline Core migration input set:

```sh
bash build.sh --stage-core "$R/prepared-f" "$R/prepared-m17" \
  "$TRUSTED_SHA256" "$R/avbtool.py" "$R/erofs/bin/fsck.erofs" "$R/core-inputs-001"
```

The command re-runs the donor comparison under both workspace locks and stops on native dependency, AVB source consistency, identity or capacity failures. It copies only unmodified verified M17 framework logical images and M14 hardware logical images into an atomic private output with per-image source roles, hashes and a conservative aligned capacity estimate. It does not accept source-only CI as comparison evidence. Allow extra storage equal to the total selected partition sizes. If a source layout introduces an unknown logical partition or separate system_ext layout change, stop for explicit review.

The resulting directory is **not a port ROM** and must not be flashed. Source partition signatures are not a valid mixed AVB chain. No super image, vbmeta, boot, modem, installer or recovery is produced. Actual framework adaptation, target thermal/charging policy integration, SELinux and VINTF verification, file metadata preservation, packaging and independent security/recovery gates remain the next stages. No optional AI patches are enabled.

## Individual diagnostic commands

```sh
bash build.sh --check-port9
mkdir -p ~/recore9
python3 scripts/port9/intake.py archive primary "$M17_ZIP" "$TRUSTED_SHA256" ~/recore9/m17
python3 scripts/port9/images.py ~/recore9/m17/AP-super.img.lz4 ~/recore9/super.raw "$SOURCE_LIMIT_BYTES"
python3 scripts/port9/intake.py properties "$SYSTEM_BUILD_PROP"
```

Use a separately trusted digest. ZIP CRC and local hashes alone cannot authenticate a source. Repeat archive intake with target and secondary roles in separate directories. Strict filename rules may require review for regional packages. The AP image example assumes that name exists in inventory.json. Set a positive expansion ceiling from verified layout evidence. Never infer M14 capacity from M17 geometry.

Before the property check, review LP metadata and unpack logical images using verified tools. Locate unmodified system properties. The DZK6 extraction reports SDK 37 and Samsung encoding 90000. Verify these on each input. Missing or partition-specific keys require manual reconciliation. Do not rewrite properties. The check alone cannot prove authenticity.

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

## Revamp patch compatibility triage

Run `bash build.sh --review-revamp --help` for the read-only USB, SSRM and blur checks. See the [integration review](docs/roadmap/REVAMP_8_5_INTEGRATION.md) for exact inputs, limitations and acceptance tests. These commands neither patch nor package firmware.
