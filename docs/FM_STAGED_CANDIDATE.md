# FM staged Bluetooth implementation candidate

Target: Samsung Galaxy Tab A9+ 5G, SM-X216B (gta9p), SM6375 / Blair
Branch: `fm-android16-bringup`

## Staged file

`vendor/samsung/sm6375-common/proprietary/vendor/lib64/fm-staging/android.hardware.bluetooth@1.0-impl-qti.so`

- Source repository: [gmillz/vendor_samsung_gta9p-common](https://github.com/gmillz/vendor_samsung_gta9p-common)
- Source branch: `lineage-22.2`
- Source device: Galaxy Tab A9+ Wi-Fi, SM-X210 / gta9pwifi (not SM-X216B)
- Source blob SHA-1: `1f723855571f533188cb29385a8dc67fce7883c3`
- Staged file size: 530,928 bytes

The common vendor makefile copies the complete `vendor/samsung/sm6375-common/proprietary/vendor` subtree. The staged file is therefore included in the Vendor package at `/vendor/lib64/fm-staging/`, not the dynamic-linker lookup path `/vendor/lib64/hw/`.

## Safety boundary

This is **not** an SM-X216B-extracted binary and is **not approved for runtime loading**. Its location is intentionally quarantined. Do not rename or move it into `lib64/hw` until the complete ABI audit passes: undefined-symbol resolution against candidate exports and all target dependency libraries, vendor interface compatibility, and exact X216B runtime validation.

## Final source-level service audit

- The Samsung Bluetooth service executable exists at `/vendor/bin/hw/android.hardware.bluetooth@1.0-service-qti`.
- Its init rc defines `vendor.bluetooth-1-0-qti` in class `hal`, with no `disabled` directive.
- The device manifest already declares `vendor.qti.hardware.fm@1.0::IFmHci/default` over HIDL/HwBinder.
- The FM HAL still depends on `android.hardware.bluetooth@1.0-impl-qti.so`; the staged file does not satisfy this dependency because it is outside `lib64/hw`.
- The FM init rc defines `fm_dl` as `disabled` and `oneshot`.
- `init.qti.fm.sh` writes to `/sys/module/radio_iris_transport/parameters/fmsmd_set`; that transport was not found in the audited GTA9P kernel tree.

## Verification status

| Check | Result |
|---|---|
| Binary included in Vendor source package | Yes, quarantined under `lib64/fm-staging` |
| Exact SM-X216B provenance | No |
| Full ABI/dynamic-symbol closure | Not proven |
| Bluetooth service observed running on device | Not checked; source inspection cannot establish runtime state |
| `IFmHci/default` observed registered at runtime | Not checked |
| FM tuner/reception operational | No; not established |

No init rc, VINTF manifest, kernel driver, or runtime load path was changed by this staging operation.
