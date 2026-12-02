# References

| Title | Location | Used for |
|---|---|---|
| AnBridge (DSN'26) | `papers/anbridge-dsn26.pdf` | Project goal; threat model (§III-A/B); peripheral donation assumption (§VIII) |
| ASGARD | `papers/ASGARD.pdf` | I/O passthrough design (§IV), implementation on RK3588S (§V), security analysis (§VI-A) |
| ASGARD source | https://github.com/yonsei-sslab/asgard | Reference implementation |
| Android platform-tools | https://developer.android.com/tools/releases/platform-tools | adb / fastboot on the host |
| ACK android13-5.10, pKVM S2MPU (EL2) | https://android.googlesource.com/kernel/common/+/refs/heads/android13-5.10/arch/arm64/kvm/hyp/nvhe/iommu/s2mpu.c | S2MPU is permission-only, host-only MPT, power handling |
| ACK android13-5.10, pKVM IOMMU core | https://android.googlesource.com/kernel/common/+/refs/heads/android13-5.10/arch/arm64/kvm/hyp/nvhe/iommu.c | IOMMU MMIO taken from host stage-2 |
| ACK android13-5.10, host S2MPU registration | https://android.googlesource.com/kernel/common/+/refs/heads/android13-5.10/arch/arm64/kvm/iommu/s2mpu.c | `pkvm_iommu_s2mpu_register` |
| Pixel kernel/gs, Samsung SysMMU driver | https://android.googlesource.com/kernel/gs/+/refs/heads/android-gs-raviole-5.10-android13/drivers/iommu/samsung-iommu.c | SysMMU programmed by host EL1 |
| Pixel kernel/gs, legacy S2MPU driver | https://android.googlesource.com/kernel/gs/+/refs/heads/android-gs-raviole-5.10-android13/drivers/soc/google/s2mpu/s2mpu-core.c | `google,gs101-s2mpu-v1` driver |
| EdgeTPU driver (abrolhos) | https://android.googlesource.com/kernel/google-modules/edgetpu/+/refs/heads/android-gs-raviole-mainline/drivers/edgetpu/ | GSA firmware load/start/shutdown, IOMMU bypass by firmware |
| Mesa Panfrost docs | https://docs.mesa3d.org/drivers/panfrost.html | Open-source Mali userspace support table |
| Mali kbase for Pixel 6 (r38p1, JM) | https://android.googlesource.com/kernel/google-modules/gpu/+/refs/heads/android-gs-raviole-5.10-android14/mali_kbase/ | JM build on gs101, GPU MMU registers, PTE format, reset, IRQs |
| Upstream drm/panfrost model table | https://raw.githubusercontent.com/torvalds/linux/master/drivers/gpu/drm/panfrost/panfrost_gpu.c | No Mali-G78 support upstream |
| Mesa Panfrost model table (Android mirror) | https://android.googlesource.com/platform/external/mesa3d/+/refs/heads/main/src/panfrost/lib/pan_props.c | No Mali-G78 in Mesa |
| TFLite GPU delegate | https://github.com/tensorflow/tensorflow/tree/master/tensorflow/lite/delegates/gpu | Backends: OpenGL ES 3.1 compute or OpenCL |
| ACK android13-5.10 pKVM memory | https://android.googlesource.com/kernel/common/+/refs/heads/android13-5.10/arch/arm64/kvm/mmu.c , .../hyp/nvhe/mem_protect.c , .../hyp/nvhe/pkvm.c | pVM page pinning, donation, teardown wipe, pVM hypercalls, "no device assignment" comment |
| User's AnBridge-on-Ubuntu notes (ncnn) | https://hackmd.io/@305ut84LQB2E3RxOuVbWig/ByOGuhdofx | Prior work: Linux pVM, vsock RPC |
| User's AnBridge-on-Ubuntu notes (TFLite) | https://hackmd.io/@305ut84LQB2E3RxOuVbWig/HkE52SX3zx | Prior work: TFLite 2.5 in Linux pVM, JNI callback forwarding |
| AOSP AVF docs (overview, Microdroid, architecture, security) | https://source.android.com/docs/core/virtualization | Microdroid features, pvmfw verification, "can't bundle their own kernels" |
| AVF device assignment | https://android.googlesource.com/platform/packages/modules/Virtualization/+/refs/heads/main/docs/device_assignment.md | vfio-platform device assignment (Android V CLI) |
| AVF custom VM | https://android.googlesource.com/platform/packages/modules/Virtualization/+/refs/heads/main/docs/custom_vm.md | `vm run` with JSON config |
| pvmfw README | https://android.googlesource.com/platform/packages/modules/Virtualization/+/refs/heads/main/guest/pvmfw/README.md | Kernel with appended VBMeta, pvmfw config |
| Microdroid README | https://android.googlesource.com/platform/packages/modules/Virtualization/+/refs/heads/main/build/microdroid/README.md | Payload `AVmPayload_main`, `--vendor` image |
| Google factory images | https://developers.google.com/android/images | raven builds; Pixel 6 anti-rollback notes (user must accept terms in browser) |
| Pixel 6 Android 13 anti-rollback | https://9to5google.com/2022/08/19/android-13-flashing-pixel-6/ | Cannot go back to Android 12; inactive-slot brick risk |
| Bootloader rollback failure report | https://discuss.grapheneos.org/d/9372-unable-to-revert-back-to-google-factory-image-on-pixel-pro-6-raven | "invalid rollback counter" when flashing older bootloader |
| September 2024 Pixel builds | https://www.droid-life.com/2024/09/03/september-2024-android-update-pixel-download/ , https://9to5google.com/?p=638017 | Pixel 6 Pro AP2A.240905.003.F1 |
| AVF getting started (main + Dec 2022 rev) | https://android.googlesource.com/platform/packages/modules/Virtualization/+/refs/heads/main/docs/getting_started.md , https://android.googlesource.com/platform/packages/modules/Virtualization/+/10c4767b/docs/getting_started/index.md | Pixel 6 `fastboot oem pkvm enable`; pvmfw slot notes; custom pvmfw via setprop |
| Rust pvmfw in Android 14 | https://security.googleblog.com/2023/10/bare-metal-rust-in-android.html | U-Boot pvmfw replaced in Android 14 |
| gs101 BoardConfig | https://android.googlesource.com/device/google/gs101/+/refs/heads/main/BoardConfig-common.mk | pvmfw partition built for gs101 |
| AOSP build numbers / tags | https://source.android.com/docs/setup/reference/build-numbers | AP2A.240905.003.F1 = android-14.0.0_r73 (Pixel 6/6a/6 Pro) |
| Pixel driver binaries | https://developers.google.com/android/drivers | raven vendor image for AP2A.240905.003.F1 |
| Google USB Driver (Windows) | https://developer.android.com/studio/run/win-usb , https://developer.android.com/studio/run/oem-usb | r13 zip, needs SDK License acceptance; Device Manager install steps |
| AOSP build / lunch format | https://source.android.com/docs/setup/build/building | `lunch product_name-release_config-build_variant` |
| AOSP flashing | https://source.android.com/docs/setup/build/running | `fastboot flashall -w`, bootloader/radio compatibility check |
| AOSP build requirements | https://source.android.com/docs/setup/start/requirements | 400 GB disk, 64 GB RAM, Ubuntu 18.04+ |
| AOSP download | https://source.android.com/docs/setup/download | repo init/sync, Pixel proprietary binaries at tree root |
| build/release r73 | https://android.googlesource.com/platform/build/release/+/refs/tags/android-14.0.0_r73/build_config/ | only `ap2a.scl` |
| raviole r73 | https://android.googlesource.com/device/google/raviole/+/refs/tags/android-14.0.0_r73 | board-info.txt (board only), device-raven.mk (TARGET_KERNEL_DIR, vendor includes) |
| gs101 r73 | https://android.googlesource.com/device/google/gs101/+/refs/tags/android-14.0.0_r73/BoardConfig-common.mk | pvmfw partition + vbmeta_system; prebuilt boot/dtb |
| raviole-kernel r73 prebuilt info | https://android.googlesource.com/device/google/raviole-kernel/+/refs/tags/android-14.0.0_r73/.prebuilt_info/kernel-and-modules/prebuilt_info_boot_img.asciipb | boot.img build_id 12076201 |
| Kernel manifest branches | https://android.googlesource.com/kernel/manifest/+refs | android-gs-raviole-5.10-android14(-qpr1/2/3) |
| Factory image DTB/DTBO (local) | `E:\pixel\images\raven-ap2a.240905.003.f1\image-raven-ap2a.240905.003.f1.zip` (vendor_boot.img, dtbo.img) | GPU node has no `iommus` (accelerator-choice.md §5.4) |
| Build Pixel kernels | https://source.android.com/docs/setup/build/building-pixel-kernels | build_slider.sh, BUILD_AOSP_KERNEL=1, out/mixed/dist, vendor ramdisk note |
| raviole kernel manifest (android14-qpr3) | https://android.googlesource.com/kernel/manifest/+/refs/heads/android-gs-raviole-5.10-android14-qpr3/default.xml | project list (aosp, gs-google, google-modules/gpu, ...) |
| build_slider.sh (5.10 android14-qpr3) | https://android.googlesource.com/kernel/gs/+/refs/heads/android-gs-raviole-5.10-android14-qpr3/build_slider.sh | prebuilt GKI by default; out/mixed/dist |
