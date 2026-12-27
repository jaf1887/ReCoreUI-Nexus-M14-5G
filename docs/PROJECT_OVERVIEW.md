![ReCoreUI Nexus engineering notes](../assets/brand/documentation-header.png)

# Can a newer operating system run safely on the Galaxy M14 5G?

ReCoreUI Nexus investigates that question using the Samsung Galaxy M14 5G as a fixed hardware target. The private Core02 image pairs the Galaxy M17 5G Android 17 system with five M14 logical partitions. The M14 stock reference provides a baseline for comparison.

## The computer science problem

An Android app asks the operating system to do something, such as opening a camera. The operating system relies on a hardware service, which in turn uses libraries and kernel drivers. If one component expects a different interface, the camera may fail even when the app installs and the home screen looks normal.

The project therefore separates two questions. Can the new software find the interfaces it needs? Can the real hardware perform the requested task safely? The first can be investigated on a development computer. The second needs a phone.

## What the project adds

The starting point was [ReCoreUI-Revamp](https://github.com/Abhinav-Sharmaaaa/ReCoreUI-Revamp), derived from Krrish Jaat’s ReCoreUI. It supplied the firmware framework, device objectives and earlier porting work. The [Nexus branch](../scripts/port9) adds Python tools for inspecting firmware, tracing dependencies and preserving evidence between runs. The project does not claim authorship of Android, One UI, the kernel or the inherited framework.

Three examples illustrate the engineering work.

| Technique | Application | Decision |
| --- | --- | --- |
| Binary parsing and bounds checks | Reconstruct six partitions from a single storage image and compare hashes across runs. | Reject an extent outside the device or one that overlaps another partition. |
| Graph traversal | Follow shared-library dependencies from 47 hardware services and four system library entry points. | Flag missing providers and inspect versioned imports before changing the operating system. |
| Controlled comparison | Compare two stock firmware revisions after a verified boot check fails. | Keep both out of verified recovery guidance while the cause remains unknown. |

## A worked example for a presentation

The M14 stock partition group allows 8,283,750,400 bytes. It uses 7,852,240,896 bytes. Subtraction gives **431,509,504 bytes** of nominal space. The S23 FE reference alone uses 9,849,319,424 bytes in its group.

Copying that layout would exceed the M14 limit. This simple calculation rules out one approach before any phone is put at risk. It also explains why Ultra features must be evaluated individually. The unmodified M17 system and product also exceed the M14 budget. Core02 fits by rebuilding the system and retaining the M14 product partition.

## How to demonstrate the work

Run the [source checks](../README.md#run-the-source-checks) on a Linux computer. Open [the pipeline tests](../scripts/port9/test_core.py) and show how a changed checkpoint, an oversized system or another model with the same codename is rejected. Then compare the [test report](../TEST_REPORT.md) with the [unresolved issues](KNOWN_ISSUES.md).

This demonstrates Python and shell programming, binary formats, graphs, reproducible experiments, version control and the distinction between evidence and inference. It also illustrates a limit of automation. A dependency graph cannot measure battery drain or prove that a phone will boot.

## Current conclusion

The stock reference can be analysed reproducibly. Whether the proposed M17 system can run on the M14 remains open. The [next experiment](../PROJECT_STATUS.md) checks Android 17 privileged permissions for retained M14 apps. Boot, camera, call, encryption and thermal tests follow only after static checks and recovery preparation.
