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
