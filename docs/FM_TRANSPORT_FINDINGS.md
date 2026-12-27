# FM transport findings — SM-X216B / gta9p

## What the repository and matching kernel source show

### 1. Board Bluetooth/FM transport is WCN3990 + Slimbus
The GTA9P kernel device-tree overlay `arch/arm64/boot/dts/samsung/gta9/gta9p/blair-sec.gta9p.overlay.00.dts` contains `qcom,wcn-btfm = <0x1>`.
The shared Blair device tree `arch/arm64/boot/dts/vendor/qcom/blair.dts` declares a `btfmslim_slave` endpoint and identifies `btfmslim_codec = "/soc/slim@a5c0000/wcn3990"`.
The device tree also lists `bt_fm_slim.ko` in `device/samsung/gta9p/modules.load`.

This is evidence of a WCN3990 Bluetooth/FM Slimbus route. It does not by itself prove the FM tuner is enabled, calibrated, or usable by Android.

### 2. Do not confuse the Slimbus route with the legacy Iris transport
The imported Qualcomm `init.qti.fm.sh` writes to:
`/sys/module/radio_iris_transport/parameters/fmsmd_set`.
The matching device-tree/module evidence above is for WCN3990 + `bt_fm_slim`; the current device module list does not list `radio_iris_transport.ko`.
Therefore the inherited script's Iris transport assumption is unverified and may be from a different Qualcomm FM implementation. Do not add a guessed module or force this sysfs write.

### 3. RTC6226 is a separate, unproven path
The GTA9P kernel source contains the Richwave RTC6226 I2C driver under `drivers/media/radio/rtc6226/`, but the matching `gta9p_eur_openx_defconfig` explicitly says `# CONFIG_MEDIA_RADIO_SUPPORT is not set`.
The GTA9P board overlay inspected here does not contain a `compatible = "rtc6226"` node. The existence of driver source is not proof that this tablet has a discrete RTC6226 tuner.
Do not enable RTC6226 or add an I2C device node without board-level evidence for the chip, I2C bus/address, interrupt GPIO, and regulator rails.

### 4. Android FM service remains the main missing proprietary component
The device manifest advertises `vendor.qti.hardware.fm@1.0::IFmHci/default`, and the repository contains the FM interface/implementation shared libraries plus `fm_qsoc_patches`.
However, no matching FM HIDL service executable is present under `vendor/bin/hw` in this repository. A manifest entry and implementation .so do not start a HIDL service by themselves.
A Sony Qualcomm FM integration issue documents the same failure mode: clients repeatedly wait for `IFmHci/default` until the matching proprietary service binary is supplied. See https://github.com/sonyxperiadev/vendor-qcom-opensource-fm-commonsys/issues/1

## Safe conclusion
- Confirmed in source: AArch64 FM blobs and QMI dependencies are present; WCN3990/Slimbus declarations and `bt_fm_slim.ko` are present.
- Not confirmed: the actual tuner silicon/board route, correct WCN3990-compatible `IFmHci` service executable, firmware/calibration pairing, and Android 16 runtime compatibility.
- Do not copy an FM service binary from an unrelated device and do not enable RTC6226 by assumption.
- The next valid engineering step is to identify the exact FM service executable and matching firmware from an SM-X216B firmware/vendor source, then verify its ELF dependencies and init/VINTF integration before any device-side testing.
