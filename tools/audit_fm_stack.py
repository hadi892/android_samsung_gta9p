#!/usr/bin/env python3
"""Read-only Qualcomm FM stack audit for Samsung Galaxy Tab A9+ 5G."""
from __future__ import annotations
import argparse, re, subprocess, sys, xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "vendor/samsung/sm6375-common/proprietary/vendor"
DEVICE = ROOT / "device/samsung/sm6375-common"
KERNEL = ROOT / "kernel/samsung/sm6375"
ROWS = []

def add(status, item, detail):
    ROWS.append((status, item, detail))
    print(f"[{status}] {item}: {detail}")

def run(args):
    p = subprocess.run(args, text=True, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, check=False)
    return p.stdout if p.returncode == 0 else ""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", default="fm-audit.md")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    expected = [
      "bin/fm_qsoc_patches", "bin/fmconfig", "bin/fmfactorytest",
      "bin/fmfactorytestserver", "etc/init.qti.fm.sh",
      "etc/init/init.qti.fm.rc", "lib64/ftm_fm_lib.so",
      "lib64/hw/vendor.qti.hardware.fm@1.0-impl.so",
      "lib64/vendor.qti.hardware.fm@1.0.so"
    ]
    present = {}
    for rel in expected:
        p = VENDOR / rel
        if p.is_file():
            present[rel] = p
            add("FOUND", rel, f"{p.stat().st_size} bytes")
        else:
            add("BLOCKER", rel, "missing from repository")

    for rel in ("bin/fm_qsoc_patches", "lib64/ftm_fm_lib.so",
                "lib64/hw/vendor.qti.hardware.fm@1.0-impl.so",
                "lib64/vendor.qti.hardware.fm@1.0.so"):
        p = present.get(rel)
        if not p:
            continue
        hdr = run(["readelf", "-h", str(p)])
        machine = re.search(r"Machine:\s*(.+)", hdr)
        if machine and "AArch64" in machine.group(1):
            add("PASS", rel + " ABI", "ELF AArch64")
        else:
            add("BLOCKER", rel + " ABI",
                machine.group(1).strip() if machine else "ELF header unreadable")
        dyn = run(["readelf", "-d", str(p)])
        for lib in re.findall(r"Shared library: \[(.*?)\]", dyn):
            found = list(ROOT.glob("vendor/samsung/**/proprietary/vendor/lib64/" + lib))
            found += list(ROOT.glob("vendor/samsung/**/proprietary/system_ext/lib64/" + lib))
            if found:
                add("PASS", rel + " -> " + lib, "dependency blob exists in repository")
            elif lib in {"libc.so","libm.so","libdl.so","liblog.so","libcutils.so",
                         "libbase.so","libutils.so","libbinder.so","libhidlbase.so",
                         "libhidltransport.so","libhardware.so","libc++.so"}:
                add("PLATFORM", rel + " -> " + lib,
                    "platform dependency; target linker namespace/version still unverified")
            else:
                add("UNVERIFIED", rel + " -> " + lib,
                    "dependency not found in repository; compare with exact target vendor image")

    rc, sh = present.get("etc/init/init.qti.fm.rc"), present.get("etc/init.qti.fm.sh")
    if rc and sh:
        rt, st = rc.read_text(errors="replace"), sh.read_text(errors="replace")
        add("PASS" if "/vendor/bin/init.qti.fm.sh" in rt else "BLOCKER",
            "FM init linkage", "rc references shell script" if "/vendor/bin/init.qti.fm.sh" in rt else "expected script path absent")
        add("PASS" if "fm_qsoc_patches" in st and "vendor.hw.fm.mode" in st else "BLOCKER",
            "FM shell logic", "Qualcomm patch utility and mode property found" if "fm_qsoc_patches" in st and "vendor.hw.fm.mode" in st else "expected call/property absent")
        if "radio_iris_transport" in st:
            add("UNVERIFIED", "kernel transport", "script expects /sys/module/radio_iris_transport/parameters/fmsmd_set; this must exist on the target kernel")
        # The Qualcomm init fragment declares fm_dl as disabled/oneshot.
        # A declaration alone does not start it; locate an explicit start trigger.
        init_rc_files = list(ROOT.rglob("*.rc"))
        starters = []
        for init_file in init_rc_files:
            try:
                if re.search(r"(?m)^\s*start\s+fm_dl\s*$", init_file.read_text(errors="replace")):
                    starters.append(str(init_file.relative_to(ROOT)))
            except OSError:
                pass
        add("PASS" if starters else "UNVERIFIED", "FM init start trigger",
            ", ".join(starters) if starters else
            "fm_dl is disabled/oneshot and no direct start directive was found in init rc files; a ctl.start/property caller may exist outside these files")

    manifest = DEVICE / "configs/manifest.xml"
    try:
        root = ET.parse(manifest).getroot()
        declared = any(h.findtext("name") == "vendor.qti.hardware.fm" and
                       "@1.0::IFmHci/default" in [f.text for f in h.findall("fqname")]
                       for h in root.findall("hal"))
        add("PASS" if declared else "BLOCKER", "VINTF IFmHci/default",
            "declared" if declared else "missing from manifest")
    except Exception as exc:
        add("BLOCKER", "VINTF manifest", str(exc))

    # Qualcomm commonly registers IFmHci from its Bluetooth HIDL service;
    # do not require a fictitious standalone vendor.qti FM service binary.
    bt_props = DEVICE/"proprietary-files.txt"
    bt_props_text = bt_props.read_text(errors="replace") if bt_props.is_file() else ""
    bt_impl_rel = "vendor/lib64/hw/android.hardware.bluetooth@1.0-impl-qti.so"
    bt_impl_listed = bool(re.search(r"(?m)^\s*" + re.escape(bt_impl_rel) + r"\s*$", bt_props_text))
    add("PASS" if bt_impl_listed else "BLOCKER", "FM Bluetooth dependency extraction manifest",
        bt_impl_rel + " is declared for extraction from the matching SM-X216B vendor source"
        if bt_impl_listed else bt_impl_rel + " is absent from device/samsung/sm6375-common/proprietary-files.txt")
    # A manifest entry is only an extraction instruction. It is not the blob.
    bt_impl_blob = VENDOR/"lib64/hw/android.hardware.bluetooth@1.0-impl-qti.so"
    add("FOUND" if bt_impl_blob.is_file() else "BLOCKER",
        "FM Bluetooth dependency blob",
        f"{bt_impl_blob.stat().st_size} bytes present" if bt_impl_blob.is_file()
        else "listed for extraction, but the actual proprietary binary is absent from the vendor tree")

    bt_service = VENDOR/"bin/hw/android.hardware.bluetooth@1.0-service-qti"
    bt_service_rc = VENDOR/"etc/init/android.hardware.bluetooth@1.0-service-qti.rc"
    if bt_service.is_file() and bt_service_rc.is_file():
        add("FOUND", "Qualcomm Bluetooth/FM service host",
            "android.hardware.bluetooth@1.0-service-qti and its init rc exist; verify IFmHci registration in this exact binary/runtime")
    elif bt_service.is_file():
        add("UNVERIFIED", "Qualcomm Bluetooth/FM service host",
            "Bluetooth QTI service binary exists but its init rc is missing")
    else:
        add("BLOCKER", "Qualcomm Bluetooth/FM service host",
            "android.hardware.bluetooth@1.0-service-qti not found; Qualcomm FM IFmHci registration may be unavailable")

    module_hits = []
    for base in (KERNEL, ROOT/"device/samsung/gta9p/prebuilt/modules",
                 ROOT/"device/samsung/sm6375-common/prebuilt/modules"):
        if base.exists():
            for name in ("radio_iris_transport.ko", "bt_fm_slim.ko"):
                module_hits.extend(base.rglob(name))
    modules_load = ROOT/"device/samsung/gta9p/modules.load"
    load_text = modules_load.read_text(errors="replace") if modules_load.is_file() else ""
    bt_fm_listed = bool(re.search(r"(?m)^\s*bt_fm_slim\.ko\s*$", load_text))
    iris_listed = bool(re.search(r"(?m)^\s*radio_iris_transport\.ko\s*$", load_text))
    add("FOUND" if bt_fm_listed else "UNVERIFIED", "bt_fm_slim module list",
        "bt_fm_slim.ko is listed in device/samsung/gta9p/modules.load; this is evidence of a Slimbus FM transport component, not proof the tuner is operational"
        if bt_fm_listed else "bt_fm_slim.ko is not listed in modules.load")
    if iris_listed or any(p.name == "radio_iris_transport.ko" for p in module_hits):
        add("FOUND", "radio_iris_transport module",
            "module file or modules.load entry found; verify it is the correct driver for this board")
    else:
        add("WARNING" if bt_fm_listed else "UNVERIFIED", "legacy radio_iris_transport path",
            "init.qti.fm.sh writes /sys/module/radio_iris_transport/parameters/fmsmd_set, but this repository does not show that module; do not assume this legacy Iris path matches the board's Slimbus FM route")

    board = DEVICE/"BoardConfigCommon.mk"
    if board.is_file() and "PRODUCT_TARGET_VNDK_VERSION := 35" in board.read_text(errors="replace"):
        add("WARNING", "platform baseline",
            "VNDK 35 is selected; this does not establish Android 16/API 36 vendor compatibility")
    props = DEVICE/"proprietary-files.txt"
    if props.is_file() and "gta9pxxx-user 14" in props.read_text(errors="replace"):
        add("WARNING", "blob provenance",
            "common proprietary list identifies Android 14 source blobs; Android 16 compatibility remains unverified")

    blockers = sum(s == "BLOCKER" for s,_,_ in ROWS)
    unknown = sum(s == "UNVERIFIED" for s,_,_ in ROWS)
    warnings = sum(s == "WARNING" for s,_,_ in ROWS)
    lines = ["# GTA9P FM stack audit", "",
      "Read-only static audit. Static checks do not prove tuner presence or real FM reception.", "",
      f"- Blockers: **{blockers}**", f"- Unverified: **{unknown}**",
      f"- Warnings: **{warnings}**", "",
      "| Status | Item | Finding |", "|---|---|---|"]
    for status,item,detail in ROWS:
        lines.append(f"| {status} | {item} | {detail.replace('|','/')} |")
    lines += ["", "## Safety", "",
      "No tablet is modified, no partition is flashed, and no proprietary executable is run. Do not substitute another device's FM service binary. A VINTF entry only advertises the interface; the matching service process and kernel transport are still required.", ""]
    (ROOT/args.report).write_text("\n".join(lines), encoding="utf-8")
    print(f"Summary: {blockers} blocker(s), {unknown} unverified item(s), {warnings} warning(s).")
    return 1 if args.strict and blockers else 0

if __name__ == "__main__":
    sys.exit(main())
