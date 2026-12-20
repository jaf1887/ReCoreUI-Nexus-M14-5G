# ReCoreUI Nexus 9.0 Ultra

**Development · Galaxy M14 5G · SM-M146B**

The binary F control run completed on Linux. It reproduced six logical image hashes and found candidate libraries for the stock hardware services. The [test report](TEST_REPORT.md) records what was measured. The regional `prism` and `optics` integrity failures still prevent acceptance of the complete stock reference.

Samsung lists One UI 9 for the [M17 INS build](https://doc.samsungmobile.com/SM-M176B/035791251015/eng.html). The archive is still needed for donor analysis. The local S23 FE reference uses Android 16 and remains isolated. The handset’s full build and board revision are unconfirmed.

No Core or Ultra image has been built, released or physically tested. The source workflow runs synthetic tests. It does not upload firmware.

[Project overview](docs/PROJECT_OVERVIEW.md) · [Open issues](docs/KNOWN_ISSUES.md) · [Roadmap](docs/ROADMAP.md) · [Progress](PROGRESS.json) · [Release readiness checklist](docs/RELEASE_CHECKLIST.md) · [Maintainer guide](docs/MAINTAINER_GUIDE.md)

[Revamp integration review](docs/roadmap/REVAMP_8_5_INTEGRATION.md): newer upstream Apktool improvements and isolated blur references added; static compatibility triage available. USB, SSRM and optional features are unverified on Nexus.

The [Core input staging command](BUILD_GUIDE.md#stage-verified-core-migration-inputs) is implemented and fixture-tested. The M17 archive is still missing from this workspace. Staging has not been executed with real donor firmware. Previous [Revamp source CI](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/actions/runs/50647102754) passed; no physical validation is implied.
