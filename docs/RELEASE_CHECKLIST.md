# Release readiness checklist — ReCoreUI Nexus

**Current status: development only; this checklist is not permission to flash.** Complete a separate record for each proposed tag/commit.

## Record
- Date (UTC):
- Candidate version / exact Git commit:
- Target: Galaxy M14 5G (SM-M146B / m14x)
- Exact firmware/CSC and tested hardware revision:
- Maintainer/reviewer:
- Evidence links (CI, reports, redacted logs):

## Required gates for stable Core

- [ ] Verify exact source revisions, original notices, dependency licensing and redistribution rights.
- [ ] Verify M17 provenance against an independently trusted digest. Confirm donor identity, partition sizes and compatibility for this candidate.
- [ ] Resolve outstanding CSC AVB integrity failures without suppressing checks.
- [ ] Pass source fixtures, static checks and Core build; record exact manifest and output checksums.
- [ ] Verify AVB, SELinux, encryption, thermal/charging protections, installer and recovery independently.
- [ ] Verify a safe recovery/restore route and offline backups before any separately authorised device test.
- [ ] Document real-device boot and hardware tests: storage, display/touch, radio/calls/data, Wi-Fi/Bluetooth, audio, camera, fingerprint, charging and thermal behaviour.
- [ ] Compare repeated reboot/suspend and sustained-load stability to an appropriate baseline.
- [ ] Check privileged app permissions, init service paths, VINTF and strict SELinux policy for the mixed M17 system and M14 product.
- [ ] Verify USB OTG and SSRM on the target. Use the [Revamp acceptance criteria](roadmap/REVAMP_8_5_INTEGRATION.md) for any adopted changes.
- [ ] Prepare accurate release notes, checksums, known limitations, licence notices and validated recovery guidance.
- [ ] Obtain explicit maintainer go/no-go decision with links to evidence.

## Deferred work

Ultra, S23 FE Galaxy AI, the optional blur slider and [fingerprint camera control](roadmap/NEXUS_CAMERA_CONTROL.md) are outside Core acceptance. Evaluate each proposed addition separately after stable Core, with dependency checks, physical tests and a rollback plan.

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
