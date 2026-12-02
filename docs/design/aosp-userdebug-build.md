# Plan: build `aosp_raven` userdebug (android-14.0.0_r73) and the raviole kernel (DRAFT)

Status: user agreed to the direction on 2026-12-02 (workstation available; set up the kernel build too). Concrete steps still need "ok". Nothing executed. Builds run on a lab workstation, not on the user's PC (AGENTS.md §5).
Labels: [V-src] source/docs, [V-dev] device, [I] inference / to verify.

## 1. Why
- The phone now runs the stock **user** build (`ro.build.type=user`, `ro.debuggable=0`) [V-dev]: no `adb root`, no `su`, no `strace`, no `/proc/cmdline` or dmesg.
- Later work needs to replace the kernel (pKVM EL2 changes, kbase), pvmfw and the AVF APEX. AVF getting_started.md: a custom-built AVF APEX (test-key signed) cannot be installed on a release-key build, so the whole Android must be built from AOSP [V-src].
- An AOSP build signs pvmfw, vbmeta and the virt APEX with keys from the tree, so we control the chain [I].

## 2. Facts for this tag
| Item | Fact | Source |
|---|---|---|
| Tag / build | `android-14.0.0_r73` = `AP2A.240905.003.F1`, Pixel 6 / 6a / 6 Pro | [V-src] build-numbers |
| Release config | `build/release` at r73 has only `build_config/ap2a.scl`, so lunch is likely `aosp_raven-ap2a-userdebug` | [V-src] listing; exact name [I], confirm with `lunch` in the tree |
| lunch format | `lunch product_name-release_config-build_variant` | [V-src] source.android.com/docs/setup/build/building |
| Board check | `device/google/raviole/board-info.txt`: only `require board=oriole\|raven\|slider\|whitefin`; **no bootloader/baseband version** | [V-src] |
| pvmfw | gs101 `BoardConfig-common.mk`: `BOARD_PVMFWIMAGE_PARTITION_SIZE := 0x00100000`; `BOARD_AVB_VBMETA_SYSTEM += pvmfw` unless `PRODUCT_BUILD_PVMFW_IMAGE=false` | [V-src] |
| Kernel | prebuilt: `TARGET_KERNEL_DIR ?= device/google/raviole-kernel` (overridable by `RELEASE_GOOGLE_RAVEN_KERNEL_DIR`); `BOARD_PREBUILT_BOOTIMAGE`, dtb, dtbo, ~250 `.ko` from that dir | [V-src] device-raven.mk, BoardConfig-common.mk |
| Kernel build id | raviole-kernel r73 `boot.img` prebuilt: `build_id: "12076201"`; factory kernel on the phone: `...-ab11920634` | [V-src] prebuilt_info; [V-dev] uname. They differ. |
| Kernel source branches | `kernel/manifest` has `android-gs-raviole-5.10-android14`, `-android14-qpr1/2/3`, `-android15-qpr1` | [V-src]; which one builds 12076201 is not confirmed [I: likely android14-qpr3] |
| Vendor blobs | one tarball `google_devices-raven-ap2a.240905.003.f1-434835cb.tgz`, SHA-256 `5e07b26b…1cd1`; run its self-extracting script at the AOSP root and accept the license | [V-src] drivers page, download page |
| Blob inclusion | `inherit-product-if-exists vendor/google_devices/raven/proprietary/device-vendor.mk` (+ gs101 / raviole variants) | [V-src] device-raven.mk |
| Workstation | >= 400 GB free disk (250 checkout + 150 build), >= 64 GB RAM, x86-64 Linux, Ubuntu 18.04+ | [V-src] requirements page |
| Flash | `fastboot flashall -w`; it checks compatibility with the installed bootloader/radio | [V-src] build/running |

## 3. Proposed steps (each needs "ok")
On the lab workstation:
1. Check resources: `df -h`, `free -g`, `nproc`, distro.
2. `repo init -u https://android.googlesource.com/platform/manifest -b android-14.0.0_r73 --partial-clone --no-use-superproject` then `repo sync -c -j8`.
3. Download the raven vendor tarball (verify SHA-256 `5e07b26b…1cd1`), run the script at the tree root. **The user accepts the license**, not the agent.
4. `source build/envsetup.sh`, `lunch` (list targets, pick the raven userdebug one), `m`, then `m updatepackage` to get an image zip with `android-info.txt` [I: target name to confirm].
5. Check outputs: `android-info.txt`, `pvmfw.img`, `vbmeta*.img`, `boot.img` (from the prebuilt kernel), size of the image zip.

On the user's PC (separate approval; size announced first):
6. Copy the image zip to `E:\pixel\images\aosp-r73\`.
7. Flash: `adb reboot bootloader`, `getvar all`, `fastboot -w update <aosp img zip>` (user runs it). No bootloader/radio flash (board-info has no version requirement). `-w` is needed: release-keys to test-keys, data encrypted with other keys [I].
8. Check: `ro.build.type=userdebug`, `adb root`, `vm info`, pKVM still on (else `fastboot oem pkvm enable`), re-run E1 (protected Microdroid).

## 4. Risks
- Boot loop / soft brick: recoverable in fastboot with the stock factory image kept on `E:` (AGENTS.md §2 rule 7). Bootloader and radio are not touched.
- The AOSP kernel prebuilt (12076201) differs from the factory kernel (11920634). Expected to work since it is the kernel shipped in the r73 tree [I].
- AOSP build lacks some Google proprietary features (apps, maybe camera functions). Not needed here [I].

## 5. Open questions
- ~~Which lab workstation?~~ User has one (2026-12-02); specs to be recorded in stage 0 of `docs/handoff.md`.
- ~~Kernel build at the same time?~~ Yes (user, 2026-12-02), see §6.
- Confirm the lunch target name and whether `m updatepackage` works for this tag.
- Workstation tasks are defined in `docs/handoff.md`.

## 6. Kernel build (same workstation)

### 6.1 Why
- The AOSP build does not compile the kernel; it copies prebuilts from `device/google/raviole-kernel` (§2).
- pKVM EL2 code is part of the GKI kernel image (ACK `arch/arm64/kvm/hyp/`), kbase is a vendor module (`google-modules/gpu`). Both must be rebuilt from source for passthrough work.

### 6.2 Facts
| Item | Fact | Source |
|---|---|---|
| Manifest branch | `android-gs-raviole-5.10-android14-qpr3` (newest android14 5.10 branch). QPR3 = AP2A builds [I, strong; no official build-to-branch map found] | [V-src] kernel/manifest refs |
| Projects | `aosp` (kernel/common), `private/gs-google` (kernel/gs), `private/google-modules/gpu`, `edgetpu/abrolhos`, ..., `prebuilts/boot-artifacts`, clang/gcc prebuilts | [V-src] default.xml |
| Sync | `repo init -u https://android.googlesource.com/kernel/manifest -b <branch>`; `repo sync -c --no-tags` | [V-src] building-pixel-kernels |
| Build | `build_slider.sh` for android14 and earlier. **By default it uses the prebuilt GKI kernel** (`prebuilts/boot-artifacts/kernel/`) and only builds vendor modules; `BUILD_AOSP_KERNEL=1` builds the GKI kernel from local `aosp/` | [V-src] page + build_slider.sh |
| Output | `out/mixed/dist` for 5.10 | [V-src] page table |
| Partitions | boot, dtbo, vendor_boot (or vendor_boot:dlkm), vendor_dlkm | [V-src] page |
| Vendor ramdisk | the kernel repo has a prebuilt vendor ramdisk that "may not match"; before Android 15 QPR2, take `vendor_boot.img` from the matching platform build | [V-src] page |
| Not documented | how to feed the kernel into an AOSP platform build; disk/RAM/time | [V-src] not found |

### 6.3 Proposed approach
- `BUILD_AOSP_KERNEL=1 ./build_slider.sh` (we will modify `aosp/arch/arm64/kvm/hyp`, so the GKI prebuilt cannot be used).
- Feed `out/mixed/dist` into the AOSP build through `TARGET_KERNEL_DIR` / `RELEASE_GOOGLE_RAVEN_KERNEL_DIR` (device-raven.mk) instead of flashing kernel partitions one by one, so boot/vendor_boot/vendor_dlkm/vbmeta are built and signed together [I, to verify: the dist layout must match what device-raven.mk / gs101 BoardConfig expect from `device/google/raviole-kernel`].

### 6.4 Order (each stage boots and is checked before the next)
1. AOSP userdebug + Google prebuilt kernel: boots, `adb root`, pKVM on, E1 passes.
2. AOSP userdebug + our **unmodified** kernel (`BUILD_AOSP_KERNEL=1`): same checks. Proves the toolchain.
3. Start kernel changes (pKVM EL2, kbase).

### 6.5 References
- https://source.android.com/docs/setup/build/building-pixel-kernels
- https://android.googlesource.com/kernel/manifest/+/refs/heads/android-gs-raviole-5.10-android14-qpr3/default.xml
- https://android.googlesource.com/kernel/gs/+/refs/heads/android-gs-raviole-5.10-android14-qpr3/build_slider.sh

## References
- https://source.android.com/docs/setup/build/building (lunch format)
- https://source.android.com/docs/setup/build/running (flashall, unlock)
- https://source.android.com/docs/setup/start/requirements
- https://source.android.com/docs/setup/download (repo init/sync, proprietary binaries)
- https://android.googlesource.com/platform/build/release/+/refs/tags/android-14.0.0_r73/build_config/
- https://android.googlesource.com/device/google/raviole/+/refs/tags/android-14.0.0_r73 (board-info.txt, device-raven.mk)
- https://android.googlesource.com/device/google/gs101/+/refs/tags/android-14.0.0_r73/BoardConfig-common.mk , device.mk
- https://android.googlesource.com/device/google/raviole-kernel/+/refs/tags/android-14.0.0_r73/.prebuilt_info/kernel-and-modules/prebuilt_info_boot_img.asciipb
- https://android.googlesource.com/kernel/manifest/+refs
- https://developers.google.com/android/drivers
- AVF getting_started.md (main): https://android.googlesource.com/platform/packages/modules/Virtualization/+/refs/heads/main/docs/getting_started.md

## Update log
- 2026-12-02 20:50 CST (commit `5fcd410` + uncommitted): first draft.
- 2026-12-02 21:10 CST (commit `5fcd410` + uncommitted): add §6 kernel build; user agreed to direction.
