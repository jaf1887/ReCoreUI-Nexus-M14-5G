# Provisional component policy
Samsung release records establish OS families only. Upstream m14x configuration supplies target assumptions. Donor hardware remains unverified.

|Component|M14|M17|S23 FE|Disposition|
|---|---|---|---|---|
|Framework|Android 15 F candidate|Android 17|Android 16|Requires adaptation|
|SoC, CPU, GPU|ex_1330 upstream|1330 expected|2200 expected|Must retain target implementation|
|Display, resolution, touch|60/90 Hz non-AMOLED per upstream|Unknown|Unknown|Must retain target implementation|
|RAM, refresh, sensors, NFC, GNSS|Unknown variant|Unknown|Unknown|Requires physical validation|
|Kernel, ABI, modules, dynamic partitions|Unknown|Unknown|Unknown|Must retain target implementation|
|Camera sensors and HAL, fingerprint|Side key per upstream|Unknown|Unknown|Must retain target implementation|
|Modem, radio, Wi-Fi, Bluetooth, USB, audio codecs|Unknown|Unknown|Unknown|Must retain target implementation|
|Battery capacity, charging, thermal zones, power and sensors HAL|Stock SIOP expected|Unknown|Unknown|Must retain target implementation|
|VINTF, SELinux, file encryption, KeyMint, Keystore|Unknown|Unknown|Unknown|Requires adaptation|

## Extracted binary F evidence superseding the provisional target column

| Item | M146BXXSFDZI1 | Decision |
|---|---|---|
| Vendor | SM-M146B, m14x, erd8535, s5e8535, Mali EGL, arm64-v8a and 32-bit ARM | Retain target |
| System | Android 15, SDK 35, One UI 70000, essi | Requires adaptation to M17 |
| Vendor interface | SDK 33, first API 33, VINTF target level 7 | Requires framework compatibility validation |
| Kernel | 5.15.197-android13-3-31192385 | Retain boot and matching modules |
| Boot images | boot, init_boot and vendor_boot v4, recovery v2 | Retain target |
| Dynamic group | 8,283,750,400 bytes maximum, 7,852,240,896 used | 431,509,504 bytes nominal headroom before alignment |
| Logical images | system, product, odm, vendor, system_dlkm and vendor_dlkm, all EROFS | Keep target layout |
| Data | F2FS with v2 inline wrapped-key file encryption and wrapped-key metadata encryption | Preserve fstab and validate KeyMint physically |
| Power | AIDL IPower 2, HIDL thermal 1.0 and 2.0 | Preserve target and test physically |

The older S711BXXSIGZH9 reference uses s5e9925, device r11s and a 12,002,000,896-byte group including optics and prism. Its 9,849,319,424 bytes of used extents exceed the M14 group. Its partition layout cannot be reused. The [Core02 experiment](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/blob/7870af036adb78d9e0d01d4851fe7410caf88b3e/docs/DEVELOPMENT_CHECKPOINT.md#core02-private-assembly) fits a rebuilt M17 DZK6 system alongside the five remaining M14 partitions. Its offline readback establishes layout and hash consistency only.

## Selected device manifest declarations

These entries precede SKU selection and override resolution. The table compares the original M14 and S23 FE samples. See [open issues](docs/KNOWN_ISSUES.md) for the M17 interface comparison. Keep M14 implementations and validate the M17 framework against them.

| HAL | M14 F | S23 FE GZH9 |
|---|---|---|
| android.hardware.camera.provider | aidl 1  ICameraProvider/internal/0 | hidl 2.6 @2.6::ICameraProvider/legacy/0 ICameraProvider/legacy/0 |
| android.hardware.biometrics.fingerprint | aidl 2 IFingerprint/default | hidl 2.1  IBiometricsFingerprint/default |
| android.hardware.thermal | hidl 1.0,2.0 @1.0::IThermal/default,@2.0::IThermal/default IThermal/default / hidl  @1.0::IThermal/default,@2.0::IThermal/default  override | hidl 1.0,2.0 @1.0::IThermal/default,@2.0::IThermal/default IThermal/default / hidl  @1.0::IThermal/default,@2.0::IThermal/default  override |
| vendor.samsung.hardware.thermal | hidl 1.0  ISehThermal/default | hidl 1.0  ISehThermal/default |
| android.hardware.power | aidl 2 IPower/default | aidl  IPower/default |
| android.hardware.usb | hidl 1.3  IUsb/default | hidl 1.3  IUsb/default |
| android.hardware.bluetooth | hidl 1.1 @1.1::IBluetoothHci/default IBluetoothHci/default | hidl 1.0 @1.0::IBluetoothHci/default IBluetoothHci/default |
| android.hardware.sensors | hidl 2.0  ISensors/default | hidl 2.0  ISensors/default |
| android.hardware.security.keymint | aidl 2 IKeyMintDevice/default,IRemotelyProvisionedComponent/default IKeyMintDevice/default,IRemotelyProvisionedComponent/default override | aidl  IKeyMintDevice/default,IKeyMintDevice/strongbox,IRemotelyProvisionedComponent/default IKeyMintDevice/default,strongbox,IRemotelyProvisionedComponent/default override |
| android.hardware.health | aidl 1 IHealth/default | hidl 2.1 @2.1::IHealth/default IHealth/default / hidl  @2.1::IHealth/default  override |
| android.hardware.wifi | hidl 1.6  IWifi/default | hidl 1.5  IWifi/default |
| android.hardware.nfc | hidl 1.2  INfc/default | hidl 1.2  INfc/default |
| android.hardware.gnss | aidl 2 IGnss/default IGnss/default | hidl 1.1 @1.1::IGnss/default IGnss/default / hidl 2.1 @2.1::IGnss/default IGnss/default |

## Model identity checks

[Google Play supported devices](https://storage.googleapis.com/play_public/supported_devices.html) lists SM-M146B as m14x, SM-M176B as a17x and SM-S711B as r11s. The a17x identifier is shared with SM-A176B and SM-E176B among others. Require both the M17 model and its Samsung PDA. Confirm the vendor property layout on the original M17 before accepting it. The reference HTML SHA-256 was 428e765495e7d1fd48dd257f27d5a15314207fe7f099a6cf35fb150d5f5ade6d.
