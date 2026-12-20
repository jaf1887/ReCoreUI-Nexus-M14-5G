<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/banner-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="assets/brand/banner-light.png">
  <img alt="ReCoreUI Nexus for Samsung Galaxy M14 5G. Engineered Beyond Stock." src="assets/brand/banner-light.png" width="100%">
</picture>

<h1 align="center">ReCoreUI Nexus</h1>

<p align="center">
  <a href="https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/actions/workflows/port9.yml"><img src="https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/actions/workflows/port9.yml/badge.svg?branch=9.0-nexus" alt="GitHub Actions source build and tests"></a>
  <a href="https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/releases"><img src="assets/brand/release.svg" alt="Firmware release unavailable"></a>
  <a href="LICENSE"><img src="assets/brand/licence.svg" alt="MIT licence"></a>
  <a href="PROJECT_STATUS.md"><img src="assets/brand/status.svg" alt="In development"></a>
</p>

<p align="center">
  <a href="docs/PROJECT_OVERVIEW.md">Portfolio overview</a> ·
  <a href="docs/ARCHITECTURE.md">Architecture</a> ·
  <a href="TEST_REPORT.md">Test evidence</a> ·
  <a href="docs/ROADMAP.md">Roadmap</a> ·
  <a href="CONTRIBUTING.md">Contribute</a>
</p>

ReCoreUI Nexus is an independent firmware project for the **Samsung Galaxy M14 5G**. It builds on [ReCoreUI-Revamp](https://github.com/Abhinav-Sharmaaaa/ReCoreUI-Revamp) and the original ReCoreUI framework. The engineering question is whether a newer Samsung operating system can work with the M14’s existing kernel, hardware services and safety controls.

> [!IMPORTANT]
> **Development only. No flashable release exists.** ReCoreUI Nexus 9.0 Ultra is the target release. The build badge covers source checks on a Linux host. No Nexus build has booted on a physical M14.

## What works today

The repository can inspect a firmware archive, recover its logical partitions and check dependencies without writing to a phone. The full stock control used the Indian M14 binary F reference `M146BXXSFDZI1`.

| Question | Evidence from the M14 reference |
| --- | --- |
| Can the extraction be reproduced? | A fresh run matched the layout and SHA-256 values of all six logical images. |
| How much space does stock leave? | The dynamic group has 431,509,504 bytes of nominal headroom before changes. |
| Can the stock kernel meet the public configuration baseline? | Its embedded configuration matched 267 base and 19 applicable conditional rules for Android 17’s level 7 matrix. |
| Can we trace hardware services to their libraries? | The static scan covered 47 services and 463 ELF files. The [test report](TEST_REPORT.md) explains the limits of that result. |
| Is the entire stock reference verified? | **No.** Two regional configuration images failed verified boot checks. See the [security analysis](SECURITY.md). |

## Devices and architecture

| Role | Device | Engineering decision |
| --- | --- | --- |
| Sole development target | Galaxy M14 5G · `SM-M146B` · `m14x` | Retain the kernel, vendor interfaces, display, radio, battery and thermal controls. Physical validation is pending. |
| Planned system donor | Galaxy M17 5G · `SM-M176B` · `a17x` | Samsung lists Android 17 and One UI 9. The archive is still needed to test compatibility. |
| Optional feature donor | Galaxy S23 FE · `SM-S711B` · `r11s` | The inspected reference runs Android 16. Assess each feature separately after Core works. |

**Core** is the proposed baseline for boot, calls, cameras, encryption, charging and thermal tests. **Ultra** will add only features with evidence that their dependencies, permissions and hardware requirements are satisfied. No Galaxy AI feature has been demonstrated on the target.

[Hardware matrix](COMPATIBILITY_MATRIX.md) · [Thermal policy](SSRM_ANALYSIS.md) · [Galaxy AI assessment](GALAXY_AI_COMPATIBILITY.md) · [Firmware references](FIRMWARE_MANIFEST.json)

## Run the source checks

Use Ubuntu or WSL2 with Python 3.10 or later, Git, Bash and the image utilities below. These tests use synthetic inputs. No firmware download, connected phone or signing key is required.

```bash
git clone --filter=blob:none --sparse --branch 9.0-nexus https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G.git
cd ReCoreUI-Nexus-M14-5G
git sparse-checkout set scripts/port9 docs assets/brand .github
sudo apt-get update
sudo apt-get install -y e2fsprogs erofs-utils android-sdk-libsparse-utils lz4
bash build.sh --check-port9
```

The [build guide](BUILD_GUIDE.md) covers the separate, local workflow for inspecting authorised firmware. It verifies the input identity, checks partition metadata, extracts filesystems and compares native dependencies. Intermediate results stay outside Git.

## Installation and safety

**Do not flash anything from this branch.** The installation method and recovery path remain unverified. Unlocking can erase data and permanently affect Knox. Samsung Wallet, Secure Folder, banking apps and device integrity checks may stop working.

Never use a donor bootloader, modem, partition table or EFS on the M14. Keep thermal protection and charging controls intact. Read the [installation prerequisites](INSTALL_GUIDE.md), [recovery notes](RECOVERY_GUIDE.md) and [known issues](docs/KNOWN_ISSUES.md).

## What comes next

1. Verify the exact M17 firmware and compare it with the M14 hardware interfaces.
2. Build Core and check filesystem sizes, security policy, encryption and recovery.
3. Test on the M14 under controlled conditions. Measure boot time, heat and battery use against stock.
4. Evaluate Ultra additions individually and retain a rollback path for each.

See the [development roadmap](docs/ROADMAP.md) for acceptance criteria. Contributions should include a reproducible test, the affected model and a clear account of what changed. Start with the [contributor guide](CONTRIBUTING.md).

## Public development and release readiness

See the [maintainer guide](docs/MAINTAINER_GUIDE.md) for issue triage, review and contribution workflows. Track release gates using the [release checklist](docs/RELEASE_CHECKLIST.md). Historical [source-check evidence](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/actions/runs/49320561824) is limited to Linux host checks and synthetic fixtures, not physical boot or release approval.

## Lineage and licence

Maintained by [jaf1887](https://github.com/jaf1887). Based on **Abhinav-Sharmaaaa’s ReCoreUI-Revamp** and **Krrish Jaat’s ReCoreUI**. The [credits](docs/UPSTREAM_CREDITS.md) distinguish inherited work from the Nexus additions.

The project carries the [MIT licence](LICENSE), copyright © 2026 Krrish Jaat. Third-party tools retain their own terms. Samsung firmware and trademarks remain the property of their respective owners. This project has no affiliation with Samsung or Google.

---

<p align="center">
  <img src="assets/brand/nexus.svg" width="42" alt=""><br>
  <strong>ReCoreUI Nexus</strong><br>
  <em>Engineered Beyond Stock.</em>
</p>
