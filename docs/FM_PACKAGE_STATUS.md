# FM package inventory — SM-X216B / gta9p

Branch: `fm-android16-bringup`

## Files already present and wired into the build

The branch already contains the public Samsung GTA9P common-vendor FM payload under
`vendor/samsung/sm6375-common/proprietary/vendor/`:

- `bin/fm_qsoc_patches`
- `bin/fmconfig`
- `bin/fmfactorytest`
- `bin/fmfactorytestserver`
- `etc/init.qti.fm.sh`
- `etc/init/init.qti.fm.rc`
- `lib/ftm_fm_lib.so` and `lib64/ftm_fm_lib.so`
- `lib/hw/vendor.qti.hardware.fm@1.0-impl.so` and 64-bit counterpart
- `lib/vendor.qti.hardware.fm@1.0.so` and 64-bit counterpart

The device vendor makefile inherits
`vendor/samsung/sm6375-common/sm6375-common-vendor.mk`, which copies the common
vendor payload into the vendor partition. These files are not missing from this
branch and do not need to be copied a second time.

## Remaining hard blocker

The FM implementation ELF has a `DT_NEEDED` dependency on:

`vendor/lib64/hw/android.hardware.bluetooth@1.0-impl-qti.so`

The extraction manifest names this file, but the actual binary is absent from the
branch's recursive Git tree. A manifest entry is not a binary. The public
`bthavanish/android_vendor_samsung_gta9p-common` tree also does not contain it.
The similarly named files found in Xiaomi/other Qualcomm device trees are not
verified Samsung SM-X216B binaries and must not be copied into this device tree.

## Android 16 provenance

The public device-specific Samsung vendor repository identifies its extracted
blobs as coming from `X216BXXS9DYJ7` (Android 14 / One UI 6.1). The Android 16
firmware build `X216BXXSCEZEB` is reported to retain an Android 14 vendor base,
but that fact alone does not establish that every FM binary is identical or
compatible. No public exact-build extraction of the missing Bluetooth shim was
found during this check.

## Build status

**Not a complete, runnable FM stack.** The FM payload files listed above are
present and wired into the vendor build. The missing Bluetooth implementation
binary is a hard dynamic-link dependency; do not mark the stack complete, remove
the audit blocker, or claim FM reception works until the exact Samsung SM-X216B
binary is obtained and its ABI/dependencies are verified. No foreign OEM binary,
guessed driver, or fabricated service is included.
