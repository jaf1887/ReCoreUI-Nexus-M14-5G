# ReCoreUI bugs and improvements

The checkboxes record the maintainer report relayed by the user. The report
did not identify a build. All eight checks remain pending on physical M14
Core hardware. Compare against stock with the same peripherals and settings.

## Reported fixed · regression checks

- [x] Black screen at low brightness — check minimum brightness, auto brightness and wake in a dark room.
- [x] Camera crash during video recording — switch modes, record on both cameras, save and play back audio and video.
- [x] Bluetooth calling — verify microphone and earpiece in both call directions, then reconnect and repeat.
- [x] Low system volume — compare system sounds, media and calls at matched safe volume steps.

## Reported open · investigate on Core

- [ ] SSRM warning on boot — check cold and warm boots for service restarts, sensor errors and valid thermal limits. Keep protections active. See [SSRM analysis](SSRM_ANALYSIS.md).
- [ ] Restart on USB OTG — compare the exact target xHCI module against upstream commits `213c219` and `ae61271` before considering any change. Test host entry, read-only enumeration and safe detach with a spare accessory.
- [ ] Eye Comfort Shield — check visible warmth changes on the LCD with manual and scheduled activation, including after wake.
- [ ] Call Screening — establish regional, language and account availability first. Verify screening and handoff with a consenting caller.

Record the build, reproduction steps and outcome before closing a Core issue.
Keep raw logs and personal details private. Also check LockStar, gestures,
reboots, SystemUI, notifications, Samsung services, charging and idle drain.

## Planned improvements

Measure boot time, memory pressure and idle battery drain against stock before tuning.

## USB OTG evidence

The extracted DZI1 xhci-exynos.ko SHA-256 is
`1bd074ded8275aeeeca94ab6b83098e9c70ebf719778212754f6b01454c5f502`.
AArch64 disassembly shows the upstream load sequence at
xhci_exynos_probe +0x780 and +0x79c. The later null check at +0x7c0
belongs to the second chain. This matches the reported code pattern.
The actual pointer state and reboot cause remain unknown. No kernel
patch was applied.
