# Development roadmap

**Current stage · Development**
The goal is ReCoreUI Nexus 9.0 Ultra. No release date is set.

| Stage | Evidence needed to advance | State |
| --- | --- | --- |
| Reference | Repeat M14 extraction, record geometry and establish native and thermal baselines | Stock analysis completed. CSC investigation open. |
| Donor comparison | Verify the M17 archive, identity, framework, interfaces and group capacity | Awaiting archive |
| Core · Alpha | Build reproducible M14 images and package with verified model, size, integrity and recovery checks | Pending |
| Bootable Alpha | Demonstrate first boot, setup and repeated restarts on the physical M14 | Pending |
| Beta | Validate camera, radio, audio, USB, encryption, sensors, power, SSRM and charging | Pending |
| Ultra integration | Test one optional feature at a time against Core, with a removal path and resource measurements | Pending |
| Release candidate | Resolve critical defects and repeat regression, recovery, performance and battery tests | Pending |
| Stable | Complete physical acceptance and publish source provenance, limitations and release hashes | Pending |

No optional feature may displace the target thermal or charging controls. See the [compatibility matrix](../COMPATIBILITY_MATRIX.md), [feature assessment](../GALAXY_AI_COMPATIBILITY.md) and [progress tracker](../PROGRESS.json).

[Revamp stability and blur integration review](roadmap/REVAMP_8_5_INTEGRATION.md): run static compatibility triage before any adoption; complete Core hardware acceptance before optional features.

The source-only Core input stage now supports verified offline partition staging after donor comparison. The actual migration stage is blocked until the pinned M17 archive and target reference are available; the staged logical copies must never be flashed.
