# Known Issues and Fixed Bugs

## Fixed Bugs

- Black screen at low brightness — minimum backlight raised above 0 to prevent panel blackout.
- Camera crash during video recording — removed incompatible camera feature flags and corrected image codec entry to match the camera version; retained per-device camera lists.
- Bluetooth calling — fixed Bluetooth call audio path so call audio works alongside media playback.
- Low system volume — corrected system volume gain levels.

## Known Issues

- SSRM warning on boot — Samsung System Resource Manager emits a warning during boot. Root cause under investigation; do not suppress crash dialogs or thermal protections.
- Restart on OTG — device reboots when USB OTG is connected. Investigate before any USB OTG changes; review upstream commits ae61271 and 213c219 against the exact kernel.
- Eye Comfort Shield — feature not functioning correctly on current Core build.
- Call Screening — call screening feature not functioning correctly.

## Planned Improvements

- More optimizations coming soon for boot time, battery life, and RAM usage on Exynos 1330.

