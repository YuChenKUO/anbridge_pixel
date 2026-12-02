# Plan: flash a full Android 14 raven factory image (DONE)

Status: executed 2026-11-29 (steps 1-5) and 2026-12-02 (step 6 + `fastboot oem pkvm enable`). Outcome and raw outputs: `docs/device/flash-log.md`. Protected VM check: `docs/experiments/avf-experiments.md` (E1v2).

## 1. Why
- The phone runs a mixed build: custom Android 14 GSI system + stock Android 13 vendor/kernel/pvmfw (`device-state-log.md`, 2026-11-28 22:30).
- Protected Microdroid fails inside the U-Boot based Android 13 pvmfw; the same VM boots non-protected (`docs/experiments/avf-experiments.md`, E1/E1b). Google: the Rust pvmfw "released in Android 14" replaced the U-Boot one (https://security.googleblog.com/2023/10/bare-metal-rust-in-android.html).
- A matching factory image is also the known-good baseline AGENTS.md §2.5 requires before any later custom flash.

## 2. Target build (to confirm)
- Candidate: **AP2A.240905.003.F1** (September 2024, Android 14) for Pixel 6 Pro, per 9to5Google and Droid Life September 2024 update lists. Whether it is the last Android 14 build for raven is **not verified**.
- Driver binaries page (https://developers.google.com/android/drivers, copied by the user 2026-11-29): Android 14 raven builds from UP1A.231005.007 to **AP2A.240905.003.F1** (last in the list). It also lists UQ1A.240205.002, the same build ID as the current GSI system. This page has vendor binaries for AOSP builds, not factory images.
- The official list, URL and SHA-256 are on https://developers.google.com/android/images#raven. The page requires accepting Google's terms, so **the user opens it in a browser** and copies the raven Android 14 rows (build, date, link, SHA-256).
- Also record the stock Android 13 `TQ1A.230205.002` raven entry (current vendor build) as reference.
- **Consistency check (2026-11-29, done):** the same build must exist in all three places, because a later `aosp_raven-userdebug` reuses the bootloader/radio flashed now and its `android-info.txt` requires a specific bootloader version (user note).
  1. Factory image page: `14.0.0 (AP2A.240905.003.F1, Sep 2024)`, https://dl.google.com/dl/android/aosp/raven-ap2a.240905.003.f1-factory-c3298655.zip , SHA-256 `c329865565a3ebf04b17a8005e388da7e237a79644b86fba4451bd7cdbd8966e` (user-provided).
  2. Build numbers (https://source.android.com/docs/setup/reference/build-numbers): `AP2A.240905.003.F1 | android-14.0.0_r73 | Android14 | Pixel 6, Pixel 6a, Pixel 6 Pro | 2024-09-05`. (Base `AP2A.240905.003` = r67 is for Pixel 7/8/Fold/Tablet, not Pixel 6.)
  3. Driver binaries page: raven `AP2A.240905.003.F1` vendor image, SHA-256 `5e07b26b5168a9144439b9f9a22036faf7e20df17a27d3ee6049ede854bf1cd1` (user-provided).
  - Tag `android-14.0.0_r73` exists in platform/manifest, device/google/raviole, device/google/gs101, packages/modules/Virtualization (HTTP 200), and the r73 manifest includes device/google/raviole, raviole-kernel, gs101, gs101-sepolicy.
  - Current GSI system build UQ1A.240205.002 = android-14.0.0_r22.
- Reason to prefer an Android 14 build that has AOSP source tags and vendor binaries: a later `aosp_raven-userdebug` build must match it [I, to verify on source.android.com build numbers + developers.google.com/android/drivers].

## 3. Known facts and risks
| Item | Fact / risk | Source |
|---|---|---|
| Bootloader anti-rollback | Android 13 bumped it for Pixel 6 (cannot go back to Android 12). May 2025 (Android 15) bumps it again ("you won't be able to flash and boot older Android 15 builds"). No evidence of a bump inside Android 14. | developers.google.com/android/images (May 2025 section); https://9to5google.com/2022/08/19/android-13-flashing-pixel-6/ |
| Downgrade failure mode | Flashing a bootloader with a lower rollback counter fails ("invalid rollback counter"). The inactive slot may keep an older bootloader. If the device falls back to it after a failed flash, it may not boot. | 9to5google 2022; https://discuss.grapheneos.org/d/9372-unable-to-revert-back-to-google-factory-image-on-pixel-pro-6-raven |
| Hard rule | Flashing `bootloader` / `radio` needs explicit approval **after** `fastboot getvar all` (AGENTS.md §2.2). flash-all flashes both. | AGENTS.md |
| Never relock | Google's page says relock after flashing; **we must not** (AGENTS.md §2.1). | AGENTS.md |
| Data wipe | flash-all uses `-w` and erases userdata. The phone has no third-party apps and `/data` is 2% used. | device-state-log.md |
| pKVM | "AVF is shipped in Pixel 6 and 6 Pro, but isn't enabled by default": `fastboot oem pkvm enable` on Android 14. Whether the current enable survives a reflash is unknown, so we check after boot. | AVF docs/getting_started.md (main) |
| pvmfw | gs101 BoardConfig builds pvmfw (`BOARD_AVB_VBMETA_SYSTEM += pvmfw`, `BOARD_PVMFWIMAGE_PARTITION_SIZE := 0x00100000`, AOSP main). Whether the factory zip contains `pvmfw.img` is checked with `unzip -l` before flashing (no extraction). | device/google/gs101 BoardConfig-common.mk |
| User build | Factory images are `user` builds: no `su`, no `adb root`. Custom VM configs are documented for "a rooted AVF-enabled device" (custom_vm.md), and custom pvmfw via `setprop hypervisor.pvmfw.path` needs `adb root` (getting_started, Dec 2022). Research work later needs our own userdebug build on top of this baseline [I]. | AVF docs |
| Windows fastboot | fastboot mode may need the Google USB Driver (install needs user ok). | — |

## 4. Host disk (checked 2026-11-28)
- C: 25 GB free (88% used). The WSL disk `ext4.vhdx` (~40 GB) also lives on C:, so **do not store images in WSL or on C:**.
- D: 219 GB free, E: 417 GB free. Proposed location: `E:\pixel\images\` (`/mnt/e/pixel/images`).
- Expected download: one factory zip, ~2-3 GB [I, size to confirm from Google's page].

## 4a. Downloaded image (2026-11-29 00:51 CST)
- `E:\pixel\images\raven-ap2a.240905.003.f1-factory-c3298655.zip`, 2,742,161,514 bytes, SHA-256 `c329865565a3ebf04b17a8005e388da7e237a79644b86fba4451bd7cdbd8966e` = value on Google's page.
- Listed without extraction (`python3 -I inspect_factory_zip.py`):
  - outer: `bootloader-raven-slider-14.5-12088207.img` (14 MB), `radio-raven-g5123b-135085-240517-b-11857288.img` (98 MB), `image-raven-ap2a.240905.003.f1.zip` (2.7 GB), `flash-all.sh/.bat`, `flash-base.sh`, `*.ec.bin`.
  - inner: boot, vendor_boot, dtbo, **pvmfw.img (1 MiB)**, vbmeta, vbmeta_system, vbmeta_vendor, super_empty, system, system_ext, product, vendor, vendor_dlkm, system_other, plus firmware images (abl, bl1, bl2, bl31, gsa, ldfw, modem, pbl, tzsw).
  - `android-info.txt`: `require version-baseband=g5123b-135085-240517-B-11857288`, `require board=slider|whitefin|oriole|raven`, `require version-bootloader=slider-14.5-12088207`.
  - `flash-all.bat`: `fastboot flash bootloader ...` -> `reboot-bootloader` -> `fastboot flash radio ...` -> `reboot-bootloader` -> `fastboot -w update image-...zip`.
  - `fastboot-info.txt` (what `update` does): flash boot, dtbo, pvmfw, vendor_boot, vbmeta (`--apply-vbmeta`), vbmeta_system, vbmeta_vendor; `reboot fastboot`; `update-super`; flash system, system_ext, product, vendor, vendor_dlkm; `flash --slot-other system system_other.img`; with `-w`: erase userdata, metadata.
- Bootloader comparison: current `slider-1.2-9152140` (getprop) vs image `slider-14.5-12088207`. Build number 12088207 > 9152140, so this is an upgrade. To be confirmed with `fastboot getvar all`.
- Slot note: `flash bootloader` and `update` write the **current slot only** (except system_other). The other slot keeps the old Android 13 bootloader. Google's anti-rollback warnings describe bricking when the device falls back to an inactive slot with an older bootloader. After the first good boot, plan to bring the other slot to the same bootloader/radio (needs ok).

## 4b. Gate before running the flash script (user rule, 2026-11-29)
- `flash-all.bat` / `flash-all.sh` always flash bootloader and radio and wipe data (`-w`). Do not run it blindly.
- If `fastboot getvar all` shows an Android 13 bootloader (expected: `slider-1.2-9152140`), flashing the 2024-09 Android 14 image is an upgrade: proceed.
- If the current bootloader is **newer** than the one in the image (the previous user may have upgraded it separately): **stop and discuss; do not run the script.**

## 4c. What "no root on the stock user build" blocks (checked in Android 14 source)
- Still works as adb shell (no root): Shell holds `MANAGE_VIRTUAL_MACHINE`, `USE_CUSTOM_VIRTUAL_MACHINE`, `DEBUG_VIRTUAL_MACHINE` (frameworks/base android14-release `packages/Shell/AndroidManifest.xml` lines 695-697). virtmgr only requires `USE_CUSTOM_VIRTUAL_MACHINE` for raw configs (`virtualizationmanager/src/aidl.rs`, `is_custom` -> `check_use_custom_virtual_machine()`), and accepts files labeled `shell_data_file` (`/data/local/tmp`). So `vm run config.json` and `vm run-microdroid --protected` work without root [V-src].
- Third-party apps: `MANAGE_VIRTUAL_MACHINE` is `signature|privileged|development` and `USE_CUSTOM_VIRTUAL_MACHINE` is `signature|development` (Virtualization `javalib/AndroidManifest.xml`). Development permissions can be granted with `pm grant` [I].
- Blocked: `su` diagnostics (dmesg, kallsyms, device tree, device sysfs); `adb root` / remount; `setprop hypervisor.pvmfw.path` (custom pvmfw); `insmod`; replacing the `com.android.virt` APEX (needs a key we don't have on a Google-signed build [I]).
- Not about root: stock pvmfw only boots images signed by Google/vendor ("apps running pVMs can't bundle their own kernels", source.android.com virtualization/security). A custom guest kernel as a *protected* VM needs our own pvmfw in any case.
- Plan: the stock build is a short baseline (firmware + E1 check). Research work moves to our own `aosp_raven-userdebug` for the same build (AP2A.240905.003.F1, vendor binaries from developers.google.com/android/drivers), with our own keys for platform apps, APEX and pvmfw [I, to plan].

## 5. Procedure (each write step needs "ok")
1. Read-only: user gives the build row + SHA-256; download the zip to `E:\pixel\images\`; verify `sha256sum`; `unzip -l` to list contents and read `android-info.txt` (require bootloader/baseband versions).
2. Ask: `adb reboot bootloader`. Read-only: `fastboot getvar all` (save to device-state-log.md); compare the current bootloader `slider-1.2-9152140` and anti-rollback info with the target bootloader version.
3. If `fastboot devices` sees nothing: ask to install the Google USB Driver.
4. Ask: flash with the factory script. Prefer Google's instructions for Pixel 6 (bootloader to both slots if the page says so). No `flashing lock`. Log to `flash-log.md`.
5. First boot; check: `getprop ro.build.fingerprint`, `ro.boot.hypervisor.*`, `vm info`, pvmfw strings.
6. If pKVM is off: ask: `fastboot oem pkvm enable`.
7. Re-run E1 (protected Microdroid) to confirm pVMs work.

### 5a. Final step list (2026-11-29, user ok for 1-5; step 6 proposed by the user)
Run in `E:\pixel\images\raven-ap2a.240905.003.f1\` (fastboot.exe needs relative Windows paths). Stop on any failed check.
1. `fastboot flash bootloader bootloader-raven-slider-14.5-12088207.img` (slot b)
2. `fastboot reboot-bootloader`; check `version-bootloader = slider-14.5-12088207`
3. `fastboot flash radio radio-raven-g5123b-135085-240517-b-11857288.img` (slot b)
4. `fastboot reboot-bootloader`; check `version-baseband = g5123b-135085-240517-B-11857288`
5. `fastboot -w update image-raven-ap2a.240905.003.f1.zip` (wipes userdata; reboots)
6. After slot b boots fine: `adb reboot bootloader`; `getvar current-slot` (= b);
   `fastboot --slot=other flash bootloader <bootloader.img>`; `fastboot --slot=other flash radio <radio.img>`;
   `getvar current-slot` (= b, no `--set-active`); `fastboot reboot`.
   - Why: slot a bootloader version is unknown (getvar shows only the current slot). Google (May 2025 section of the factory images page):
     "flash the bootloader partition to the inactive slot"; its concrete method is to sideload the full OTA so "both slots have a bootable image".
   - Why fastboot instead of OTA sideload: device reports `has-slot:bootloader:yes`, `has-slot:radio:yes`; fastboot 37.0.3 help: `--slot ... 'other' for non-current slot`.
     A full OTA writes the inactive slot and switches to it [I, A/B design], needs a ~GB OTA download, and conflicts with the no-OTA rule; fastboot does not change the active slot.
   - Not covered: slot a `pvmfw_a` (still U-Boot pvmfw) and slot a system (only `system_other`); slot a stays non-bootable for Android, falls back to fastboot.

## 6. Recovery
- If flashing fails midway while the bootloader still works: re-run the same factory image flash.
- If the device boots to fastboot only: `fastboot --set-active=<other slot>` (ask) or reflash the factory image.
- Keep the same factory zip on E: until the device is confirmed good.

## 7. Open questions
- Exact last Android 14 build for raven, its bootloader version, and whether it bumps anti-rollback versus `slider-1.2-9152140`.
- Whether pKVM stays enabled after flash-all.
- Which later userdebug path to take (own AOSP `aosp_raven-userdebug` on the same build).

## References
- https://developers.google.com/android/images (raven table; May 2025 anti-rollback note)
- https://9to5google.com/?p=638017 , https://www.droid-life.com/2024/09/03/september-2024-android-update-pixel-download/ (AP2A.240905.003.F1)
- https://android.googlesource.com/platform/packages/modules/Virtualization/+/refs/heads/main/docs/getting_started.md ; .../+/10c4767b/docs/getting_started/index.md
- https://android.googlesource.com/device/google/gs101/+/refs/heads/main/BoardConfig-common.mk
- https://security.googleblog.com/2023/10/bare-metal-rust-in-android.html
