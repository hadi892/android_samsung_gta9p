# Qualcomm FM bring-up — Galaxy Tab A9+ 5G (SM-X216B / gta9p)

## Scope
This branch tracks the Qualcomm FM stack in this device tree. CI is read-only: it does not root or modify the tablet, flash partitions, or execute vendor binaries.

## Existing FM artifacts
The repository already contains:
- vendor/bin/fm_qsoc_patches, fmconfig, fmfactorytest and fmfactorytestserver
- vendor/etc/init.qti.fm.sh and vendor/etc/init/init.qti.fm.rc
- vendor/lib64/ftm_fm_lib.so
- vendor/lib64/hw/vendor.qti.hardware.fm@1.0-impl.so
- vendor/lib64/vendor.qti.hardware.fm@1.0.so
- 32-bit FM libraries under vendor/lib/

The init service is named fm_dl, is disabled, and runs /vendor/bin/init.qti.fm.sh. The script calls fm_qsoc_patches with version 199217 and expects /sys/module/radio_iris_transport/parameters/fmsmd_set.

## Changes in this branch
1. Add the Qualcomm HIDL declaration vendor.qti.hardware.fm@1.0::IFmHci/default to the device VINTF manifest.
2. Add tools/audit_fm_stack.py to check FM artifacts, ELF ABI and dependencies, init linkage, VINTF, service executable, and kernel transport evidence.
3. Add a GitHub Actions workflow that runs the audit and uploads a Markdown report.

## Known blockers — not yet a working radio
- A VINTF entry only advertises IFmHci/default. It does not implement or start the HIDL service.
- No matching vendor.qti.hardware.fm@1.0 service executable is present under vendor/bin/hw in the current repository. Without the correct device-matched service process, HIDL clients may wait indefinitely.
- The Qualcomm init script expects radio_iris_transport. The exact kernel driver/module must be proven for this board and kernel.
- AArch64 architecture alone does not prove fm_qsoc_patches supports the actual tuner/chip. QMI dependencies, chip identifiers, I2C/radio nodes, firmware, and calibration must match.
- The common proprietary list identifies Android 14 source blobs. The README describes an Android 16 QPR2 build target, while BoardConfigCommon.mk selects VNDK 35. Exact Android 16/API 36 runtime compatibility is not established.

## Audit labels
PASS = static check passed. FOUND = file exists only. PLATFORM = expected platform dependency, exact linker namespace remains unverified. WARNING = provenance/platform mismatch. UNVERIFIED = evidence absent, not proof hardware lacks FM. BLOCKER = required integration artifact/evidence absent.

## Safe next steps
1. Run Actions → FM stack audit and download the gta9p-fm-audit artifact.
2. Obtain the exact SM-X216B firmware-matched FM HIDL service and kernel source/module evidence. Do not borrow another device's service binary.
3. Compare ELF dependencies and exported symbols against exact Android 16 vendor/system_ext libraries.
4. Only after static checks pass, test service registration and driver binding on a controlled build. This branch does not authorize flashing.
