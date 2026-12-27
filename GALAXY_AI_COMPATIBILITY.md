# Galaxy AI compatibility

**Deferred until after stable Core.** The S23 FE donor is excluded from Core02 and the [Core release checklist](docs/RELEASE_CHECKLIST.md) does not require Galaxy AI.

## Secondary donor quarantine

Samsung INS lists S711BXXSKGZK1 on Android 16. No donor package presence, offline functionality, entitlement, RAM cost or service access has been established. All below require additional development and remain disabled.
- Writing, chat, calls, Live Translate, Interpreter and conversation translation
- Notes, browsing, transcription, formatting, grammar, summaries, AI Select, semantic search and suggestions
- Photo Assist, generative editing, object and audio erasure, drawing, sketch, portraits, gallery and video
- Circle to Search, Now Bar, Brief, Nudge, notification summaries and recommendations

For each candidate record package hash, signing identity, permissions, framework and native dependencies, accelerator availability, region, account, network, latency, memory and rollback evidence. No DeX, AOD, Secure Folder or Good Lock compatibility inferred.

## Local S711BXXSIGZH9 reference only

The existing unpacked system reports Android 16, SDK 36 and One UI 80500. Android aapt dump badging identified the following privileged APKs.

| APK | Package | Version | Minimum SDK | Target SDK | Native ABI |
|---|---|---|---|---|---|
| BixbyInterpreter | com.samsung.android.app.interpreter | 1.1.52.32 | 33 | 36 | arm64-v8a |
| CallAssistant | com.samsung.android.callassistant | 17.6.00.108 | 35 | 36 | arm64-v8a |

Both require additional development. Package presence does not establish translation support, licensing, service availability, model availability or runtime compatibility. No components copied.
