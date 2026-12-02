# Handoff: lab workstation build tasks

- Written: 2026-12-02 21:20 CST, repo commit `5fcd410` (+ uncommitted changes; the user commits and pushes before the workstation session starts).
- From: the session on the user's PC (WSL2, phone attached by USB).
- To: whoever works on the lab workstation (the user, or an agent session started there).
- Detailed plan and sources: `docs/design/aosp-userdebug-build.md`. This file says **what to do and when it is done**.

---

## 0. Rules for the workstation session (read first)

`AGENTS.md` / `CLAUDE.md` are tracked in git again (2026-12-02) and are the full rules. Summary of what matters here:

1. **No device commands from the workstation.** The phone is on the user's PC. No `adb`/`fastboot` here. Flashing is done later from the user's PC, step by step, with the user's "ok".
2. **Discuss before acting.** Each stage below needs the user's "ok" before it starts.
3. **The agent does not run `git commit` / `git push`.** Give the user the commands.
4. **Do not answer from memory.** Check claims against sources (source.android.com, android.googlesource.com, the tree itself). Label inferences as [I].
5. **Licenses are accepted by the user**, never by the agent (vendor tarball script, any ToS).
6. **Ask before installing packages** (apt, pip) or using sudo.
7. **Do not commit build outputs** (`*.img`, `*.zip`, `out/`). Only small text artifacts (manifests, logs, notes).
8. **Reply to the user in Traditional Chinese (繁體中文).** Repo files stay in English.
9. Every stage leaves an entry in `docs/experiments/build-log.md` (one file for all build events; entry heading = local date/time with timezone + repo commit; raw output in `<details>`).
10. Stop and ask (§6) whenever something does not match this file.

---

## 1. The project in one paragraph

Reproduce **AnBridge** (`papers/anbridge-dsn26.pdf`, TFLite inside a pKVM protected VM) on a **Pixel 6 Pro (raven, gs101)**, then extend it so the protected VM can use the **Mali-G78 GPU by I/O passthrough**, following **ASGARD** (`papers/ASGARD.pdf`). The passthrough work changes the pKVM hypervisor (EL2, inside the kernel), the GPU driver (kbase), crosvm/AVF and the guest. For all of that we need to build Android and the kernel ourselves. That is what the workstation is for.

## 2. Where we are (2026-12-02)

| Item | State | Evidence |
|---|---|---|
| Phone build | Stock `AP2A.240905.003.F1` (Android 14, = AOSP tag `android-14.0.0_r73`), **user** build, release-keys | `docs/device/device-state-log.md` 2026-11-29 13:56 |
| Bootloader / radio | `slider-14.5-12088207` / `g5123b-135085-240517-B-11857288` on **both slots** | `docs/device/flash-log.md` |
| Lock state | Unlocked. Never lock. | flash-log |
| pKVM | Enabled (`fastboot oem pkvm enable`), `kvm.arm-protected` | device-state-log 2026-12-02 20:13 |
| Protected VM | Microdroid boots as a protected VM (E1v2) | `docs/experiments/avf-experiments.md` |
| Device assignment | `vm info`: `Assignable devices: []`, VFIO-platform not supported | device-state-log 2026-12-02 20:13 |
| GPU IOMMU | **No SysMMU in front of the GPU**, only permission-only S2MPUs `s2mpu_g3d0..3`. GPA->PA must be solved by us | `docs/design/accelerator-choice.md` §5.4, §6 |
| GPU userspace | `libGLES_mali.so` needs Android services (gralloc mapper/allocator, binder, dma-heap) at least for buffer sharing; OpenCL-only path to be tested | avf-experiments.md E3b |
| Main blocker | Stock user build: no root, cannot install our own AVF APEX or kernel, pvmfw only trusts Google keys | `docs/design/aosp-userdebug-build.md` §1 |

## 3. Goal of the workstation work

Produce two flashable builds, **without any source changes**, so later changes have a known-good baseline.

| ID | Deliverable | Done when |
|---|---|---|
| **D1** | AOSP `android-14.0.0_r73` **userdebug** for raven, with Google's **prebuilt** kernel (`device/google/raviole-kernel`) | Build succeeds; image zip (or image set) with `android-info.txt`, `pvmfw.img`, `boot.img`, `vbmeta*.img`, `super`/dynamic images exists; checks in stage 3 pass |
| **D2** | The raviole kernel built **from source, unmodified**, with `BUILD_AOSP_KERNEL=1` (GKI from local `aosp/`, not the GKI prebuilt) | `out/mixed/dist` has the kernel image, dtb, dtbo, modules, module load lists; version string recorded |
| **D3** | D1 rebuilt with the D2 kernel instead of the prebuilt one | Build succeeds; boot.img / vendor_boot / vendor_dlkm come from D2 |
| **D4** | Documentation | `docs/experiments/build-log.md` entries for every stage; open items in §7 answered with evidence |

**Out of scope here:** any code change (pKVM, kbase, crosvm, pvmfw), Android 15 or other versions, flashing, OTA, anything with the phone.

Phone-side order afterwards (user's PC, not here): flash D1 -> check root/pKVM/E1 -> flash D3 -> same checks -> start code changes.

## 4. Directory layout (suggested)

```
~/anbridge/
├── anbridge_pixel/            # this repo (git clone)
├── aosp-r73/                  # AOSP tree, android-14.0.0_r73   (~400 GB with out/)
└── kernel-raviole-a14qpr3/    # kernel tree, android-gs-raviole-5.10-android14-qpr3  (size unknown [I])
```

## 5. Stages (each needs "ok"; record everything in build-log.md)

### Stage 0: workstation check (read-only)
```bash
lsb_release -a; uname -m; nproc; free -g; df -h ~ ; python3 --version; git --version; which repo
```
- Need: x86-64, Ubuntu 18.04+, >= 64 GB RAM, **>= 450 GB free** (AOSP 400 GB [V-src requirements page] + kernel tree [I]).
- Build host packages: read https://source.android.com/docs/setup/start/initializing (or the current equivalent) and compare with what is installed. **Ask the user** before any `apt install`.

### Stage 1: AOSP source
```bash
mkdir -p ~/anbridge/aosp-r73 && cd ~/anbridge/aosp-r73
repo init -u https://android.googlesource.com/platform/manifest -b android-14.0.0_r73 --partial-clone --no-use-superproject
repo sync -c -j8
repo manifest -r -o ~/anbridge/anbridge_pixel/docs/build/manifest-aosp-r73.xml   # small, commit-able
```
- Source: https://source.android.com/docs/setup/download (it gives `--partial-clone --no-use-superproject` with a branch; "Use tag names or branch names with the `-b` option").
- Record: sync time, `du -sh .`.

### Stage 2: vendor blobs (user accepts the license)
- File: `google_devices-raven-ap2a.240905.003.f1-434835cb.tgz`
  URL: https://dl.google.com/dl/android/aosp/google_devices-raven-ap2a.240905.003.f1-434835cb.tgz
  SHA-256: `5e07b26b5168a9144439b9f9a22036faf7e20df17a27d3ee6049ede854bf1cd1` (https://developers.google.com/android/drivers, "Pixel 6 Pro binaries for Android 14.0.0 (AP2A.240905.003.F1)").
- `sha256sum` must match. Unpack, then **the user** runs the `extract-*.sh` script from the AOSP root and accepts the license.
- Check: `ls vendor/google_devices/raven/` exists.

### Stage 3: build D1 (prebuilt kernel)
```bash
cd ~/anbridge/aosp-r73
source build/envsetup.sh
lunch                       # list targets; expect a raven userdebug target, likely aosp_raven-ap2a-userdebug [I]
lunch <chosen target>
m -j$(nproc)
m updatepackage             # image zip with android-info.txt [I: confirm the target exists at this tag]
```
Checks (record output):
- `cat out/target/product/raven/android-info.txt` -> only `require board=...raven...` expected (board-info.txt at r73 has no bootloader/baseband line [V-src]).
- `grep -E 'ro.build.(type|fingerprint|version.security_patch)' out/target/product/raven/system/build.prop` -> `userdebug`.
- `ls -la out/target/product/raven/{boot,vendor_boot,dtbo,pvmfw,vbmeta,vbmeta_system,vbmeta_vendor}.img`
- `sha256sum out/target/product/raven/boot.img device/google/raviole-kernel/boot.img` (expect the prebuilt is used: `BOARD_PREBUILT_BOOTIMAGE` [V-src]).
- `out/host/linux-x86/bin/avbtool info_image --image out/target/product/raven/vbmeta_system.img` -> includes `pvmfw` descriptor.
- Size of the update zip / image set (needed before copying to the user's PC).

### Stage 4: kernel source
```bash
mkdir -p ~/anbridge/kernel-raviole-a14qpr3 && cd ~/anbridge/kernel-raviole-a14qpr3
repo init -u https://android.googlesource.com/kernel/manifest -b android-gs-raviole-5.10-android14-qpr3
repo sync -c --no-tags
repo manifest -r -o ~/anbridge/anbridge_pixel/docs/build/manifest-kernel-a14qpr3.xml
```
- Source: https://source.android.com/docs/setup/build/building-pixel-kernels ; branch list: https://android.googlesource.com/kernel/manifest/+refs .
- The branch choice is an inference (QPR3 = AP2A builds). Verify in §7 item 2 before trusting it.

### Stage 5: build D2 (unmodified kernel, GKI from source)
```bash
cd ~/anbridge/kernel-raviole-a14qpr3
BUILD_AOSP_KERNEL=1 ./build_slider.sh
ls -la out/mixed/dist/
```
- Without `BUILD_AOSP_KERNEL=1`, `build_slider.sh` uses the prebuilt GKI kernel from `prebuilts/boot-artifacts/kernel/` [V-src build_slider.sh]. We need it from source because pKVM EL2 code lives in `aosp/arch/arm64/kvm/hyp/`.
- Record: build time, the `Linux version ...` string of the built kernel, the list of files in `out/mixed/dist`.

### Stage 6: build D3 (AOSP + D2 kernel)
**Do not start before the comparison below is written down and the user agrees on the method.**
1. Compare `ls device/google/raviole-kernel/` (AOSP tree; files the build expects: `Image.lz4`, `boot.img`, `dtbo.img`, `gs101-a0.dtb`, `gs101-b0.dtb`, `*.ko`, `modules.load`, `vendor_boot.modules.load`, `vendor_dlkm.modules.load`, ... [V-src listing]) with `ls out/mixed/dist/`.
2. Read how the AOSP build consumes `TARGET_KERNEL_DIR` (`device/google/raviole/device-raven.mk`, `device/google/gs101/BoardConfig-common.mk`, `device/google/gs101/device.mk`).
3. Proposed method [I]: put D2 output in a new directory with the same layout and point the build at it (`TARGET_KERNEL_DIR` is `?=`; `RELEASE_GOOGLE_RAVEN_KERNEL_DIR` overrides it [V-src device-raven.mk]). Do not overwrite `device/google/raviole-kernel`.
4. Rebuild, then check `boot.img` differs from D1 and contains the D2 version string.
- Vendor ramdisk note: the kernel repo's prebuilt vendor ramdisk "may not match"; before Android 15 QPR2 use the one from the platform build [V-src building-pixel-kernels]. With method 3 the platform build makes vendor_boot itself [I].

### Stage 7: hand back
- List the files the phone needs (D1 first, D3 later), with sizes and SHA-256.
- The user decides how to copy them to the PC (`E:\pixel\images\aosp-r73\`). Flashing happens in a separate step on the PC, following `docs/device/flash-log.md` practice.

## 6. Stop and ask the user when
- Free disk < 450 GB, RAM < 64 GB, or a package/sudo is needed.
- Any license or terms prompt.
- `lunch` has no raven userdebug target, or `m updatepackage` does not exist.
- `android-info.txt` requires a bootloader/baseband version (it should not).
- A build error that is not an obvious missing host package.
- The D2 dist layout does not match `device/google/raviole-kernel` (stage 6).
- Anything that would touch the phone.

## 7. Open items to answer on the workstation (with evidence)
1. Exact lunch target name at r73, and whether `updatepackage` exists. [I: `aosp_raven-ap2a-userdebug`]
2. Which kernel branch matches the r73 prebuilt (build `12076201`): compare the `Linux version` string in `device/google/raviole-kernel/Image.lz4` (`lz4 -dc Image.lz4 | strings | grep 'Linux version'`, lz4 may need install -> ask) and `device/google/raviole-kernel/.prebuilt_info/` with the D2 kernel and the kernel tree's `git log` in `aosp/` and `private/gs-google/`.
3. Real disk use and time of each stage (for later planning).
4. Whether the AOSP-built pvmfw and Microdroid are signed with matching test keys (`avbtool info_image` on `pvmfw.img` and on the virt APEX payload) [I: expected yes].

## 8. Docs to update during the work
- `docs/experiments/build-log.md` (new; all build events, newest last).
- `docs/build/manifest-*.xml` (new folder `docs/build/` for pinned manifests; small text only).
- `docs/design/aosp-userdebug-build.md` update log and open questions.
- `docs/references.md` for any new source.

## 9. Key files to read first
- `docs/design/aosp-userdebug-build.md`: plan, facts table with sources.
- `docs/design/accelerator-choice.md` §5-§6: why GPU, why GPA->PA.
- `docs/design/guest-choice.md`: Microdroid vs custom Linux guest (still open).
- `docs/experiments/avf-experiments.md`: E1, E1b, E3, E1v2, E3b.
- `docs/device/flash-log.md`, `docs/device/device-state-log.md`: phone history.
- `docs/references.md`: all sources.
