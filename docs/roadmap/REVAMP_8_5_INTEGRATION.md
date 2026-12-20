# Revamp 8.5 integration review

**20 December 2026 · Android 17 Nexus Core remains in development.** These are source changes and candidate investigations, not a new flashable ROM. Upstream [8.5 snapshot](https://github.com/Abhinav-Sharmaaaa/ReCoreUI-Revamp/commit/222079cd19ef9878b4bb1dc030852c5fc9c62069); original MIT attribution is preserved. The last reviewed upstream [M14-labelled CI run](https://github.com/Abhinav-Sharmaaaa/ReCoreUI-Revamp/actions/runs/49290562040) completed on 14 December, but is not physical M14 test evidence.

| Candidate | Nexus state | Acceptance before activation |
| --- | --- | --- |
| USB OTG host-mode panic workaround | Identical upstream script already present in disabled 8.5 path ([ae61271](https://github.com/Abhinav-Sharmaaaa/ReCoreUI-Revamp/commit/ae61271a3dc770de5719c7f1d1481622e9dd9a69)). Read-only instruction triage added. | Reproduce stock/Core fault on exact target kernel and module; review source-level null handling, ABI, signatures, AVB and module packaging. Verify USB host peripherals, role switching, charge, reconnect and reboot. A matching instruction pattern is not sufficient. |
| SSRM ProcessRestrictionManager exception | Existing 8.5 reference suppresses a stack trace; not a root-cause fix. Earlier broken patch removed upstream ([ea50353](https://github.com/Abhinav-Sharmaaaa/ReCoreUI-Revamp/commit/ea503534342d6e0e5148c9e79f6f2c40ecbe1fa4)). New triage checks parser anchors. | Compare actual freezer task format, parser, SELinux and thermal/charging controls with stock. Correct only the proven incompatibility; preserve safety and diagnostic behaviour. |
| Apktool framework handling | Ported upstream resource decoding tag, marker support and failure diagnostics into inherited tooling ([83494a3](https://github.com/Abhinav-Sharmaaaa/ReCoreUI-Revamp/commit/83494a3d639a1c438af585ffa6340bc9bcb6d70f), [222079c](https://github.com/Abhinav-Sharmaaaa/ReCoreUI-Revamp/commit/222079cd19ef9878b4bb1dc030852c5fc9c62069)). Legacy path remains disabled. | Verify actual Android 17 framework identity, resources and DEX tooling; rebuild/sign only in an authorised compatible environment, without signature bypass. |
| Adjustable blur (0–100) | Preserved Settings and SystemUI upstream scripts outside active patch searches under `references/revamp-8.5/blur_slider/`. Not enabled. | Both Android 17 apps must match and rebuild together; prove application, setting persistence/default, UI stability, accessibility, 60/90 Hz frame timing, memory and thermal impact. Roll back both together on failure. |
| A14/A146M-specific changes | Not imported into M14 Core. | Separate direct evidence of target applicability. |

## Read-only compatibility triage

Run only with privately extracted, correctly attributed inputs. No inputs or output logs should be committed.

```sh
bash build.sh --review-revamp --xhci-module "$EXTRACTED_M14_XHCI_KO"
bash build.sh --review-revamp --ssrm "$DECODED_M17_SSRM"
bash build.sh --review-revamp --settings "$DECODED_M17_SETTINGS" --systemui "$DECODED_M17_SYSTEMUI"
```

The module check expects an uncompressed ARM64 relocatable ELF with a bounded function symbol. It compares two known instruction sites; it does not verify the full function, module signature or load compatibility. The SSRM and blur checks only look for candidate anchors in decoded source. All reports are analysis-only and deny patch approval, including when anchors match. The scripts in the isolated reference directory are upstream examples, not executable Nexus build hooks. Do not run them on the only copy of firmware.

Before feature integration, complete the existing [release checklist](../RELEASE_CHECKLIST.md) and [Core analysis](../../BUILD_GUIDE.md). Keep the fingerprint camera-control feature in its separate future backlog. No OTA changes.

## Required regression coverage

- Preserve the M14's stock kernel/module provenance, vendor HALs, AVB/encryption, power and thermal protections.
- Re-test the upstream reported fixed bugs (volume, video recording, LockStar, Bluetooth calls, low brightness) and fingerprint notification gesture against the actual Core image.
- Reproduce the upstream open issues (SSRM, USB OTG, Eye Comfort Shield, call screening and AI functionality). Do not mark anything fixed based on a CI package, copied script or absent warning.
- After Core acceptance, enable only individual AI features with verified framework, library/model, signing and region compatibility; record real outputs and resource cost. Do not transplant Android 16 donor components wholesale.
