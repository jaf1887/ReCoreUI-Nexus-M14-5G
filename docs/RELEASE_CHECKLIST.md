# Release readiness checklist — ReCoreUI Nexus

**Current status: development only; this checklist is not permission to flash.** Complete a separate record for each proposed tag/commit.

## Record
- Date (UTC):
- Candidate version / exact Git commit:
- Target: Galaxy M14 5G (SM-M146B / m14x)
- Exact firmware/CSC and tested hardware revision:
- Maintainer/reviewer:
- Evidence links (CI, reports, redacted logs):

## Required gates

- [ ] Verify exact source revisions, original notices, dependency licensing and redistribution rights.
- [ ] Obtain authorised M17 firmware and trusted digest; confirm donor identity, partition sizes and compatibility.
- [ ] Resolve outstanding CSC AVB integrity failures without suppressing checks.
- [ ] Pass source fixtures, static checks and Core build; record exact manifest and output checksums.
- [ ] Verify AVB, SELinux, encryption, thermal/charging protections, installer and recovery independently.
- [ ] Verify a safe recovery/restore route and offline backups before any separately authorised device test.
- [ ] Document real-device boot and hardware tests: storage, display/touch, radio/calls/data, Wi-Fi/Bluetooth, audio, camera, fingerprint, charging and thermal behaviour.
- [ ] Compare repeated reboot/suspend and sustained-load stability to an appropriate baseline.
- [ ] Review USB OTG, SSRM, Apktool and blur candidates using the [Revamp acceptance gates](roadmap/REVAMP_8_5_INTEGRATION.md); record exact device and firmware evidence before calling upstream fixes resolved.
- [ ] Evaluate Ultra and Galaxy AI additions individually after Core passes. Record feature-specific dependencies, actual results and rollback.
- [ ] Keep fingerprint camera control in the future-feature backlog until independently verified.
- [ ] Prepare accurate release notes, checksums, known limitations, licence notices and validated recovery guidance.
- [ ] Obtain explicit maintainer go/no-go decision with links to evidence.

## Verification record

| Gate | Status (pending / passed / failed / blocked / not applicable) | Exact evidence link and date |
| --- | --- | --- |
| Provenance and licences | Pending | |
| Host/source checks | Pending | |
| Build and integrity | Pending | |
| Packaging and recovery | Pending | |
| Physical boot and hardware | Pending | |
| Stability and security | Pending | |
| Release review | Pending | |

Keep all gates pending until evidence for this exact candidate is available. Previous workflow success does not automatically apply to a changed candidate. Report failures honestly. Never upload private device dumps, firmware archives, identifiers or signing keys.

Reference: [Test report](../TEST_REPORT.md) · [Security notes](../SECURITY.md) · [Recovery notes](../RECOVERY_GUIDE.md) · [Project status](../PROJECT_STATUS.md).
