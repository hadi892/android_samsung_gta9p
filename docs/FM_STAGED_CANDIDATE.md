# FM staged Bluetooth implementation candidate

Target: Samsung Galaxy Tab A9+ 5G, SM-X216B (gta9p), SM6375 / Blair
Branch: `fm-android16-bringup`

## What was staged

The following binary is retained as a quarantined candidate only:

`samsung/sm6375-common/proprietary/vendor/lib64/fm-staging/android.hardware.bluetooth@1.0-impl-qti.so`

- Source repository: [gmillz/vendor_samsung_gta9p-common](https://github.com/gmillz/vendor_samsung_gta9p-common)
- Source branch: `lineage-22.2`
- Source device: Galaxy Tab A9+ Wi-Fi, SM-X210 / gta9pwifi
- Source blob SHA-1: `1f723855571f533188cb29385a8dc67fce7883c3`
- Target blob SHA-1: `1f723855571f533188cb29385a8dc67fce7883c3`
- Source file size: 539777 bytes (base64-decoded size estimate)

## Safety boundary

This is **not** an SM-X216B-extracted binary and is **not approved for runtime loading**.
It is stored under `vendor/lib64/fm-staging/`, not `vendor/lib64/hw/`. The staging path is deliberately different from the FM HAL's `DT_NEEDED` lookup path, so this file is not selected as `android.hardware.bluetooth@1.0-impl-qti.so` by the dynamic linker.

Do not rename or move it into `lib64/hw` until the complete ABI audit passes: undefined-symbol resolution against the candidate exports and all target dependency libraries, Android vendor interface compatibility, and exact X216B runtime validation.

## Service audit (source-level only)

The Samsung Bluetooth service executable already exists in the common vendor payload and contains FM registration code. Its init rc also exists and declares `vendor.bluetooth-1-0-qti` under class `hal`. The FM HIDL interface is already declared in the device manifest as `vendor.qti.hardware.fm@1.0::IFmHci/default`.

The FM implementation still has a hard runtime dependency on `android.hardware.bluetooth@1.0-impl-qti.so`. Staging this X210 candidate does not satisfy that dependency because it is intentionally outside `lib64/hw`.

The FM init script references the legacy `radio_iris_transport` path. The current kernel tree audit did not find that transport. Therefore the FM service registration and tuner path cannot be declared operational from source inspection alone.

## Verification status

- Binary retained in Vendor source tree: yes (quarantine path).
- Correct SM-X216B provenance: no.
- Dynamic symbol/ABI closure proven: no.
- Device service process observed running: no.
- `IFmHci/default` observed registered at runtime: no.
- FM reception verified: no.

This staging commit does not change init rc files, manifest declarations, kernel drivers, or runtime load paths.
