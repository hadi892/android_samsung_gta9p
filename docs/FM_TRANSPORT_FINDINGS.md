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

### 4. Qualcomm Bluetooth service is present and may host FM registration
The device manifest advertises `vendor.qti.hardware.fm@1.0::IFmHci/default`. The repository contains the Qualcomm Bluetooth service executable `vendor/bin/hw/android.hardware.bluetooth@1.0-service-qti` and its init rc, as well as the FM interface/implementation shared libraries and `fm_qsoc_patches`.
Qualcomm Bluetooth HIDL implementations can register the FM `IFmHci` interface from the Bluetooth service process; a standalone executable named `vendor.qti.hardware.fm@1.0-service` is not necessarily expected. A captured Qualcomm boot log shows the Bluetooth service attempting to register FM and failing when the VINTF entry/passthrough implementation is missing: https://gist.github.com/chrmhoffmann/6d2b92c2c63f19c57517c41eb50caed2
A Sony Qualcomm FM integration issue separately documents clients waiting for `IFmHci/default` when the required proprietary service component is unavailable: https://github.com/sonyxperiadev/vendor-qcom-opensource-fm-commonsys/issues/1
The exact QTI Bluetooth binary in this repository must still be verified to register IFmHci on this build; presence of the file alone is not runtime proof. The static ELF audit also finds that `vendor.qti.hardware.fm@1.0-impl.so` needs `android.hardware.bluetooth@1.0-impl-qti.so`, which is not currently present in this repository's vendor tree. This dependency must be sourced from the matching SM-X216B vendor build, not borrowed from an unrelated device.


### 5. Cross-check against the public Samsung GTA9P vendor source and FCC report
A public Samsung GTA9P vendor-common repository exists for the same product family: `bthavanish/android_vendor_samsung_gta9p-common`, branch `lineage-23.2`. Its tree contains the Qualcomm FM implementation, FM utilities, and the inherited FM init script. Its sibling device-specific vendor repository identifies its blob source as firmware `X216BXXS9DYJ7` (Android 14 / One UI 6.1). This is useful corroboration that Samsung's GTA9P software package carries Qualcomm FM-related components, but it does not prove a physical tuner is fitted or that FM reception works.
The public common vendor tree does **not** contain `vendor/lib64/hw/android.hardware.bluetooth@1.0-impl-qti.so`; therefore it does not solve the unresolved DT_NEEDED dependency. The Xiaomi SM6375 common device tree lists the same library, but that is a different OEM/device and is not an acceptable binary source for this Samsung tablet.
Reference repositories:
- https://github.com/bthavanish/android_vendor_samsung_gta9p-common/tree/lineage-23.2
- https://github.com/bthavanish/android_vendor_samsung_gta9p/tree/lineage-23.2
- https://github.com/xiaomi-sm6375-devs/android_device_xiaomi_sm6375-common/blob/lineage-23.2/proprietary-files.txt

The publicly available CTTL/FCC EMC report for model SM-X216B, FCC ID ZCASMX216B, dated 2023-08-30, describes the product as a GSM/WCDMA/LTE/5GNR tablet with Bluetooth and WLAN. In its equipment-description checklist, the FM item is not checked. This is a material warning against assuming that a working FM receiver is physically supported. It is not, by itself, conclusive proof that no FM-capable silicon path exists, but it means software-only enablement cannot be promised from the current evidence.

There is also a conflicting software-side clue: the publicly indexed CSC data for an SM-X216B Android 14 firmware build (`X216BXXU6CYC3`, XID region) lists an FM tuning step of 100 kHz and an FM start frequency of 87.5 MHz. These are regional CSC parameters, not proof that the hardware tuner is populated or that the FM HAL can tune; they may be retained generic configuration. The FCC unchecked FM item remains the stronger hardware-capability warning. Android 16 firmware details for `X216BXXSCEZEB` do not independently establish FM support.
Report: https://fccid.io/ZCASMX216B
PDF: https://fccid.io/m/6a6d8939f34313eb613f8ec151df5ec00887f9a17f26ddbce7a34c.pdf

## Safe conclusion
- Confirmed in source: AArch64 FM blobs and QMI dependencies are present; WCN3990/Slimbus declarations and `bt_fm_slim.ko` are present.
- Not confirmed: the missing Bluetooth implementation dependency, whether the present Qualcomm Bluetooth service registers `IFmHci/default` on this build, firmware/calibration pairing, and Android 16 runtime compatibility.
- Do not copy an FM service binary from an unrelated device and do not enable RTC6226 by assumption.
- The next valid engineering step is to identify the exact FM service executable and matching firmware from an SM-X216B firmware/vendor source, then verify its ELF dependencies and init/VINTF integration before any device-side testing.


### Audit correction (2026-12-27)

The workflow run for commit `4124f311` completed successfully after the manifest-regex fix. A subsequent review found that this pass only proved the Bluetooth implementation was named in `proprietary-files.txt`; it did not prove the actual binary had been extracted. The audit now checks both independently and reports a blocker when `vendor/lib64/hw/android.hardware.bluetooth@1.0-impl-qti.so` is absent from the repository. This prevents a manifest-only declaration from being mistaken for a complete dependency. The binary remains absent until a matching SM-X216B Samsung source is available; no other OEM's blob is substituted.


### 6. Kernel-level check of the WCN3990 Slimbus driver (2026-12-27)

The matching GTA9P kernel source was checked directly in `gta9p/android_kernel_tree_samsung_sm6375`, branch `android-14`:
- `drivers/bluetooth/btfm_slim.c`, `btfm_slim.h`, `btfm_slim_slave.c`, and `btfm_slim_codec.c` are present.
- The Makefile builds them as `bt_fm_slim.ko` when `CONFIG_BTFM_SLIM` is enabled.
- `btfm_slim.c` registers a Linux Slimbus driver matching `btfmslim_slave`, creates the `btfmslim-dev` class/character device, and provides an ioctl named `BT_CMD_SLIM_TEST` for Slimbus hardware initialization. Its exported interface is internal kernel C functions for Slimbus read/write/channel setup and codec registration; the inspected file contains no `EXPORT_SYMBOL` declarations.
- The port table includes `BTFM_FM_SLIM_TX` entries named `FM_Tx1` and `FM_Tx2`. These are Slimbus audio ports; they are not an FM frequency-tuning API.
- A repository-wide source-tree search did not find `radio_hci_dev`, `radio_hci_register_dev`, `radio_hci_send_cmd`, `radio_hci_recv_frame`, or a `radio_iris_transport` implementation/module. The GTA9P overlay path inspected also does not declare `compatible = "qcom,iris_fm"`. The tree has `qcom_wcnss_iris.c`, but that filename alone does not establish the legacy FM radio-iris transport.

This narrows the conclusion: the source confirms a WCN3990/Slimbus audio/codec path, but does not expose the RF control transport needed by the Qualcomm FM HIDL implementation. The proprietary `vendor.qti.hardware.fm@1.0-impl.so` and `fm_qsoc_patches` therefore cannot be assumed to work merely because `bt_fm_slim.ko` and the FM blobs are present. The exact matching Samsung Bluetooth/FM implementation and its runtime registration path remain unverified.

No driver, DTS, init, VINTF, or proprietary binary was changed as part of this investigation.

### 6. Kernel-level check of the WCN3990 Slimbus driver (2026-12-27)

The matching GTA9P kernel source was checked directly in `gta9p/android_kernel_tree_samsung_sm6375`, branch `android-14`:
- `drivers/bluetooth/btfm_slim.c`, `btfm_slim.h`, `btfm_slim_slave.c`, and `btfm_slim_codec.c` are present. `drivers/bluetooth/Makefile` combines these files into `bt_fm_slim.ko` under `CONFIG_BTFM_SLIM`.
- The driver matches the Slimbus ID `btfmslim_slave`, which is explicitly declared beneath the Blair `slim@a5c0000/wcn3990` node. It registers an ALSA SoC codec/DAIs and a character device named `/dev/btfmslim` (class `btfmslim-dev`).
- Its ioctl handler recognizes only `BT_CMD_SLIM_TEST`, which calls `btfm_slim_hw_init()`. The code's read/write functions access Slimbus IFD/PGD registers and manage audio channels; the codec DAI table includes FM transmit audio ports. This is a Bluetooth/FM audio and Slimbus-control path, not a radio frequency tuning API.
- The inspected `btfm_slim.c` contains no `EXPORT_SYMBOL` declarations. Its internal C functions are not exported as a general kernel symbol interface for a separate FM HAL.
- The inspected GTA9P kernel tree does not contain a matching `drivers/media/radio/radio-iris.c` implementation, nor a confirmed `radio_iris_transport` implementation. The presence of a UAPI header with Iris command definitions is not the same as a registered Iris transport driver. The GTA9P overlay has no `compatible = "qcom,iris_fm"` node.

This narrows the conclusion: the source confirms a WCN3990/Slimbus audio/codec path, but does not expose the legacy Iris radio-HCI transport expected by old `init.qti.fm.sh` scripts. Therefore `bt_fm_slim.ko` cannot be treated as a substitute for `radio_iris_transport`, and its presence does not prove that the proprietary Qualcomm FM HIDL implementation can tune the radio.

No driver, DTS, init, VINTF, or proprietary binary was changed as part of this investigation.

### 7. ELF dependency check: FM implementation versus Bluetooth service (2026-12-27)

The two AArch64 vendor ELF files in this repository were inspected independently:
- `vendor.qti.hardware.fm@1.0-impl.so` has a `DT_NEEDED` entry for `android.hardware.bluetooth@1.0-impl-qti.so`, in addition to `vendor.qti.hardware.fm@1.0.so` and QMI libraries. The required Bluetooth implementation library is not present in the current GTA9P vendor tree.
- `android.hardware.bluetooth@1.0-service-qti` does **not** list `android.hardware.bluetooth@1.0-impl-qti.so` in its own `DT_NEEDED` entries. It does list `vendor.qti.hardware.fm@1.0.so`; its ELF strings include the IFmHci interface descriptor and messages `Registering FM Service` / `Error while registering FM service`.

This corrects an important distinction: the missing `android.hardware.bluetooth@1.0-impl-qti.so` is a direct dependency of the FM implementation shared object, not a direct dependency of the Bluetooth service executable. The Bluetooth service binary contains static evidence that it has an FM registration path, but that does not prove registration succeeds at runtime. Nor does it prove the missing implementation library can be supplied from a different device. We still need the exact matching SM-X216B library (or authoritative evidence that this build does not require it) and a successful runtime `IFmHci/default` registration before claiming a complete stack.


### 8. The inherited FM init script hard-requires the legacy Iris transport (2026-12-27)

The public GTA9P common-vendor tree contains both `proprietary/vendor/etc/init/init.qti.fm.rc` and `proprietary/vendor/etc/init.qti.fm.sh`.
- The rc defines `service fm_dl /vendor/bin/init.qti.fm.sh` with `class late_start`, `user system`, `group system`, `disabled`, and `oneshot`. The service is not started merely by being declared; some separate init trigger or explicit start is required.
- In `normal` mode, the shell script writes `1` to `/sys/module/radio_iris_transport/parameters/fmsmd_set` and then invokes `/vendor/bin/fm_qsoc_patches 199217 0`. Other modes also invoke the patch utility. The script sets `vendor.hw.fm.init=1` only after the patch utility exits successfully.
- The matching GTA9P kernel source audit did not find a `radio_iris_transport` implementation or module, while it did find the separate WCN3990 `bt_fm_slim` driver. Consequently, the inherited FM init script and the inspected kernel source currently show a transport mismatch. This is stronger evidence than merely noting that a sysfs node was absent at runtime: the expected transport implementation itself has not been located in the matching source tree.
- The same common-vendor tree contains the QTI Bluetooth service rc, but the listed init rc files contain no separate FM service rc. The Bluetooth service executable's FM registration path is documented in section 7; runtime registration still needs proof.

Do not start `fm_dl` manually, create the missing sysfs path, or substitute a guessed transport. First locate the matching Samsung SM-X216B transport source/binary or establish that the shipped FM script is stale and identify the correct WCN3990 FM control interface. No device-side changes are justified by the present evidence.
