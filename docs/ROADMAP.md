# Development roadmap

**27 December 2026 · Stable Core is the first release target.** Core02 is a private development image. Release timing depends on stability testing and recovery verification.

| Stage | Evidence needed to advance | State |
| --- | --- | --- |
| M14 reference | Reproduce extraction and verify the hardware baseline and recovery inputs | Six images reproduced. CSC integrity and exact handset revision open. |
| M17 comparison | Confirm identity, provenance, interfaces and partition fit | DZK6 extracted. Publisher authentication and interface checks open. |
| Core02 assembly | Fit the rebuilt system and five M14 partitions into the stock layout | [Offline readback passed](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/blob/7870af036adb78d9e0d01d4851fe7410caf88b3e/TEST_REPORT.md#core02-assembly) |
| Startup and compatibility | Review product permissions, init, VINTF, strict SELinux policy and thermal services | [Host checks in progress](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/blob/7870af036adb78d9e0d01d4851fe7410caf88b3e/docs/DEVELOPMENT_CHECKPOINT.md#art-comparison) |
| Core Alpha | Verify reproducibility, signing trust, installer, encryption and recovery | Blocked |
| Bootable Alpha | Demonstrate first boot, setup and repeated restarts on the physical M14 | Untested |
| Beta | Validate cameras, radio, audio, USB, sensors, power, SSRM and charging | Pending |
| Release candidate | Resolve critical defects and repeat regression, recovery, performance and battery tests | Pending |
| Stable Core | Complete [physical acceptance and release review](RELEASE_CHECKLIST.md), publish provenance, limitations and hashes | Unscheduled |

## After stable Core

- **Ultra and S23 FE Galaxy AI** are deferred. Evaluate [each candidate](../GALAXY_AI_COMPATIBILITY.md) separately for compatibility, resource cost and rollback.
- **[Nexus Camera Control](roadmap/NEXUS_CAMERA_CONTROL.md)** remains a future experiment. Verify fingerprint events and biometric safety before considering integration.

Neither feature blocks Core. Keep the M14 thermal and charging protections intact. Review [Revamp changes](roadmap/REVAMP_8_5_INTEGRATION.md) against the target before adopting them.

[Project status](../PROJECT_STATUS.md) · [Compatibility matrix](../COMPATIBILITY_MATRIX.md) · [Progress tracker](../PROGRESS.json)
