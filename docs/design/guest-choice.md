# Guest OS choice for the pVM: Microdroid vs custom Linux

Status: discussion (not decided). Log of updates at the bottom.
Labels: [V-dev] device, [V-src] source/docs, [V-paper] paper, [V-note] user's HackMD notes, [I] inference / to verify.

## 1. What each prior implementation used

| | Guest | Host-guest IPC | VMM / platform | Workload |
|---|---|---|---|---|
| AnBridge paper | **Microdroid** ("limited-feature Linux OS", ~15 MB); payload `vm.so` inside the APK | **Binder over vsock**; raw vsock channel for data > 40 KB | AVF on Pixel 7 Pro, Android 14, kernel 5.10 | TFLite native code in pVM; no accelerator (§VIII assumes peripheral donation) [V-paper §I, §IV, §V] |
| ASGARD paper | Custom minimal Linux (LTO kernel, app as init, Seccomp/SELinux disabled) | Shared memory for inputs/outputs | crosvm + pKVM of Android 13 (5.10) on RK3588S | RKNN runtime (closed) + TFLite for CPU-fallback ops [V-paper §IV-B, §V] |
| User's Ubuntu work | Custom Linux pVM, kernel `6.18.32-anbridge-rpc-compat-513724c7` | Custom RPC over AF_VSOCK (ports 5000 / 5200+5201), JNI callback forwarding via guest `jni_stub` | Ubuntu 22.04 ARM64, pKVM (ACK commit 513724c7), crosvm 090d2353 | ncnn SqueezeNet, then TFLite 2.5 CPU [V-note] |

## 2. Platform facts on this phone (Android 14 AVF)
- `vm run <config.json>` (custom VM) and `vm run-microdroid --protected` exist; no `--devices` option [V-dev].
- Microdroid kernel `6.1.25-android14-6` (host kernel is 5.10) [V-dev].
- `pvmfw` partitions exist [V-dev]. AOSP: "only pVM images signed by Google or device vendors are allowed to boot ... apps running pVMs can't bundle their own kernels"; pvmfw "doesn't boot if it can't verify the initial image" (source.android.com virtualization/security) [V-src]. pvmfw expects the kernel with an appended VBMeta (pvmfw README) [V-src].
- Microdroid: "mini-Android OS", "native code is built against Bionic", no "Graphics/UI", no "HALs" (source.android.com virtualization/microdroid) [V-src]. A vendor image can be added: `vm run-microdroid --vendor` (build/microdroid/README.md, version not stated) [V-src].
- AVF device assignment (vfio-platform, VM DTBO, `/vendor/etc/avf/assignable_devices.xml`, `vm run-microdroid --devices ...`) is documented with "We don't support client API yet in Android V, but you can use CLI" (docs/device_assignment.md) [V-src]. Android V = Android 15 [I]. Not present on this phone [V-dev].
- Host Mali userspace is bionic: `libGLES_mali.so`, `libOpenCL.so` in `/vendor/lib64` [V-dev].

## 3. Comparison

| Criterion | Microdroid | Custom Linux guest |
|---|---|---|
| Fidelity to AnBridge | Same as paper | Differs from paper (same as user's Ubuntu work and ASGARD) |
| Boots as protected VM today | Yes, Google-signed images in the virt APEX [I, to test] | Needs a kernel that pvmfw accepts; may need our own pvmfw/key or debug policy [I, to test] |
| Adding a GPU driver + GPU DT node | Must rebuild Microdroid kernel/vendor image, so it also needs re-signing and pvmfw trust [I] | Free (our kernel), same pvmfw trust problem [I] |
| GPU userspace for G78 | Bionic: could possibly reuse Android Mali blobs (`libOpenCL.so` -> `libGLES_mali.so`); missing HAL/graphics services may break it [I, key thing to test] | No Linux userspace found for G78 r38p1; Panfrost/Mesa do not support G78 (accelerator-choice.md §5.2) [V-src] |
| Kernel driver match | kbase r38p1 is built for the host's 5.10; Microdroid kernel is 6.1, so kbase needs porting or a different kernel [I] | We choose the kernel version (can stay 5.10/6.1) [I] |
| IPC | Binder RPC over vsock (as paper) [V-src] | Reuse user's vsock RPC + jni_stub [V-note] |
| TCB size | Larger (Android init, bionic, ~15 MB [V-paper]) | Can be minimized as in ASGARD §IV-B [V-paper] |
| Effort to reuse existing work | Payload rewrite into `vm.so` + Binder | Direct reuse of Ubuntu guest code [I] |

## 4. Decisions that differ from the Ubuntu work / papers because of this environment
1. **pvmfw verification** exists on the phone. Ubuntu and ASGARD launched crosvm directly. Here a protected guest kernel must pass pvmfw [V-src]. Any guest with our GPU driver needs a signing/trust plan [I].
2. **The VMM is launched by VirtualizationService**, not by us. GPU passthrough needs changes in the `com.android.virt` APEX (virtualizationservice + crosvm). The AVF vfio-platform device-assignment framework exists only from Android 15 [V-src]. ASGARD also used VFIO with EL2 IOMMU changes (§V) [V-paper], so the design matches.
3. **Android version**: device assignment plumbing is in Android 15 AVF. Pixel 6 Android 15 kernel is still 5.10 (`android-gs-raviole-5.10-android15`) [V-src]. The hypervisor side (S2MPU per-VM view) must be written by us in any case [V-src: s2mpu.c host-only]. Changing version needs discussion (AGENTS.md §2.3).
4. **GPU userspace** pushes toward a bionic (Microdroid-like) guest, while kernel/driver freedom pushes toward a custom Linux guest.

## 5. Experiments
- E1 done: protected Microdroid **fails** inside pvmfw (U-Boot based Android 13 pvmfw vs Android 14 AVF).
- E1b done: non-protected Microdroid **boots**.
- E3 done: `libGLES_mali.so` needs 5 libs not found in Microdroid (gralloc mapper@4.0, gralloctypes, dmabufheap, drm, hardware).
- E1v2 done (2026-12-02, after flashing AP2A.240905.003.F1 + `oem pkvm enable`): protected Microdroid **boots**; Rust pvmfw verifies the payload.
- E2 (not run): custom Linux guest with `"protected": true`. Pointless until pvmfw matches. Can be run non-protected to test our guest kernel on crosvm.
- Details: `docs/experiments/avf-experiments.md`.

## 6. Impact
- ~~In the mixed build, no protected VM can run.~~ Fixed by flashing the full AP2A.240905.003.F1 factory image; protected VMs now boot (E1v2) [V-dev].
- `vm info` on the new build: `Assignable devices: []`, `VFIO-platform is not supported`, `/dev/vfio/vfio does not exist`. The AVF code checks for device assignment, but nothing is assignable on this device [V-dev].
- Reusing the Android Mali blobs in Microdroid would need a vendor image with the missing libs, and maybe gralloc HAL support [I].

## Update log
- 2026-11-28 23:40 CST (commit `5fcd410` + uncommitted): first version.
- 2026-11-28 23:50 CST (commit `5fcd410` + uncommitted): add E1/E1b/E3 results (§5, §6).
- 2026-12-02 20:20 CST (commit `5fcd410` + uncommitted): E1v2 result and `vm info` after the flash.
