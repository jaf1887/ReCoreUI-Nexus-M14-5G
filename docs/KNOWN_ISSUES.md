# Known issues and open questions

| Finding | Consequence | Next evidence |
| --- | --- | --- |
| The [DZK6 extraction](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/blob/7870af036adb78d9e0d01d4851fe7410caf88b3e/FIRMWARE_MANIFEST.json) confirms Android 17, SDK 37 and One UI 9. Independent publisher digests remain unavailable. | Input provenance is incomplete. | Authenticate the M14 and M17 inputs before release. |
| [Core02 startup checks](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/blob/7870af036adb78d9e0d01d4851fe7410caf88b3e/docs/DEVELOPMENT_CHECKPOINT.md#core02-startup-graph) leave the `init_dev_config` path unresolved. | Static analysis cannot confirm service startup. | Resolve the property and check privileged permissions for retained M14 product apps. |
| The [VINTF comparison](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/blob/7870af036adb78d9e0d01d4851fe7410caf88b3e/docs/DEVELOPMENT_CHECKPOINT.md#readback-and-remaining-failures) found four extra undeclared security interfaces on Core. Strict SELinux checks also failed. | Samsung services and enforcement remain unverified. | Reconcile the service bindings and validate strict policy without weakening protections. |
| M14 and M17 health services differ in sensor selection and battery access. | Charging and thermal behaviour are unknown. | Validate M14 policy, SSRM, sensor readings and charging against stock. |
| [Core02 uses test signing metadata](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/blob/7870af036adb78d9e0d01d4851fe7410caf88b3e/docs/DEVELOPMENT_CHECKPOINT.md#core02-boot-metadata). | Offline hash checks cannot establish bootloader trust or safe recovery. | Verify signing trust and a complete recovery path before device tests. |
| Stock regional images `prism` and `optics` fail AVB data checks at block zero in both F and G samples. | Neither sample is approved as recovery media. | Resolve the disagreement without suppressing verification. See [security findings](../SECURITY.md). |
| The handset’s exact build and board revision remain unconfirmed. | The Indian binary F sample is a provisional reference. | Confirm model, active CSC, build and revision without collecting personal identifiers. |
| No Nexus image has been flashed or booted. | Hardware, performance, battery life and installation remain unverified. | Controlled testing on an authorised M14 after recovery and static checks |

## Regression candidates

Earlier ReCoreUI work mentions USB OTG reboots, low speaker volume, Bluetooth calls, camera recording, display and Eye Comfort Shield, notifications, fingerprint gestures, LockStar, call screening, SystemUI failures, charging, idle drain and SSRM. None is a confirmed Nexus regression. Reproduce each against stock and Core before assigning a cause. Review upstream commits `ae61271` and `213c219` before carrying any USB patch forward.

[SSRM investigation](../SSRM_ANALYSIS.md) · [Test report](../TEST_REPORT.md) · [Recovery guidance](../RECOVERY_GUIDE.md)

See the [Revamp 8.5 integration review](roadmap/REVAMP_8_5_INTEGRATION.md) for candidate fixes, source provenance and explicit acceptance gates. The USB workaround and SSRM log suppression are inherited reference code only; the blur slider is staged outside build hooks.
