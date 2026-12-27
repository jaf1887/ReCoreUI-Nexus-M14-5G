# Private Core trial

Development only. Do not flash. The experiment uses the metadata-preserving DZK6 rebuild with the DZI1 ModemLogging HIDL client. Five other logical images including product remain stock DZI1. Earlier M17 product comparisons cannot establish compatibility for this mix.

## Reproduction

From the ROM checkout in Ubuntu, use the pinned inputs from the [build guide](../BUILD_GUIDE.md), AOSP avbtool, Android CI 17174557 fec and lpmake, fsck.erofs and a private disposable RSA4096 key. Set TRIAL and OUTPUT to distinct new paths with space for the signed image and raw super. Use the same key to reproduce the hashes.

```sh
base=/root/recore9
export PATH="$base/ota17174557/bin:$PATH"
python3 scripts/port9/avb_trial.py "$base" "$TRIAL" "$KEY"
python3 scripts/port9/super_trial.py "$base" "$TRIAL" "$OUTPUT"
python3 -m unittest discover -s scripts/port9
```

Two signing runs produced matching system and vbmeta hashes. The host verified the system footer and hashtree. The trial preserved non-system descriptors, including the original dtbo, prism and optics chains. The test key has no demonstrated bootloader trust. Samsung-specific trailing data is not reproduced. The CSC discrepancies still prevent rollback acceptance.

Physical acceptance is blocked. ADB found no device. Policy compatibility, VINTF, health services, SSRM, encryption and charging safety remain open. The trial excludes the neverallow removal experiment. No Galaxy AI features are enabled.

## Readback and remaining failures

The 8,287,944,704-byte super.raw matched DZI1 geometry and all six partition hashes on readback. Its SHA-256 is `542a77da6595c1cfbcaa8cba1b8ab0c306efdcb32a5e5f04bcdf499b765bd442`. This is a local development artifact.

`python3 -m unittest discover -s scripts/port9` passed 150 tests. Run `python3 scripts/port9/check_vintf.py /root/recore9 --target-product` for the extracted tree comparison. This checks donor system declarations with target product, vendor and ODM. It does not execute the rebuilt system. The checker returned 65 on both controls and Core, with 7, 8 and 13 undeclared instances respectively. Four appeared only on Core.

- `vendor.samsung.hardware.security.engmode@1.0::ISehEngmode/default`
- `vendor.samsung.hardware.security.vaultkeeper@2.0::ISehVaultKeeper/default`
- `vendor.samsung.hardware.tlc.iccc@1.0::ISehIccc/default`
- `vendor.samsung.hardware.tlc.ucm@2.0::ISehUcm/default`

## Core02 private assembly

Run the [Core data and packaging commands](../BUILD_GUIDE.md#m14-core-private-assembly).
The new system combines M176BXXS8DZK6 with the signed DZI1 dm0 client and
two framework policy inputs for init fallback. All five other logical
images are unchanged DZI1. The separate USB restriction and S23 FE features
are excluded. See [private_core02](../BUILD_MANIFEST.json) for size and hash
records and [assembly results](../TEST_REPORT.md#core02-assembly).

Keep this image offline. Test key trust, recovery, strict policy, security
HALs and thermal startup remain unresolved. No phone was flashed.

## Core02 boot metadata

Run `python3 -B scripts/port9/core_boot.py ~/recore9 work/core02` under WSL.
The same check runs before lpmake in new private Core builds. On Core02
both signed metadata files agreed with all six logical footers. Only the
system descriptor changed from DZI1. The candidate root metadata verified
the boot, init_boot, vendor_boot and recovery hashes over their declared
ranges. All 161 WSL tests passed.

For system, normal first stage selects vbmeta_system and stock recovery
selects vbmeta. Recovery also lists system_ext as logical. The actual
six-partition layout embeds it in system. The rebuilt inventory confirms
the /system_ext link to /system/system_ext and the SystemUI APK there.
Do not create an extra partition from that recovery entry. The stock and
test signer fingerprints differ. No physical acceptance, trusted test key
or recovery procedure has been demonstrated.

## Core02 startup graph

Run `python3 -B scripts/port9/core_init.py ~/recore9 work/core02`.
Keep the extracted m14-tree-apex-check and m17-fixed-apex-check directories
beside the corresponding firmware trees. New private builds check this
graph before signing. Existing Core02 was audited separately.

The SDK 37 tethering module selects netbpfload.35rc, overriding the
/system/bin/false placeholder. The adbd APEX also overrides its system
declaration. The 213 scanned scripts define 229 services after selection
and overrides. Eleven paths remain unresolved, all also present as
unresolved name/path pairs in one or both stock controls. Of 21 distinct
exec_start targets, only init_dev_config depends on an unresolved property
(ro.vendor.init_dev_config.path). Five imports remain outside the graph,
including dynamic hardware paths, prism and two RIL scripts. No service
was started. This check does not simulate trigger ordering, SELinux,
linker namespaces, APEX activation or runtime property expansion.
Core system script and executable hashes are compared to the readback
inventory. Other partitions and APEX files use the extracted controls.
167 WSL tests passed.

## Core02 Java startup providers

From WSL run
`TMPDIR="$PWD/work" python3 -B scripts/port9/core_classpath.py ~/recore9 work/core02`.
This requires debugfs, the previous factory APEX extraction and its
apex-info-list.xml. New Core builds run the audit before signing.
Core02 was checked separately without modifying the image.

54 protobuf fragments selected 56 boot, 17 dex2oat boot, 22 system server
and 11 standalone system server entries at SDK 37. These reference 89
distinct JARs. The checker compared the loose system files and APEX
containers to the rebuilt inventory and 123 extracted files to the 31
corresponding ext4 payloads. Ten selected startup definitions were present,
including SystemServer and PowerManagerService in different DEX 041
sections of services.jar. 171 Linux tests passed.

The declaration digest pins this donor scan. It does not establish the
runtime class loader order, compiled ART image compatibility, successful
service initialization or hardware boot.

## ART comparison

Ran python3 -B scripts/port9/core_classpath.py ~/recore9 work/core02 and
the Linux suite (175 passed). DZI1 and DZK6 ISA settings match. Verified
56 boot JARs, 62 DEX records per ABI, 78 arm and 394 arm64 ODEX contexts,
seven platform server preopts and DEX inputs for SystemUI, Settings,
Setup Wizard and Home. Runtime and physical boot remain untested.

## Core03 product experiment

DZI1 vendor enforces privileged permission rules. The DZK6 framework
declares 437 permissions with the privileged flag. Scanning direct
requests in all 15 top-level DZI1 product privileged APKs at SDK 37
found three gaps against product permission XML. The GMS keyguard
request starts at SDK 36. The Search requests have no max SDK limit.
The DZK6 product XML grants all three, but the target APK versions
differ. Signer verification for Velvet with the local Java verifier
was inconclusive. Core03 explicitly denies the following requests
pending runtime evidence and keeps every existing permission rule.

- Google Play services and Google Search request SUBSCRIBE_TO_KEYGUARD_LOCKED_STATE.
- Google Search also requests EXECUTE_APP_FUNCTIONS.

This can limit lock screen integrations and app actions. This static
comparison does not model effective role grants, known certificates,
implicit permissions or package updates. It establishes neither a
confirmed boot crash nor successful PackageManager startup. The nested
AndroidPlatformServices sidecar is outside the top-level APK count.
Core02 remains available as the unmodified product control.

Rebuild from WSL using a fresh D output and the original private key.

~~~sh
export TMPDIR="$PWD/work" PYTHONDONTWRITEBYTECODE=1
python3 -B -m unittest discover -s scripts/port9
bash build.sh --core03 ~/recore9 work/core02 work/NEW ~/recore9/build/avb_keys/test_key.pem
~~~
