# AVF / pVM experiments log

All AVF / VM experiments on the Pixel 6 Pro are appended here, newest last.
Entry header: local time (timezone) and repo commit at the time.

---

## 2026-11-28 23:38 CST: E3 — can the Android Mali userspace load in Microdroid?

- Repo commit: `5fcd410` (+ uncommitted changes)
- Goal: check whether the host's Mali blobs (bionic) have dependencies available in Microdroid.
- Method (read-only, nothing copied to the PC):
  ```bash
  adb shell su 0 readelf -d /vendor/lib64/libOpenCL.so            # and libOpenCL-pixel.so, egl/libGLES_mali.so
  adb shell su 0 "grep -a -c -F '<lib>.so' /apex/com.android.virt/etc/fs/microdroid_super.img"
  ```
- Result:
  - `libOpenCL.so` NEEDED: `libGLES_mali.so`, libc++, libc, libm, libdl (RUNPATH `$ORIGIN/egl`). It is a thin wrapper.
  - `libGLES_mali.so` NEEDED: libnativewindow, libutils, libcutils, liblog, libdmabufheap, libbase, libz,
    android.hardware.graphics.mapper@4.0, libdrm, libgralloctypes, libhidlbase, libhardware, libc++, libc, libm, libdl.
    It references `/dev/mali`.
  - Name occurrences in `microdroid_super.img`: **0 for `libdmabufheap.so`, `android.hardware.graphics.mapper@4.0.so`,
    `libdrm.so`, `libgralloctypes.so`, `libhardware.so`**; others > 0 (libnativewindow 1, libhidlbase 4, ...).
    Crude string search; >0 does not prove the file exists.
- Conclusion: stock Microdroid cannot load `libGLES_mali.so`. Missing libs could perhaps be added via a Microdroid vendor image,
  but gralloc mapper may need a HAL service at runtime, and Microdroid has no HALs [I].

## 2026-11-28 23:40 CST: E1 — protected Microdroid with the built-in empty payload

- Repo commit: `5fcd410` (+ uncommitted changes)
- Command (shell user, no root):
  ```bash
  adb shell mkdir -p /data/local/tmp/e1
  adb shell /apex/com.android.virt/bin/vm run-microdroid --protected --work-dir /data/local/tmp/e1 \
      --console /data/local/tmp/e1/console.txt --log /data/local/tmp/e1/log.txt --name e1
  ```
- Result: **failed**. VM created (CID 2048, crosvm `--protected-vm`). virtmgr: "Microdroid(5387) failed to start payload within 30 secs timeout. Shutting down."; crosvm killed with SIGKILL.
  Console contains only:
  ```
  U-Boot 2022.01-15079-g832bb389d8 (May 16 2022 - 06:51:05 +0000)

  DRAM:  128 MiB
  ```
- Follow-up check (read-only): both `pvmfw_a` and `pvmfw_b` contain the same string `U-Boot 2022.01-15079-g832bb389d8 (May 16 2022 ...)`,
  plus `pvmfw boot failed:`, so the pvmfw partitions hold the U-Boot based pvmfw.
- Reference: Google rewrote pvmfw in Rust, "released in Android 14", replacing the U-Boot based one
  (https://security.googleblog.com/2023/10/bare-metal-rust-in-android.html).
- Files left on the phone: `/data/local/tmp/e1/` (~470 KB), `/data/local/tmp/microdroid/1BxWEvK52Ns0RhaHg/` (empty). Kept on purpose.

## 2026-11-28 23:45 CST: E1b — same VM, non-protected

- Repo commit: `5fcd410` (+ uncommitted changes)
- Command: same as E1 without `--protected`, work dir `/data/local/tmp/e1b`, name `e1b`.
- Result: **boots**. Host output: `payload started`, `payload is ready`. Console: `microdroid_manager: boot completed, time to run payload`,
  `vm_payload: Notified host payload ready successfully`. The VM ran until the 180 s local `timeout` closed the adb session; `vm list` afterwards: `Running VMs: []`.
- Files left on the phone: `/data/local/tmp/e1b/`, `/data/local/tmp/microdroid/ORb7LCVDPrxMSn2CC/`. Kept on purpose.

## Conclusion of E1 + E1b
- Microdroid (Android 14 virt APEX, kernel 6.1) works as a non-protected VM.
- Protected boot stops inside pvmfw. The pvmfw on the phone is the U-Boot based one from the Android 13 vendor side, while the system/virt APEX is Android 14, which shipped with the Rust pvmfw.
  The mismatch is the most likely cause [I, strong: only pvmfw differs between E1 and E1b].
- Consequence: protected VMs need a pvmfw that matches the Android 14 AVF, which means flashing at least `pvmfw` (discussion needed, AGENTS.md §2).

## 2026-12-02 20:15 CST: E1v2 — protected Microdroid after flashing AP2A.240905.003.F1 + `oem pkvm enable`

- Repo commit: `5fcd410` (+ uncommitted changes)
- Device: stock `AP2A.240905.003.F1` user build, slot b, new `pvmfw_b` from the factory image, pKVM on (`kvm.arm-protected`). See `docs/device/flash-log.md`.
- Command (shell user, no root; user ok), same as E1:
  ```bash
  adb shell mkdir -p /data/local/tmp/e1v2
  timeout 150 adb shell /apex/com.android.virt/bin/vm run-microdroid --protected --work-dir /data/local/tmp/e1v2 \
      --console /data/local/tmp/e1v2/console.txt --log /data/local/tmp/e1v2/log.txt --name e1v2
  ```
- Result: **boots**. virtmgr: `Protected virtual machine "e1v2" (owner: shell, cid: 2048) created` -> `started payload` -> `reported payload is ready` (~1.2 s after start).
  The VM ran until the local 150 s `timeout` killed the adb session; crosvm then got SIGKILL (expected). `vm list` afterwards: `Running VMs: []`.
- Console starts with the Rust pvmfw (replaces the U-Boot banner seen in E1):
  ```
  [INFO] pvmfw config version: 1.0
  [INFO] pVM firmware
  avb_slot_verify.c:443: ERROR: initrd_normal: Hash of data does not match digest in descriptor.
  [INFO] Successfully verified a debuggable payload.
  [INFO] Please disregard any previous libavb ERROR about initrd_normal.
  [INFO] No debug policy found.
  [INFO] Starting payload...
  [INFO] Expecting a bug making MMIO_GUARD_UNMAP return NOT_SUPPORTED on success
  ```
  (The initrd_normal error is expected: `run-microdroid` used `microdroid_initrd_debuggable.img`, and pvmfw says to disregard it.)
- Guest log: `microdroid_manager: boot completed, time to run payload`, `executing main task ... "MicrodroidEmptyPayloadJniLib.so"`, `vm_payload: Notified host payload ready successfully`, `adbd listening on vsock:5555`.
- crosvm args (from virtmgr): `--protected-vm --swiotlb 14 --mem 256 --cpus 1 --initrd microdroid_initrd_debuggable.img ... microdroid_kernel`.
- Side note: the phone clock reads 2024-08-19 (no network time after the wipe), so on-device timestamps are not real time.
- Files left on the phone: `/data/local/tmp/e1v2/` (~490 KB). Kept on purpose.

### Conclusion of E1v2
- The E1 failure was the pvmfw mismatch: with the Android 14 Rust pvmfw from the matching factory image, protected Microdroid boots and runs its payload on this phone.
- Protected VMs work on the stock user build as the `shell` user, without root.

## 2026-12-02 20:30 CST: E3b — symbol-level dependency analysis of `libGLES_mali.so` (AP2A.240905.003.F1)

- Repo commit: `5fcd410` (+ uncommitted changes)
- Goal: E3 found libs missing in Microdroid. Check which symbols the Mali blob really uses from them, and which code calls the service-dependent ones.
- Method: `adb pull` of `/vendor/lib64/egl/libGLES_mali.so` (45,311,392 B, SHA-256 `d86eef0e2e99b5b8f9c5fce88bee9c211a8e5a6f1c660491bcfaca6dbf6be636`) and its NEEDED libs (each < 1 MB)
  to the session scratchpad (not in the repo). Host `nm -D`, `readelf -d`, `c++filt`; call sites with `scripts/find_plt_callers.py` (decodes AArch64 BL/B to PLT; the host objdump is x86-only).
  ```bash
  readelf -d libGLES_mali.so | grep NEEDED
  nm -D --undefined-only libGLES_mali.so | awk '{print $NF}' | sed 's/@.*//' | sort -u > undef.txt
  nm -D --defined-only <dep>.so | awk '{print $NF}' | sed 's/@.*//' | sort -u > def.txt; comm -12 undef.txt def.txt
  python3 -I scripts/find_plt_callers.py libGLES_mali.so 'IMapper10getService|AServiceManager_checkService|DmabufHeapAlloc|CreateDmabufHeapBufferAllocator|AHardwareBuffer_allocate|^dlopen$'
  ```
- NEEDED on this build (19). New compared with E3 (old vendor): `android.hardware.graphics.allocator-V2-ndk.so`, `libbinder_ndk.so`, `android.hardware.graphics.common-V5-ndk.so`.
- Symbols used per dependency (512 undefined symbols in total; the remaining 447 are libc/libm/libdl/libc++):

  | Dependency | # used | Symbols |
  |---|---|---|
  | libdmabufheap.so | 2 | `CreateDmabufHeapBufferAllocator`, `DmabufHeapAlloc` |
  | android.hardware.graphics.mapper@4.0.so | 1 | `IMapper::getService(const std::string&, bool)` (HIDL service lookup) |
  | libgralloctypes.so | 11 | `gralloc4::decode{Crop,Usage,Width,Height,Dataspace,LayerCount,PlaneLayouts,AllocationSize,PixelFormatFourCC,PixelFormatModifier}`, `encodeDataspace` (metadata codecs, pure functions) |
  | libdrm.so | 0 | (NEEDED only) |
  | libhardware.so | 0 | (NEEDED only) |
  | android.hardware.graphics.allocator-V2-ndk.so | 1 | `IAllocator::descriptor` (AIDL service name) |
  | android.hardware.graphics.common-V5-ndk.so | 0 | (NEEDED only) |
  | libbinder_ndk.so | 1 | `AServiceManager_checkService` |
  | libnativewindow.so | 23 | `AHardwareBuffer_{acquire,allocate,describe,getId,getNativeHandle,release}`, 17 `ANativeWindow_*` |
  | libhidlbase.so | 5 | `hidl_string` ctor/dtor, `return_status` |
  | libcutils / libutils / libbase / liblog / libz | 8 / 2 / 2 / 2 / 7 | atrace, `property_get(_bool)`, `RefBase` refcount, `CachedProperty`, log, zlib |

- Transitive NEEDED of the missing libs: mapper@4.0 -> `android.hardware.graphics.common@1.0/1.1/1.2`, libhidlbase, libutils, libcutils, liblog;
  libgralloctypes -> common-V5-ndk, mapper@4.0, libhidlbase; libhardware -> libvndksupport; allocator-V2-ndk / common-V5-ndk -> libbinder_ndk, `android.hardware.common-V2-ndk`.
- Call sites (nearest preceding exported function is only a hint; the blob is stripped):
  - `AHardwareBuffer_allocate`: 3, after `vkGetSwapchainGrallocUsage2ANDROID` (Vulkan swapchain code).
  - `ANativeWindow_dequeueBuffer`: 2, after `egl_winsys_get_implementation` (EGL window system).
  - `IMapper::getService` (2), `encodeDataspace` (1), `AServiceManager_checkService` (1): one cluster at 0x9fdca0-0xa00b8c, after the CL exports (`clGetMutableCommandInfoKHR`); the code that talks to the gralloc mapper/allocator services.
  - `DmabufHeapAlloc` / `CreateDmabufHeapBufferAllocator`: 1 each at ~0x2816700, in the OS-abstraction layer near `arm::mali::stx::thread::id`.
  - `dlopen`: 1, inside `osup_dlopen`.
- Strings: `/dev/mali`, `vframe-secure` (a dma-buf heap name for protected content [I]), `/default` (service instance suffix).

### Conclusion of E3b
- Load time: all 19 NEEDED libs must be present (the dynamic linker fails otherwise). The missing ones are small AOSP libs; 3 of them (libdrm, libhardware, common-V5-ndk) are linked but not used, so stubs would do [I].
- Run time: the hard dependencies are **services**, not libs: HIDL `IMapper` (via hwservicemanager), AIDL `IAllocator` (via servicemanager / binder), and dma-buf heaps (`/dev/dma_heap/*`). Microdroid has no HALs.
- Whether a plain OpenCL compute path (TFLite GPU delegate, OpenCL backend) reaches these services cannot be decided statically. The call sites sit in window-system / AHardwareBuffer / gralloc-import code, which suggests they are needed only for buffer sharing and graphics [I, to test].
- Test that decides it: on the host, run an OpenCL-only program (platform -> context -> buffer -> kernel -> read back) and check whether it touches `/dev/binder`, `/dev/hwbinder`, `/dev/dma_heap/*` or only `/dev/mali0`.
  - Device nodes (read-only check, 2026-12-02): `/dev/mali0` is `crw-rw-rw- system system`; `/dev/dma_heap/` has `system`, `system-uncached`, `vframe-secure`, ... .
  - Without root: the program lists `/proc/self/fd` (readlink) after each step. Needs an aarch64 Android binary (NDK) and `adb push` to `/data/local/tmp` (ask first).
    Whether a `/data/local/tmp` binary may load `/vendor/lib64/libOpenCL.so` depends on the linker namespace config [I, to test].
  - With root (userdebug build): `strace -f -e trace=openat,ioctl,connect`.
