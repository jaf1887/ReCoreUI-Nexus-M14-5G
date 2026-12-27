# ReCoreUI Nexus 9.0 Core

**27 December 2026 · Galaxy M14 5G (SM-M146B) · Development only**

Core02 fits the M14 storage layout and passed offline readback. **Do not flash.** No physical boot, working recovery path or release date has been confirmed.

## What changed

| Milestone | Recorded evidence |
| --- | --- |
| M17 system inspected | [M176BXXS8DZK6](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/blob/7870af036adb78d9e0d01d4851fe7410caf88b3e/FIRMWARE_MANIFEST.json) reports Android 17, SDK 37 and One UI 9. Independent publisher authentication remains open. |
| Core02 assembled privately | The rebuilt DZK6 system uses the M14 modem client and trial framework policy. The other five logical partitions remain stock M146BXXSFDZI1. The [build record](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/blob/7870af036adb78d9e0d01d4851fe7410caf88b3e/BUILD_MANIFEST.json) reports an 8,287,944,704-byte raw super image. |
| Offline readback passed | [All six partition hashes and the M14 layout matched](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/blob/7870af036adb78d9e0d01d4851fe7410caf88b3e/TEST_REPORT.md#core02-assembly). The stock and test signers differ. |
| Startup checks extended | The [development checkpoint](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/blob/7870af036adb78d9e0d01d4851fe7410caf88b3e/docs/DEVELOPMENT_CHECKPOINT.md#art-comparison) records 175 passing Linux tests, including checks of ARM and ARM64 startup inputs. Runtime behaviour remains unknown. |

These results come from [the port branch at `7870af0`](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/commit/7870af036adb78d9e0d01d4851fe7410caf88b3e). The default branch, `9.0-nexus`, contains the public tracker and source checks. Its [staging command](BUILD_GUIDE.md#stage-verified-core-migration-inputs) prepares inputs only. The [Revamp review](docs/roadmap/REVAMP_8_5_INTEGRATION.md) tracks separate upstream work. USB OTG and SSRM still need device testing.

## Next work

Check Android 17 privileged permissions for the retained M14 product apps in a separate candidate. Keep Core02 as the comparison point. Then resolve the [open issues](docs/KNOWN_ISSUES.md), including startup paths, Samsung hardware interfaces, strict SELinux policy, charging and thermal behaviour, verified boot and recovery. Confirm the handset build and board revision before physical testing.

## Release scope

The first target is a stable Core port. The 26 December roadmap decision defers Ultra and the S23 FE Galaxy AI donor to a later release. [Nexus Camera Control](docs/roadmap/NEXUS_CAMERA_CONTROL.md) also stays in the backlog. Neither is required for Core acceptance.

[Roadmap](docs/ROADMAP.md) · [Release checklist](docs/RELEASE_CHECKLIST.md) · [Test report](TEST_REPORT.md) · [Progress data](PROGRESS.json) · [Maintainer guide](docs/MAINTAINER_GUIDE.md)
