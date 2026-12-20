# Known issues and open questions

| Finding | Consequence | Next evidence |
| --- | --- | --- |
| The M17 INS catalogue lists `M176BXXS8DZK6`, but its payload has not been inspected. | The proposed Android 17 framework cannot yet be evaluated. | Authorised archive, independent digest and extracted properties |
| Stock regional images `prism` and `optics` fail AVB data checks at block zero in both F and G samples. | Neither sample is approved as recovery media. | Resolve the disagreement without suppressing verification. See [security findings](../SECURITY.md). |
| The handset’s exact build and board revision remain unconfirmed. | The Indian binary F sample is a provisional reference. | Confirm model, active CSC, build and revision without collecting personal identifiers. |
| The inspected S23 FE software runs Android 16. | Its packages cannot be assumed compatible with One UI 9. | Compare dependencies and test each feature after Core. |
| No Nexus image has been flashed or booted. | Hardware, performance, battery life and installation remain unverified. | Controlled testing on an authorised M14 after recovery and static checks |

## Regression candidates

Earlier ReCoreUI work mentions USB OTG reboots, low speaker volume, Bluetooth calls, camera recording, display and Eye Comfort Shield, notifications, fingerprint gestures, LockStar, call screening, SystemUI failures, charging, idle drain and SSRM. None is a confirmed Nexus regression. Reproduce each against stock and Core before assigning a cause. Review upstream commits `ae61271` and `213c219` before carrying any USB patch forward.

[SSRM investigation](../SSRM_ANALYSIS.md) · [Test report](../TEST_REPORT.md) · [Recovery guidance](../RECOVERY_GUIDE.md)

See the [Revamp 8.5 integration review](roadmap/REVAMP_8_5_INTEGRATION.md) for candidate fixes, source provenance and explicit acceptance gates. The USB workaround and SSRM log suppression are inherited reference code only; the blur slider is staged outside build hooks.
