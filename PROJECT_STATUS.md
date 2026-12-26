# ReCoreUI 9 Ultra — M14x Edition

**Development**

**Main development device — Galaxy M14 5G (SM-M146B, m14x)**

The binary F reference M146BXXSFDZI1 passed ZIP integrity checks and all five embedded Odin checksums. An independently authenticated digest and the phone's full build and board revision remain outstanding. No device writes have been performed.

M176BXXS8DZK6 extracted properties confirm Android 17, SDK 37 and One UI 9. The unmodified donor exceeds capacity. The private Core02 image fits the M14 layout using DZI1 product and rebuilt DZK6 system. Samsung health policy compatibility remains unresolved. The local S23 FE reference is Android 16 and remains isolated. No release package exists.

See [firmware evidence](FIRMWARE_MANIFEST.json), [progress](PROGRESS.json) and [host tests](TEST_REPORT.md).

## Core02 development image

The 8,287,944,704-byte raw super passed offline partition readback. It uses private test metadata and has no verified installation path. See [Core02](docs/DEVELOPMENT_CHECKPOINT.md#core02-private-assembly).

## Earlier DZK6 metadata and policy checkpoint

The corrected EROFS tar rebuild preserved source metadata and file hashes across system and product. The unsigned validation images fit before AVB. Policy compilation, security and telephony HAL differences, thermal policy retention, AVB, rollback and physical testing remain open. See BUILD_MANIFEST.json for local hashes.
