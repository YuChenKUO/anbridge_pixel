# Device state log (Pixel 6 Pro, serial 1C291FDEE004KF)

All device state checks and logs (getprop, getvar, dmesg, vm info, ...) are appended to this file, newest last.
Flashes and other device-state changes go to `flash-log.md` instead.
Each entry header: local time (timezone) and repo commit at the time of recording.

---

## 2026-11-28 22:30 CST: Initial device check (host tools setup + read-only recon)

- Repo commit: `20b772d` (+ uncommitted changes)
- System build: `Android/aosp_arm64/generic_arm64:14/UQ1A.240205.002/eng.headhe.20240301.203214:userdebug/test-keys`
- Actions: only read-only `adb` commands on the phone (no root, no reboot, no writes).

### 1. Host tools setup (adb / fastboot)

- WSL2 does not see USB devices by default (`lsusb` returned nothing), so the phone is only visible to Windows.
- Approach: use the Windows build of platform-tools and call `adb.exe` / `fastboot.exe` from WSL via interop.
  This avoids re-attaching USB (usbipd-win) every time the phone re-enumerates (e.g. reboot to bootloader).
- Source: https://dl.google.com/android/repository/platform-tools-latest-windows.zip
  (release page: https://developer.android.com/tools/releases/platform-tools)
  - size 8188601 bytes, sha256 `89d108360a3bf2924d3bea837239edaccc22fd6ff5befd3787c4348a9fe4f09d`
- Installed to `C:\platform-tools` (`/mnt/c/platform-tools` in WSL). No installer, no PATH change. Uninstall = delete the folder.
- Version: platform-tools 37.0.3 (`adb` 1.0.41, `fastboot` 37.0.3-16887417).
- Phone side: enabled Developer options (Settings > About phone > tap Build number 7 times) and USB debugging
  (Settings > System > Developer options > USB debugging).

```bash
curl -fsSL -o platform-tools-latest-windows.zip \
  https://dl.google.com/android/repository/platform-tools-latest-windows.zip
unzip -q platform-tools-latest-windows.zip -d /mnt/c/
A=/mnt/c/platform-tools/adb.exe
$A devices -l
# -> 1C291FDEE004KF  device product:aosp_arm64 model:AOSP_on_ARM64 device:generic_arm64
```

Open issue: Google USB Driver may be needed on Windows for fastboot mode; install only if `fastboot devices` shows nothing (ask user first).

### 2. Device state summary

#### Hardware
| Item | Value |
|---|---|
| Device | Pixel 6 Pro, `raven`, SoC `gs101`, rev MP1.0, SKU GLU0G |
| Serial | 1C291FDEE004KF |
| RAM / storage | 12 GB LPDDR5 (Micron) / 128 GB UFS (SK Hynix) |

#### Bootloader / verified boot
| Item | Value | Note |
|---|---|---|
| Bootloader | `slider-1.2-9152140` | Android 13 era; verify with `fastboot getvar all` before any flash |
| `ro.boot.flash.locked` | 0 | **unlocked** |
| `ro.boot.verifiedbootstate` | orange | unlocked state |
| `ro.boot.secure_boot` | PRODUCTION | |
| Active slot | `_b` | |

#### Software (mixed build: Android 14 GSI on Android 13 vendor/kernel)
| Partition | Fingerprint / version |
|---|---|
| system / system_ext / product | `Android/aosp_arm64/generic_arm64:14/UQ1A.240205.002/...:userdebug/test-keys` (custom build by user `headhe`, 2024-03-01) |
| vendor / odm | `google/raven/raven:13/TQ1A.230205.002/9471150:user/release-keys` (stock Android 13, Feb 2023) |
| kernel | `5.10.107-android13-4`, built 2022-12-02 (stock Pixel kernel) |
| Security patch (system) | 2024-02-05 |
| VNDK | 33 |

- `ro.build.type=userdebug`, `ro.debuggable=1`, `ro.adb.secure=0` (no adb auth prompt).
- `/system/xbin/su` exists (setuid root, group shell) -> root via `su` is likely possible.
- SELinux: Enforcing.
- No third-party apps installed; `/data/local/tmp` is empty; `/data` 2% used.
- Device clock shows 2024-03-04 (wrong; no network time).

#### pKVM / AVF
- `ro.boot.hypervisor.version = kvm.arm-protected` -> **pKVM is already enabled**.
- `vm info`: "Both protected and non-protected VMs are supported", `/dev/kvm` exists.
- `com.android.virt` apex versionCode 2; contains `crosvm`, `virtmgr`, `virtualizationservice`, `vm`, Microdroid initrd images.

#### Accelerator device nodes (host side)
- GPU: `/dev/mali0`
- EdgeTPU: `/dev/abrolhos` (`/dev/edgetpu` -> `abrolhos`), `/dev/edgetpu-soc`

#### Not collected yet / open issues
- `fastboot getvar all` (needs reboot to bootloader -> ask user first).
- `/proc/cmdline`, `dmesg` (denied for shell; needs root -> ask user first).
- No backup yet. Vendor/kernel can be restored from factory image `raven-tq1a.230205.002`,
  but the custom Android 14 GSI system is not available anywhere else -> dump partitions before any flash.

### 3. Raw outputs

<details><summary>Misc commands (uname, vm info, device nodes, ...)</summary>

```
### uname -a
Linux localhost 5.10.107-android13-4 #1 SMP PREEMPT Fri Dec 2 06:52:13 UTC 2022 aarch64 Toybox
### /proc/version
Linux version 5.10.107-android13-4 (build-user@build-host) (Android (8508608, based on r450784e) clang version 14.0.7 (https://android.googlesource.com/toolchain/llvm-project 4c603efb0cca074e9238af8b4106c30add4418f6), LLD 14.0.7) #1 SMP PREEMPT Fri Dec 2 06:52:13 UTC 2022
### id
uid=2000(shell) gid=2000(shell) groups=2000(shell),1004(input),1007(log),1011(adb),1015(sdcard_rw),1028(sdcard_r),1078(ext_data_rw),1079(ext_obb_rw),3001(net_bt_admin),3002(net_bt),3003(inet),3006(net_bw_stats),3009(readproc),3011(uhid),3012(readtracefs) context=u:r:shell:s0
### bootimage / kernel props
[ro.boot.avb_version]: [1.2]
[ro.boot.boot_devices]: [14700000.ufs]
[ro.boot.dtbo_idx]: [11]
[ro.build.version.base_os]: []
[ro.build.version.preview_sdk]: [0]
[ro.build.version.preview_sdk_fingerprint]: [REL]
[ro.odm.build.version.incremental]: [9471150]
[ro.vendor.build.id]: [TQ1A.230205.002]
[ro.vendor.build.version.incremental]: [9471150]
[ro.vendor.build.version.release]: [13]
[ro.vendor.build.version.release_or_codename]: [13]
[ro.vendor.build.version.sdk]: [33]
### /proc/cmdline
cat: /proc/cmdline: Permission denied
### vm info
Both protected and non-protected VMs are supported.
Hypervisor version: kvm.arm-protected
/dev/kvm exists.
### apex list (virt)
ls: /apex: Permission denied
### /dev/kvm
crw-rw-rw- 1 root root 10, 232 2020-01-01 20:00 /dev/kvm
### dmesg kvm (may be denied)
### selinux
Enforcing
### su?
/system/xbin/su
ls: /system/bin/su: No such file or directory
-rwsr-x--- 1 root shell 134072 2024-03-01 20:58 /system/xbin/su
### magisk/leftovers in /data/local/tmp
total 6
drwxrwx--x 2 shell shell 3452 2026-09-03 14:59 .
drwxr-x--x 5 root  root  3452 2026-09-03 14:59 ..
### packages (3rd party)
### virt apex
package:com.android.virt versionCode:2
### /apex/com.android.virt/bin
/apex/com.android.virt/bin:
crosvm
fd_server
virtmgr
virtualizationservice
vm

/apex/com.android.virt/etc:
classpaths
fs
init.rc
microdroid.json
microdroid_initrd_debuggable.img
microdroid_initrd_normal.img
permissions
### accelerator device nodes
ls: /dev/janeiro: No such file or directory
crw-rw---- 1 system system 502,   0 2020-01-01 20:00 /dev/abrolhos
lrwxrwxrwx 1 root   root         13 2020-01-01 20:00 /dev/edgetpu -> /dev/abrolhos
crw------- 1 root   root   502,   1 2020-01-01 20:00 /dev/edgetpu-soc
crw-rw-rw- 1 system system  10, 109 2020-01-01 20:00 /dev/mali0
### uptime / date
 04:22:48 up 2 days,  7:24,  0 users,  load average: 1.33, 1.77, 1.65
Mon Mar  4 04:22:48 CST 2024
### storage
Filesystem       Size Used Avail Use% Mounted on
/dev/block/dm-45 110G 1.7G  108G   2% /storage/emulated/0/Android/obb
```
</details>

<details><summary>Full <code>adb shell getprop</code> (637 lines)</summary>

```
[aaudio.hw_burst_min_usec]: [2000]
[aaudio.mmap_exclusive_policy]: [2]
[aaudio.mmap_policy]: [2]
[apex.all.ready]: [true]
[bluetooth.device.class_of_device]: [90,2,12]
[bluetooth.profile.a2dp.source.enabled]: [true]
[bluetooth.profile.avrcp.target.enabled]: [true]
[bluetooth.profile.bap.broadcast.assist.enabled]: [false]
[bluetooth.profile.bap.unicast.client.enabled]: [false]
[bluetooth.profile.bas.client.enabled]: [false]
[bluetooth.profile.ccp.server.enabled]: [false]
[bluetooth.profile.csip.set_coordinator.enabled]: [false]
[bluetooth.profile.gatt.enabled]: [true]
[bluetooth.profile.hap.client.enabled]: [false]
[bluetooth.profile.hfp.ag.enabled]: [true]
[bluetooth.profile.hid.device.enabled]: [true]
[bluetooth.profile.hid.host.enabled]: [true]
[bluetooth.profile.map.server.enabled]: [true]
[bluetooth.profile.mcp.server.enabled]: [true]
[bluetooth.profile.opp.enabled]: [true]
[bluetooth.profile.pan.nap.enabled]: [true]
[bluetooth.profile.pan.panu.enabled]: [true]
[bluetooth.profile.pbap.server.enabled]: [true]
[bluetooth.profile.vcp.controller.enabled]: [false]
[bootreceiver.enable]: [1]
[build.version.extensions.ad_services]: [7]
[build.version.extensions.r]: [7]
[build.version.extensions.s]: [7]
[build.version.extensions.t]: [7]
[build.version.extensions.u]: [7]
[cache_key.bluetooth.bluetooth_adapter_get_connection_state]: [-7762302161303643638]
[cache_key.bluetooth.bluetooth_adapter_get_profile_connection_state]: [-7762302161303643637]
[cache_key.bluetooth.bluetooth_adapter_get_state]: [-7762302161303643636]
[cache_key.bluetooth.bluetooth_adapter_is_offloaded_filtering_supported]: [-7762302161303643642]
[cache_key.bluetooth.bluetooth_device_get_bond_state]: [-7762302161303643645]
[cache_key.bluetooth.bluetooth_map_get_connection_state]: [-7762302161303643639]
[cache_key.bluetooth.bluetooth_sap_get_connection_state]: [-7762302161303643643]
[cache_key.display_info]: [-4787932679909694168]
[cache_key.get_packages_for_uid]: [-4787932679909694174]
[cache_key.has_system_feature]: [-4787932679909694340]
[cache_key.is_compat_change_enabled]: [-4787932679909694177]
[cache_key.is_interactive]: [-4787932679909694184]
[cache_key.is_power_save_mode]: [-4787932679909694326]
[cache_key.is_user_unlocked]: [-4787932679909694291]
[cache_key.location_enabled]: [-4787932679909694328]
[cache_key.package_info]: [-4787932679909694176]
[cache_key.system_server.accounts_data]: [-4787932679909694287]
[cache_key.system_server.device_policy_manager_caches]: [-4787932679909694329]
[cache_key.system_server.get_credential_type]: [-4787932679909694327]
[cache_key.telephony.phone_account_to_subid]: [-9138601764501329552]
[cache_key.telephony.subscription_manager_service]: [-9138601764501329555]
[dalvik.vm.appimageformat]: [lz4]
[dalvik.vm.dex2oat-Xms]: [64m]
[dalvik.vm.dex2oat-Xmx]: [512m]
[dalvik.vm.dex2oat-cpu-set]: [0,1,2,3,4,5,6,7]
[dalvik.vm.dex2oat-max-image-block-size]: [524288]
[dalvik.vm.dex2oat-minidebuginfo]: [true]
[dalvik.vm.dex2oat-resolve-startup-strings]: [true]
[dalvik.vm.dex2oat-threads]: [8]
[dalvik.vm.dex2oat64.enabled]: [true]
[dalvik.vm.dexopt.secondary]: [true]
[dalvik.vm.dexopt.thermal-cutoff]: [2]
[dalvik.vm.heapgrowthlimit]: [256m]
[dalvik.vm.heapmaxfree]: [32m]
[dalvik.vm.heapminfree]: [8m]
[dalvik.vm.heapsize]: [512m]
[dalvik.vm.heapstartsize]: [16m]
[dalvik.vm.heaptargetutilization]: [0.5]
[dalvik.vm.image-dex2oat-Xms]: [64m]
[dalvik.vm.image-dex2oat-Xmx]: [64m]
[dalvik.vm.isa.arm.features]: [default]
[dalvik.vm.isa.arm.variant]: [cortex-a53]
[dalvik.vm.isa.arm64.features]: [default]
[dalvik.vm.isa.arm64.variant]: [cortex-a55]
[dalvik.vm.lockprof.threshold]: [500]
[dalvik.vm.madvise.artfile.size]: [4294967295]
[dalvik.vm.madvise.odexfile.size]: [104857600]
[dalvik.vm.madvise.vdexfile.size]: [104857600]
[dalvik.vm.minidebuginfo]: [true]
[dalvik.vm.restore-dex2oat-cpu-set]: [0,1,2,3,4,5,6,7]
[dalvik.vm.restore-dex2oat-threads]: [8]
[dalvik.vm.systemuicompilerfilter]: [speed]
[dalvik.vm.usap_pool_enabled]: [false]
[dalvik.vm.usap_pool_refill_delay_ms]: [3000]
[dalvik.vm.usap_pool_size_max]: [3]
[dalvik.vm.usap_pool_size_min]: [1]
[dalvik.vm.usap_refill_threshold]: [1]
[dalvik.vm.useartservice]: [true]
[dalvik.vm.usejit]: [true]
[debug.atrace.tags.enableflags]: [0]
[debug.c2.use_dmabufheaps]: [1]
[debug.force_rtl]: [false]
[debug.hwc.winupdate]: [1]
[debug.mali.disable_backend_affinity]: [true]
[debug.renderengine.backend]: [skiaglthreaded]
[debug.sf.disable_backpressure]: [0]
[debug.sf.early.app.duration]: [16600000]
[debug.sf.early.sf.duration]: [16600000]
[debug.sf.earlyGl.app.duration]: [16600000]
[debug.sf.earlyGl.sf.duration]: [16600000]
[debug.sf.enable_adpf_cpu_hint]: [true]
[debug.sf.enable_gl_backpressure]: [1]
[debug.sf.frame_rate_multiple_threshold]: [120]
[debug.sf.late.app.duration]: [16600000]
[debug.sf.late.sf.duration]: [10500000]
[debug.sf.layer_caching_active_layer_timeout_ms]: [1000]
[debug.sf.treat_170m_as_sRGB]: [1]
[debug.sf.use_phase_offsets_as_durations]: [1]
[debug.slsi_platform]: [1]
[debug.stagefright.c2-poolmask]: [458752]
[debug.stagefright.c2inputsurface]: [-1]
[debug.stagefright.ccodec_delayed_params]: [1]
[debug.tracing.battery_stats.audio]: [0]
[debug.tracing.battery_stats.brightness]: [0]
[debug.tracing.battery_stats.charging]: [0]
[debug.tracing.battery_stats.phone_scanning]: [0]
[debug.tracing.battery_stats.phone_signal_strength]: [3]
[debug.tracing.battery_stats.phone_state]: [0]
[debug.tracing.battery_stats.plugged]: [1]
[debug.tracing.battery_stats.running]: [1]
[debug.tracing.battery_stats.screen]: [1]
[debug.tracing.battery_stats.sensor]: [1]
[debug.tracing.battery_stats.usb_data]: [1]
[debug.tracing.battery_stats.wake_lock]: [1]
[debug.tracing.battery_stats.wifi]: [1]
[debug.tracing.battery_stats.wifi_scan]: [0]
[debug.tracing.battery_status]: [2]
[debug.tracing.device_state]: [0:DEFAULT]
[debug.tracing.plug_type]: [2]
[debug.tracing.screen_brightness]: [0.17429718]
[debug.tracing.screen_state]: [2]
[dev.bootcomplete]: [1]
[dev.mnt.blk.data]: [sda27]
[dev.mnt.blk.data.user.0]: [sda27]
[dev.mnt.blk.data_mirror.cur_profiles]: [sda27]
[dev.mnt.blk.data_mirror.data_ce.null]: [sda27]
[dev.mnt.blk.data_mirror.data_ce.null.0]: [sda27]
[dev.mnt.blk.data_mirror.data_de.null]: [sda27]
[dev.mnt.blk.data_mirror.misc_ce.null]: [sda27]
[dev.mnt.blk.data_mirror.misc_de.null]: [sda27]
[dev.mnt.blk.data_mirror.ref_profiles]: [sda27]
[dev.mnt.blk.metadata]: [sda8]
[dev.mnt.blk.mnt.vendor.efs]: [sda5]
[dev.mnt.blk.mnt.vendor.efs_backup]: [sda6]
[dev.mnt.blk.mnt.vendor.modem_img]: [sda20]
[dev.mnt.blk.mnt.vendor.modem_userdata]: [sda7]
[dev.mnt.blk.mnt.vendor.persist]: [sda1]
[dev.mnt.blk.root]: [sda26]
[dev.mnt.blk.vendor]: [sda26]
[dev.mnt.blk.vendor_dlkm]: [sda26]
[dev.mnt.dev.data]: [dm-45]
[dev.mnt.dev.data.user.0]: [dm-45]
[dev.mnt.dev.data_mirror.cur_profiles]: [dm-45]
[dev.mnt.dev.data_mirror.data_ce.null]: [dm-45]
[dev.mnt.dev.data_mirror.data_ce.null.0]: [dm-45]
[dev.mnt.dev.data_mirror.data_de.null]: [dm-45]
[dev.mnt.dev.data_mirror.misc_ce.null]: [dm-45]
[dev.mnt.dev.data_mirror.misc_de.null]: [dm-45]
[dev.mnt.dev.data_mirror.ref_profiles]: [dm-45]
[dev.mnt.dev.metadata]: [sda8]
[dev.mnt.dev.mnt.vendor.efs]: [sda5]
[dev.mnt.dev.mnt.vendor.efs_backup]: [sda6]
[dev.mnt.dev.mnt.vendor.modem_img]: [sda20]
[dev.mnt.dev.mnt.vendor.modem_userdata]: [sda7]
[dev.mnt.dev.mnt.vendor.persist]: [sda1]
[dev.mnt.dev.root]: [dm-1]
[dev.mnt.dev.vendor]: [dm-4]
[dev.mnt.dev.vendor_dlkm]: [dm-5]
[dev.mnt.rootdisk.data]: [sda]
[dev.mnt.rootdisk.data.user.0]: [sda]
[dev.mnt.rootdisk.data_mirror.cur_profiles]: [sda]
[dev.mnt.rootdisk.data_mirror.data_ce.null]: [sda]
[dev.mnt.rootdisk.data_mirror.data_ce.null.0]: [sda]
[dev.mnt.rootdisk.data_mirror.data_de.null]: [sda]
[dev.mnt.rootdisk.data_mirror.misc_ce.null]: [sda]
[dev.mnt.rootdisk.data_mirror.misc_de.null]: [sda]
[dev.mnt.rootdisk.data_mirror.ref_profiles]: [sda]
[dev.mnt.rootdisk.metadata]: [sda]
[dev.mnt.rootdisk.mnt.vendor.efs]: [sda]
[dev.mnt.rootdisk.mnt.vendor.efs_backup]: [sda]
[dev.mnt.rootdisk.mnt.vendor.modem_img]: [sda]
[dev.mnt.rootdisk.mnt.vendor.modem_userdata]: [sda]
[dev.mnt.rootdisk.mnt.vendor.persist]: [sda]
[dev.mnt.rootdisk.root]: [sda]
[dev.mnt.rootdisk.vendor]: [sda]
[dev.mnt.rootdisk.vendor_dlkm]: [sda]
[graphics.gpu.profiler.support]: [true]
[gsm.current.phone-type]: [1]
[gsm.network.type]: [LTE]
[gsm.operator.alpha]: []
[gsm.operator.iso-country]: [tw]
[gsm.operator.isroaming]: [false]
[gsm.operator.numeric]: []
[gsm.sim.state]: [ABSENT]
[gsm.version.baseband]: [g5123b-107485-221101-B-9242015]
[gsm.version.ril-impl]: [Samsung S.LSI Vendor RIL V2.3 Build 2023-01-06 18:35:23]
[hwservicemanager.ready]: [true]
[init.svc.BIP-Channel-Manager]: [running]
[init.svc.DM-daemon]: [running]
[init.svc.RFS-daemon]: [running]
[init.svc.adbd]: [running]
[init.svc.android-hardware-media-c2-hal-1-0]: [running]
[init.svc.android-hardware-media-c2-hal-1-0-google]: [running]
[init.svc.aocd]: [running]
[init.svc.apexd]: [stopped]
[init.svc.apexd-bootstrap]: [stopped]
[init.svc.apexd-snapshotde]: [stopped]
[init.svc.art_boot]: [stopped]
[init.svc.artd]: [stopped]
[init.svc.audiometricext]: [running]
[init.svc.audioserver]: [running]
[init.svc.bcmbtlinux-1.1]: [running]
[init.svc.bootanim]: [stopped]
[init.svc.boringssl_self_test32]: [stopped]
[init.svc.boringssl_self_test32_vendor]: [stopped]
[init.svc.boringssl_self_test64]: [stopped]
[init.svc.boringssl_self_test64_vendor]: [stopped]
[init.svc.boringssl_self_test_apex32]: [stopped]
[init.svc.boringssl_self_test_apex64]: [stopped]
[init.svc.bpfloader]: [stopped]
[init.svc.cameraserver]: [running]
[init.svc.confirmationui-1-0]: [running]
[init.svc.cpboot-daemon]: [running]
[init.svc.credstore]: [running]
[init.svc.derive_classpath]: [stopped]
[init.svc.derive_sdk]: [stopped]
[init.svc.dmesgd]: [stopped]
[init.svc.drm]: [running]
[init.svc.edgetpu_logging]: [running]
[init.svc.edgetpu_vendor_service]: [stopped]
[init.svc.gatekeeperd]: [running]
[init.svc.gnss_service]: [running]
[init.svc.google_battery]: [running]
[init.svc.gpsd]: [running]
[init.svc.gpu]: [running]
[init.svc.gto_secure_element_hal_service_1_2]: [running]
[init.svc.gto_secure_element_hal_service_ese2_1_2]: [running]
[init.svc.hal_neuralnetworks_darwinn]: [running]
[init.svc.heapprofd]: [stopped]
[init.svc.hidl_memory]: [running]
[init.svc.hwservicemanager]: [running]
[init.svc.idmap2d]: [stopped]
[init.svc.incidentd]: [running]
[init.svc.init-radio-sh]: [stopped]
[init.svc.insmod_sh_common]: [stopped]
[init.svc.insmod_sh_raviole]: [stopped]
[init.svc.installd]: [running]
[init.svc.keystore2]: [running]
[init.svc.lhd]: [running]
[init.svc.lmkd]: [running]
[init.svc.logcatd]: [stopped]
[init.svc.logd]: [running]
[init.svc.logd-auditctl]: [stopped]
[init.svc.logd-reinit]: [stopped]
[init.svc.media]: [running]
[init.svc.media.swcodec]: [running]
[init.svc.mediadrm]: [running]
[init.svc.mediaextractor]: [running]
[init.svc.mediametrics]: [running]
[init.svc.netd]: [running]
[init.svc.neuralnetworks_hal_service_armnn]: [running]
[init.svc.nfc_hal_service]: [running]
[init.svc.odsign]: [stopped]
[init.svc.pktrouter]: [running]
[init.svc.prng_seeder]: [running]
[init.svc.ril-daemon]: [running]
[init.svc.rlsservice]: [running]
[init.svc.scd]: [running]
[init.svc.secure_element_uicc_hal_service]: [running]
[init.svc.securedpud.slider]: [running]
[init.svc.servicemanager]: [running]
[init.svc.statsd]: [running]
[init.svc.storaged]: [running]
[init.svc.storageproxyd]: [running]
[init.svc.surfaceflinger]: [running]
[init.svc.system_suspend]: [running]
[init.svc.tombstoned]: [running]
[init.svc.traced]: [running]
[init.svc.traced_perf]: [stopped]
[init.svc.traced_probes]: [running]
[init.svc.trusty_metricsd]: [running]
[init.svc.twoshay]: [running]
[init.svc.ueventd]: [running]
[init.svc.update_engine]: [running]
[init.svc.update_verifier_nonencrypted]: [stopped]
[init.svc.usbd]: [stopped]
[init.svc.vendor-dolby-media-c2-hal-1-0]: [running]
[init.svc.vendor_uwb_init]: [stopped]
[init.svc.vndservicemanager]: [running]
[init.svc.vold]: [running]
[init.svc.watchdogd]: [running]
[init.svc.wificond]: [running]
[init.svc.wireless_charger]: [running]
[init.svc.wpa_supplicant]: [running]
[init.svc.zygote]: [running]
[init.svc.zygote_secondary]: [running]
[log.tag.APM_AudioPolicyManager]: [D]
[log.tag.GABC]: [E]
[log.tag.GAF]: [E]
[log.tag.GHAWB]: [E]
[log.tag.stats_log]: [I]
[logd.logpersistd]: []
[logd.logpersistd.enable]: [true]
[logd.ready]: [true]
[media.c2.dmabuf.padding]: [512]
[media.mediadrmservice.enable]: [true]
[net.bt.name]: [Android]
[nfc.initialized]: [true]
[odsign.key.done]: [1]
[odsign.verification.done]: [1]
[odsign.verification.success]: [1]
[persist.debug.dalvik.vm.core_platform_api_policy]: [just-warn]
[persist.graphics.egl]: []
[persist.logd.logpersistd]: []
[persist.radio.uim.remote.mcc]: []
[persist.radio.uim.remote.slot]: [-1]
[persist.sys.boot.reason]: []
[persist.sys.boot.reason.history]: [shutdown,battery,1577880005
reboot,factory_reset,1788418802]
[persist.sys.dalvik.vm.lib.2]: [libart.so]
[persist.sys.disable_rescue]: [true]
[persist.sys.displayinset.top]: [0]
[persist.sys.fuse]: [true]
[persist.sys.lmk.reportkills]: [true]
[persist.sys.sf.color_mode]: [9]
[persist.sys.sf.color_saturation]: [1.0]
[persist.sys.sf.native_mode]: [2]
[persist.sys.timezone]: [Asia/Taipei]
[persist.sys.usb.config]: [adb]
[persist.traced.enable]: [1]
[persist.wm.extensions.enabled]: [true]
[pm.dexopt.ab-ota]: [speed-profile]
[pm.dexopt.bg-dexopt]: [speed-profile]
[pm.dexopt.boot-after-mainline-update]: [verify]
[pm.dexopt.boot-after-ota]: [verify]
[pm.dexopt.cmdline]: [verify]
[pm.dexopt.first-boot]: [verify]
[pm.dexopt.inactive]: [verify]
[pm.dexopt.install]: [speed-profile]
[pm.dexopt.install-bulk]: [speed-profile]
[pm.dexopt.install-bulk-downgraded]: [verify]
[pm.dexopt.install-bulk-secondary]: [verify]
[pm.dexopt.install-bulk-secondary-downgraded]: [extract]
[pm.dexopt.install-fast]: [skip]
[pm.dexopt.post-boot]: [extract]
[pm.dexopt.shared]: [speed]
[remote_provisioning.enable_rkpd]: [true]
[remote_provisioning.hostname]: [remoteprovisioning.googleapis.com]
[ro.actionable_compatible_property.enabled]: [true]
[ro.adb.secure]: [0]
[ro.allow.mock.location]: [0]
[ro.apex.updatable]: [true]
[ro.baseband]: [unknown]
[ro.board.platform]: [gs101]
[ro.boot.avb_version]: [1.2]
[ro.boot.boot_devices]: [14700000.ufs]
[ro.boot.bootdevice]: [14700000.ufs]
[ro.boot.bootloader]: [slider-1.2-9152140]
[ro.boot.bootreason]: [reboot,uvlo,pmic,main]
[ro.boot.boottime]: [0BLE:44,1BLL:3,1BLE:1176,2BLL:32,2BLE:2439,3BLL:20,3BLE:1114,SW:0,KL:19,KD:0,ODT:13,AVB:22,FWL:153]
[ro.boot.cdt_hwid]: [0x00020206000100000100000000000000]
[ro.boot.ddr_info]: [Micron]
[ro.boot.ddr_size]: [12GB]
[ro.boot.debug_level]: [0x4948]
[ro.boot.dtbo_idx]: [11]
[ro.boot.dynamic_partitions]: [true]
[ro.boot.flash.locked]: [0]
[ro.boot.force_normal_boot]: [1]
[ro.boot.hardware]: [raven]
[ro.boot.hardware.color]: [GLD]
[ro.boot.hardware.coo]: [CN]
[ro.boot.hardware.ddr]: [12GB,Micron,LPDDR5,ff05]
[ro.boot.hardware.platform]: [gs101]
[ro.boot.hardware.radio.subtype]: [0]
[ro.boot.hardware.revision]: [MP1.0]
[ro.boot.hardware.sku]: [GLU0G]
[ro.boot.hardware.ufs]: [128GB,SKHynix]
[ro.boot.hw.soc.id]: [0b8d8e5576d0]
[ro.boot.hw.soc.rev]: [3]
[ro.boot.hypervisor.protected_vm.supported]: [1]
[ro.boot.hypervisor.version]: [kvm.arm-protected]
[ro.boot.hypervisor.vm.supported]: [1]
[ro.boot.primary_panel_drv]: [panel-samsung-s6e3hc3]
[ro.boot.product.hardware.sku]: [GLU0G]
[ro.boot.revision]: [MP1.0]
[ro.boot.secure_boot]: [PRODUCTION]
[ro.boot.serialno]: [1C291FDEE004KF]
[ro.boot.slot_suffix]: [_b]
[ro.boot.theme]: [1]
[ro.boot.verifiedbooterror]: [ERROR_VERIFICATION]
[ro.boot.verifiedbootstate]: [orange]
[ro.boot.verifyerrorpart]: [vbmeta]
[ro.bootloader]: [slider-1.2-9152140]
[ro.bootmode]: [unknown]
[ro.build.ab_update]: [true]
[ro.build.characteristics]: [emulator]
[ro.build.date]: [Fri Mar  1 20:31:09 CST 2024]
[ro.build.date.utc]: [1709296269]
[ro.build.description]: [aosp_arm64-userdebug 14 UQ1A.240205.002 eng.headhe.20240301.203214 test-keys]
[ro.build.display.id]: [aosp_arm64-userdebug 14 UQ1A.240205.002 eng.headhe.20240301.203214 test-keys]
[ro.build.expect.baseband]: [g5123b-107485-221101-B-9242015]
[ro.build.expect.bootloader]: [slider-1.2-9152140]
[ro.build.fingerprint]: [Android/aosp_arm64/generic_arm64:14/UQ1A.240205.002/eng.headhe.20240301.203214:userdebug/test-keys]
[ro.build.flavor]: [aosp_arm64-userdebug]
[ro.build.host]: [headheadhead-13700K]
[ro.build.id]: [UQ1A.240205.002]
[ro.build.product]: [generic_arm64]
[ro.build.tags]: [test-keys]
[ro.build.type]: [userdebug]
[ro.build.user]: [headheadhead]
[ro.build.version.all_codenames]: [REL]
[ro.build.version.base_os]: []
[ro.build.version.codename]: [REL]
[ro.build.version.incremental]: [eng.headhe.20240301.203214]
[ro.build.version.known_codenames]: [Base,Base11,Cupcake,Donut,Eclair,Eclair01,EclairMr1,Froyo,Gingerbread,GingerbreadMr1,Honeycomb,HoneycombMr1,HoneycombMr2,IceCreamSandwich,IceCreamSandwichMr1,JellyBean,JellyBeanMr1,JellyBeanMr2,Kitkat,KitkatWatch,Lollipop,LollipopMr1,M,N,NMr1,O,OMr1,P,Q,R,S,Sv2,Tiramisu,UpsideDownCake]
[ro.build.version.min_supported_target_sdk]: [28]
[ro.build.version.preview_sdk]: [0]
[ro.build.version.preview_sdk_fingerprint]: [REL]
[ro.build.version.release]: [14]
[ro.build.version.release_or_codename]: [14]
[ro.build.version.release_or_preview_display]: [14]
[ro.build.version.sdk]: [34]
[ro.build.version.security_patch]: [2024-02-05]
[ro.carrier]: [unknown]
[ro.com.android.dataroaming]: [true]
[ro.com.android.prov_mobiledata]: [false]
[ro.com.google.locationfeatures]: [1]
[ro.config.alarm_alert]: [Alarm_Classic.ogg]
[ro.config.isolated_compilation_enabled]: [true]
[ro.config.media_vol_steps]: [25]
[ro.config.notification_sound]: [pixiedust.ogg]
[ro.config.ringtone]: [Ring_Synth_04.ogg]
[ro.config.vc_call_vol_steps]: [7]
[ro.control_privapp_permissions]: [enforce]
[ro.cp_system_other_odex]: [0]
[ro.crypto.metadata.enabled]: [true]
[ro.crypto.metadata_init_delete_all_keys.enabled]: [false]
[ro.crypto.state]: [encrypted]
[ro.crypto.type]: [file]
[ro.crypto.uses_fs_ioc_add_encryption_key]: [true]
[ro.dalvik.vm.enable_uffd_gc]: [false]
[ro.dalvik.vm.native.bridge]: [0]
[ro.debuggable]: [1]
[ro.force.debuggable]: [0]
[ro.frp.pst]: [/dev/block/by-name/frp]
[ro.fuse.bpf.is_running]: [false]
[ro.gfx.angle.supported]: [true]
[ro.gms.dck.eligible_wcc]: [3]
[ro.hardware]: [raven]
[ro.hardware.egl]: [mali]
[ro.hardware.gatekeeper]: [trusty]
[ro.hardware.keystore]: [trusty]
[ro.hardware.keystore_desede]: [true]
[ro.hardware.vulkan]: [mali]
[ro.hwui.use_vulkan]: [true]
[ro.kernel.version]: [5.10]
[ro.lmk.filecache_min_kb]: [153600]
[ro.lmk.kill_timeout_ms]: [50]
[ro.lmk.stall_limit_critical]: [40]
[ro.logd.kernel]: [true]
[ro.logd.size.stats]: [64K]
[ro.nnapi.extensions.deny_on_product]: [true]
[ro.odm.build.date]: [Tue Jan 10 00:27:43 UTC 2023]
[ro.odm.build.date.utc]: [1673310463]
[ro.odm.build.fingerprint]: [google/raven/raven:13/TQ1A.230205.002/9471150:user/release-keys]
[ro.odm.build.media_performance_class]: [31]
[ro.odm.build.version.incremental]: [9471150]
[ro.oem.key1]: [GLU0G]
[ro.opengles.version]: [196610]
[ro.organization_owned]: [false]
[ro.postinstall.fstab.prefix]: [/system]
[ro.product.board]: [raven]
[ro.product.brand]: [Android]
[ro.product.build.date]: [Fri Mar  1 20:31:09 CST 2024]
[ro.product.build.date.utc]: [1709296269]
[ro.product.build.fingerprint]: [Android/aosp_arm64/generic_arm64:14/UQ1A.240205.002/headheadhead03012031:userdebug/test-keys]
[ro.product.build.id]: [UQ1A.240205.002]
[ro.product.build.tags]: [test-keys]
[ro.product.build.type]: [userdebug]
[ro.product.build.version.incremental]: [eng.headhe.20240301.203214]
[ro.product.build.version.release]: [14]
[ro.product.build.version.release_or_codename]: [14]
[ro.product.build.version.sdk]: [34]
[ro.product.cpu.abi]: [arm64-v8a]
[ro.product.cpu.abilist]: [arm64-v8a,armeabi-v7a,armeabi]
[ro.product.cpu.abilist32]: [armeabi-v7a,armeabi]
[ro.product.cpu.abilist64]: [arm64-v8a]
[ro.product.cpu.pagesize.max]: [65536]
[ro.product.device]: [generic_arm64]
[ro.product.first_api_level]: [31]
[ro.product.locale]: [en-US]
[ro.product.manufacturer]: [unknown]
[ro.product.model]: [AOSP on ARM64]
[ro.product.name]: [aosp_arm64]
[ro.product.odm.brand]: [google]
[ro.product.odm.device]: [raven]
[ro.product.odm.manufacturer]: [Google]
[ro.product.odm.model]: [Pixel 6 Pro]
[ro.product.odm.name]: [raven]
[ro.product.product.brand]: [Android]
[ro.product.product.device]: [generic_arm64]
[ro.product.product.manufacturer]: [unknown]
[ro.product.product.model]: [AOSP on ARM64]
[ro.product.product.name]: [aosp_arm64]
[ro.product.system.brand]: [Android]
[ro.product.system.device]: [generic]
[ro.product.system.manufacturer]: [Android]
[ro.product.system.model]: [mainline]
[ro.product.system.name]: [mainline]
[ro.product.system_ext.brand]: [Android]
[ro.product.system_ext.device]: [generic_arm64]
[ro.product.system_ext.manufacturer]: [unknown]
[ro.product.system_ext.model]: [AOSP on ARM64]
[ro.product.system_ext.name]: [aosp_arm64]
[ro.product.vendor.brand]: [google]
[ro.product.vendor.device]: [raven]
[ro.product.vendor.manufacturer]: [Google]
[ro.product.vendor.model]: [Pixel 6 Pro]
[ro.product.vendor.name]: [raven]
[ro.product.vendor_dlkm.brand]: [google]
[ro.product.vendor_dlkm.device]: [raven]
[ro.product.vendor_dlkm.manufacturer]: [Google]
[ro.product.vendor_dlkm.model]: [Pixel 6 Pro]
[ro.product.vendor_dlkm.name]: [raven]
[ro.product.vndk.version]: [34]
[ro.property_service.version]: [2]
[ro.revision]: [MP1.0]
[ro.secure]: [1]
[ro.serialno]: [1C291FDEE004KF]
[ro.setupwizard.mode]: [DISABLED]
[ro.sf.lcd_density]: [560]
[ro.soc.manufacturer]: [Google]
[ro.soc.model]: [Tensor]
[ro.storage_manager.enabled]: [false]
[ro.surface_flinger.display_update_imminent_timeout_ms]: [50]
[ro.surface_flinger.enable_frame_rate_override]: [true]
[ro.surface_flinger.enable_layer_caching]: [true]
[ro.surface_flinger.has_HDR_display]: [true]
[ro.surface_flinger.has_wide_color_display]: [true]
[ro.surface_flinger.max_frame_buffer_acquired_buffers]: [3]
[ro.surface_flinger.protected_contents]: [true]
[ro.surface_flinger.set_display_power_timer_ms]: [1000]
[ro.surface_flinger.set_idle_timer_ms]: [80]
[ro.surface_flinger.set_touch_timer_ms]: [200]
[ro.surface_flinger.support_kernel_idle_timer]: [true]
[ro.surface_flinger.supports_background_blur]: [1]
[ro.surface_flinger.use_color_management]: [true]
[ro.surface_flinger.use_content_detection_for_refresh_rate]: [true]
[ro.surface_flinger.wcg_composition_dataspace]: [143261696]
[ro.system.build.date]: [Fri Mar  1 20:31:09 CST 2024]
[ro.system.build.date.utc]: [1709296269]
[ro.system.build.fingerprint]: [Android/aosp_arm64/generic_arm64:14/UQ1A.240205.002/headheadhead03012031:userdebug/test-keys]
[ro.system.build.id]: [UQ1A.240205.002]
[ro.system.build.tags]: [test-keys]
[ro.system.build.type]: [userdebug]
[ro.system.build.version.incremental]: [eng.headhe.20240301.203214]
[ro.system.build.version.release]: [14]
[ro.system.build.version.release_or_codename]: [14]
[ro.system.build.version.sdk]: [34]
[ro.system.product.cpu.abilist]: [arm64-v8a,armeabi-v7a,armeabi]
[ro.system.product.cpu.abilist32]: [armeabi-v7a,armeabi]
[ro.system.product.cpu.abilist64]: [arm64-v8a]
[ro.system_ext.build.date]: [Fri Mar  1 20:31:09 CST 2024]
[ro.system_ext.build.date.utc]: [1709296269]
[ro.system_ext.build.fingerprint]: [Android/aosp_arm64/generic_arm64:14/UQ1A.240205.002/headheadhead03012031:userdebug/test-keys]
[ro.system_ext.build.id]: [UQ1A.240205.002]
[ro.system_ext.build.tags]: [test-keys]
[ro.system_ext.build.type]: [userdebug]
[ro.system_ext.build.version.incremental]: [eng.headhe.20240301.203214]
[ro.system_ext.build.version.release]: [14]
[ro.system_ext.build.version.release_or_codename]: [14]
[ro.system_ext.build.version.sdk]: [34]
[ro.telephony.default_network]: [27]
[ro.treble.enabled]: [true]
[ro.vendor.api_level]: [31]
[ro.vendor.build.date]: [Tue Jan 10 00:27:43 UTC 2023]
[ro.vendor.build.date.utc]: [1673310463]
[ro.vendor.build.fingerprint]: [google/raven/raven:13/TQ1A.230205.002/9471150:user/release-keys]
[ro.vendor.build.id]: [TQ1A.230205.002]
[ro.vendor.build.security_patch]: [2023-02-05]
[ro.vendor.build.tags]: [release-keys]
[ro.vendor.build.type]: [user]
[ro.vendor.build.version.incremental]: [9471150]
[ro.vendor.build.version.release]: [13]
[ro.vendor.build.version.release_or_codename]: [13]
[ro.vendor.build.version.sdk]: [33]
[ro.vendor.product.cpu.abilist]: [arm64-v8a,armeabi-v7a,armeabi]
[ro.vendor.product.cpu.abilist32]: [armeabi-v7a,armeabi]
[ro.vendor.product.cpu.abilist64]: [arm64-v8a]
[ro.vendor_dlkm.build.date]: [Tue Jan 10 00:27:43 UTC 2023]
[ro.vendor_dlkm.build.date.utc]: [1673310463]
[ro.vendor_dlkm.build.fingerprint]: [google/raven/raven:13/TQ1A.230205.002/9471150:user/release-keys]
[ro.vendor_dlkm.build.id]: [TQ1A.230205.002]
[ro.vendor_dlkm.build.tags]: [release-keys]
[ro.vendor_dlkm.build.type]: [user]
[ro.vendor_dlkm.build.version.incremental]: [9471150]
[ro.vendor_dlkm.build.version.release]: [13]
[ro.vendor_dlkm.build.version.release_or_codename]: [13]
[ro.vendor_dlkm.build.version.sdk]: [33]
[ro.virtual_ab.compression.enabled]: [true]
[ro.virtual_ab.compression.xor.enabled]: [true]
[ro.virtual_ab.enabled]: [true]
[ro.virtual_ab.io_uring.enabled]: [true]
[ro.virtual_ab.userspace.snapshots.enabled]: [true]
[ro.vndk.version]: [33]
[ro.wifi.channels]: []
[ro.zygote]: [zygote64_32]
[security.perf_harden]: [1]
[selinux.restorecon_recursive]: [/data/misc_ce/0]
[service.sf.present_timestamp]: [1]
[servicemanager.ready]: [true]
[sys.boot.reason]: [shutdown,battery]
[sys.boot.reason.last]: [shutdown,battery]
[sys.boot_completed]: [1]
[sys.bootstat.first_boot_completed]: [1]
[sys.fuse.transcode_enabled]: [true]
[sys.init.perf_lsm_hooks]: [1]
[sys.oem_unlock_allowed]: [1]
[sys.rescue_boot_count]: [1]
[sys.sysctl.extra_free_kbytes]: [52650]
[sys.system_server.start_count]: [1]
[sys.system_server.start_elapsed]: [6948]
[sys.system_server.start_uptime]: [6948]
[sys.usb.config]: [adb]
[sys.usb.configfs]: [2]
[sys.usb.controller]: [dummy_udc.0]
[sys.usb.mtp.batchcancel]: [true]
[sys.usb.mtp.device_type]: [3]
[sys.use_memfd]: [false]
[sys.user.0.ce_available]: [true]
[sys.wifitracing.started]: [1]
[telephony.active_modems.max_count]: [2]
[vold.has_adoptable]: [0]
[vold.has_compress]: [1]
[vold.has_quota]: [1]
[vold.has_reserved]: [1]
[zygote.critical_window.minute]: [10]
```
</details>


---

## 2026-11-28 22:42 CST: Kernel cmdline, dmesg, IOMMU topology (via su, read-only)

- Repo commit: `20b772d` (+ uncommitted changes)
- System build: `Android/aosp_arm64/generic_arm64:14/UQ1A.240205.002/eng.headhe.20240301.203214:userdebug/test-keys`
- Actions: `adb shell su 0 ...` read-only (`cat`, `ls`, `dmesg`). No writes, no reboot. User approved su use.

### Summary
- `su 0` works: `uid=0(root) ... context=u:r:su:s0`.
- Kernel cmdline has `kvm-arm.mode=protected` (pKVM enabled from cmdline) and `swiotlb=noforce`, `log_buf_len=1024K`.
- bootconfig: `androidboot.hypervisor.version = "kvm.arm-protected"`, `protected_vm.supported = "1"`,
  `verifiedbootstate = "orange"`, `verifiedbooterror = "ERROR_VERIFICATION"`, `verifyerrorpart = "vbmeta"` (expected on an unlocked device with a non-stock system).
- **dmesg has no boot log**: the 1 MB ring buffer has wrapped (67427 lines, kernel time 9.9 s .. 19246 s, almost all
  watchdog / CPU hotplug / suspend noise). No pKVM, SysMMU, S2MPU, Mali or EdgeTPU lines. Getting the boot log needs a reboot
  (ask user) followed immediately by `su 0 dmesg`. Full dmesg was not saved (no useful content).

### IOMMU / S2MPU topology (verified from sysfs)
| Device | Driver | Translating IOMMU (`iommu` link) | Related S2MPU nodes |
|---|---|---|---|
| GPU `1c500000.mali` | `mali` | **none** (no `iommu`, no `iommu_group` link) | `20080000.s2mpu_g3d0` .. `200b0000.s2mpu_g3d3` |
| EdgeTPU `1ce00000.abrolhos` | `edgetpu_platform` | **`1cc40000.sysmmu`**, iommu_group 7 | `1cc60000.s2mpu` (next to its SysMMU) |

- 27 `samsung-sysmmu` instances in `/sys/class/iommu`, 8 iommu_groups, many `*.s2mpu` platform devices (driver `s2mpu`).
- Inference (not verified yet): the GPU translates addresses only with its own internal Mali MMU (page tables written by kbase)
  and is protected by S2MPU, which checks permissions but does not translate. If so, a GPU passed to a pVM would see guest
  physical addresses (GPA) in its page tables without any GPA->PA translation stage. The EdgeTPU sits behind a translating
  SysMMU, so a GPA->PA mapping could in principle be programmed there.

<details><summary>Raw: /proc/cmdline</summary>

```
stack_depot_disable=on kasan.stacktrace=off kvm-arm.mode=protected cgroup_disable=pressure cgroup.memory=nokmem rcupdate.rcu_expedited=1 rcu_nocbs=0-7 clocksource=arch_sys_counter root=/dev/ram0 firmware_class.path=/vendor/firmware reserve-fimc=0xffffff90f9fe0000 clk_ignore_unused loop.max_part=7 coherent_pool=4M no_console_suspend softlockup_panic=1 cgroup_disable=memory disable_dma32=on dyndbg="func alloc_contig_dump_pages +p" printk.devkmsg=on cma_sysfs.experimental=Y swiotlb=noforce at24.write_timeout=100 log_buf_len=1024K bootconfig console=null exynos_drm.panel_name=samsung-s6e3hc3 tcpci_max77759.conf_sbu=0 id_aa64mmfr1.vh=0  bootconfig
```
</details>

<details><summary>Raw: bootconfig, IOMMU sysfs, device links</summary>

```
### /proc/bootconfig
androidboot.boot_devices = "14700000.ufs"
androidboot.hardware = "raven"
androidboot.hardware.platform = "gs101"
androidboot.hardware.ddr = "12GB", "Micron", "LPDDR5", "ff05"
androidboot.hardware.ufs = "128GB", "SKHynix"
androidboot.hardware.sku = "GLU0G"
androidboot.hardware.radio.subtype = "0"
androidboot.hardware.color = "GLD"
androidboot.hardware.coo = "CN"
androidboot.debug_level = "0x4948"
androidboot.serialno = "1C291FDEE004KF"
androidboot.bootreason = "reboot", "uvlo", "pmic", "main"
androidboot.force_normal_boot = "1"
androidboot.slot_suffix = "_b"
androidboot.revision = "MP1.0"
androidboot.ddr_info = "Micron"
androidboot.ddr_size = "12GB"
androidboot.dtbo_idx = "11"
androidboot.ramdump = "disabled"
androidboot.bootloader = "slider-1.2-9152140"
androidboot.theme = "1"
androidboot.secure_boot = "PRODUCTION"
androidboot.wificountrycode = "00"
androidboot.verifiedbootstate = "orange"
androidboot.verifiedbooterror = "ERROR_VERIFICATION"
androidboot.verifyerrorpart = "vbmeta"
androidboot.cdt_hwid = "0x00020206000100000100000000000000"
androidboot.bootdevice = "14700000.ufs"
androidboot.hw.soc.rev = "3"
androidboot.hw.soc.id = "0b8d8e5576d0"
androidboot.primary_panel_drv = "panel-samsung-s6e3hc3"
androidboot.hypervisor.version = "kvm.arm-protected"
androidboot.hypervisor.vm.supported = "1"
androidboot.hypervisor.protected_vm.supported = "1"
androidboot.boottime = "0BLE:44", "1BLL:3", "1BLE:1176", "2BLL:32", "2BLE:2439", "3BLL:20", "3BLE:1114", "SW:0", "KL:19", "KD:0", "ODT:13", "AVB:22", "FWL:153"
### /sys/class/iommu
1a090000.sysmmu
1a510000.sysmmu
1a540000.sysmmu
1a880000.sysmmu
1ad00000.sysmmu
1b080000.sysmmu
1b780000.sysmmu
1b7b0000.sysmmu
1b7e0000.sysmmu
1baa0000.sysmmu
1bad0000.sysmmu
1bb00000.sysmmu
1bc70000.sysmmu
1bca0000.sysmmu
1bcd0000.sysmmu
1bd00000.sysmmu
1bd30000.sysmmu
1c100000.sysmmu
1c110000.sysmmu
1c120000.sysmmu
1c660000.sysmmu
1c690000.sysmmu
1c710000.sysmmu
1c870000.sysmmu
1c8a0000.sysmmu
1ca40000.sysmmu
1cc40000.sysmmu
### iommu_groups count
8
### platform devices: sysmmu / s2mpu / gpu / tpu
100b0000.TPU
102b0000.s2mpu
11070000.s2mpu
11880000.s2mpu
14480000.s2mpu
17040000.s2mpu
17462900.pd-tpu
17590000.s2mpu
1a090000.sysmmu
1a510000.sysmmu
1a520000.s2mpu
1a540000.sysmmu
1a550000.s2mpu
1a880000.sysmmu
1a8a0000.s2mpu
1ad00000.sysmmu
1ad20000.s2mpu
1b080000.sysmmu
1b0a0000.s2mpu
1b780000.sysmmu
1b7a0000.s2mpu
1b7b0000.sysmmu
1b7d0000.s2mpu
1b7e0000.sysmmu
1b800000.s2mpu
1baa0000.sysmmu
1bac0000.s2mpu
1bad0000.sysmmu
1baf0000.s2mpu
1bb00000.sysmmu
1bb20000.s2mpu
1bc70000.sysmmu
1bc90000.s2mpu
1bca0000.sysmmu
1bcc0000.s2mpu
1bcd0000.sysmmu
1bcf0000.s2mpu
1bd00000.sysmmu
1bd20000.s2mpu
1bd30000.sysmmu
1bd50000.s2mpu
1c100000.sysmmu
1c110000.sysmmu
1c120000.sysmmu
1c160000.s2mpu
1c170000.s2mpu
1c180000.s2mpu
1c500000.mali
1c660000.sysmmu
1c680000.s2mpu
1c690000.sysmmu
1c6b0000.s2mpu
1c710000.sysmmu
1c730000.s2mpu
1c870000.sysmmu
1c890000.s2mpu
1c8a0000.sysmmu
1c8c0000.s2mpu
1ca40000.sysmmu
1ca60000.s2mpu
1cc40000.sysmmu
1cc60000.s2mpu
1ce00000.abrolhos
20080000.s2mpu_g3d0
20090000.s2mpu_g3d1
200a0000.s2mpu_g3d2
200b0000.s2mpu_g3d3
20c70000.s2mpu
abrolhos
dbgdev-pd-tpu
iommu_group_tpu
trusty:faceauth_tpu_dma_heap
### drivers
edgetpu_platform
mali
mali-mgm
mali-pcm
s2mpu
samsung-sysmmu
sysmmu-group
### 1c500000.mali
lrwxrwxrwx  1 root root    0 2024-03-04 04:29 driver -> ../../../bus/platform/drivers/mali
lrwxrwxrwx  1 root root    0 2024-03-04 04:29 supplier:genpd:genpd:0:1c500000.mali -> ../../virtual/devlink/genpd:genpd:0:1c500000.mali--platform:1c500000.mali
lrwxrwxrwx  1 root root    0 2024-03-04 04:29 supplier:genpd:genpd:1:1c500000.mali -> ../../virtual/devlink/genpd:genpd:1:1c500000.mali--platform:1c500000.mali
lrwxrwxrwx  1 root root    0 2024-03-04 04:29 supplier:platform:17461e00.pd-g3d -> ../../virtual/devlink/platform:17461e00.pd-g3d--platform:1c500000.mali
lrwxrwxrwx  1 root root    0 2024-03-04 04:29 supplier:platform:17462000.pd-embedded_g3d -> ../../virtual/devlink/platform:17462000.pd-embedded_g3d--platform:1c500000.mali
supplier:genpd:genpd:0:1c500000.mali
supplier:genpd:genpd:1:1c500000.mali
supplier:platform:17461e00.pd-g3d
supplier:platform:17462000.pd-embedded_g3d
### 1ce00000.abrolhos
ls: /sys/bus/platform/devices/1ce00000.abrolhos/: Permission denied
### s2mpu_g3d0 consumers
driver_override
### 1ce00000.abrolhos (su)
lrwxrwxrwx 1 root   root      0 2024-03-04 04:29 driver -> ../../../bus/platform/drivers/edgetpu_platform
lrwxrwxrwx 1 root   root      0 2024-03-04 04:29 iommu -> ../1cc40000.sysmmu/iommu/1cc40000.sysmmu
lrwxrwxrwx 1 root   root      0 2024-03-04 04:29 iommu_group -> ../../../kernel/iommu_groups/7
lrwxrwxrwx 1 root   root      0 2024-03-04 04:29 supplier:platform:1cc40000.sysmmu -> ../../virtual/devlink/platform:1cc40000.sysmmu--platform:1ce00000.abrolhos
### DT: mali iommus / s2mpu props
G3D@100B0000
abrolhos@1CE00000
dbgdev-pd-embedded_g3d
dbgdev-pd-g3d
mali@1C500000
pd-embedded_g3d@17462000
pd-g3d@17461E00
s2mpu_g3d0
s2mpu_g3d1
s2mpu_g3d2
s2mpu_g3d3
```
</details>


---

## 2026-11-28 22:54 CST: Accelerator software stack and GSA (via su, read-only)

- Repo commit: `71bff5c` (+ uncommitted changes)
- System build: unchanged (see first entry)
- Actions: `adb shell su 0 ...` read-only (`ls`, `cat`, `find`). No writes.

### Summary
- GPU: `gpuinfo` = **Mali-G78 20 cores r0p1 0x9202**. No Mali firmware file found under `/vendor` or `/odm`.
  Userspace is closed Android blobs: `/vendor/lib64/egl/libGLES_mali.so`, `/vendor/lib64/hw/vulkan.mali.so`.
- EdgeTPU (`abrolhos`): firmware **`/vendor/firmware/google/edgetpu-abrolhos.fw`**. Its only supplier link is `1cc40000.sysmmu`.
  Closed userspace: `libdarwinn_hal.so`, `libedgetpu_client.google.so`, `libedgetpu_tflite_compiler.so`,
  NNAPI HAL `android.hardware.neuralnetworks@service-darwinn-aidl` (running), `vendor.google.edgetpu_vendor_service` (stopped).
  An ARM NN NNAPI HAL is also running: `android.hardware.neuralnetworks@1.3-service-armnn`.
- GSA: platform device `17c90000.gsa-ns` (+ `gsa_gsc@0`), drivers `gsa`, `gsa-gsc`, `sjtag_gsa`.

<details><summary>Raw output</summary>

```
### date
2026-11-28 22:54 CST
### gsa devices/drivers
17c90000.gsa-ns
17c90000.gsa-ns:gsa_gsc@0
sjtag_gsa
gsa
gsa-gsc
### /vendor/firmware (tpu/mali/gsa)
### mali gpuinfo
Mali-G78 20 cores r0p1 0x9202
### edgetpu sysfs
abrolhos
edgetpu-soc
ls: /sys/class/edgetpu/abrolhos/: Permission denied
### tpu-related HAL services
[init.svc.edgetpu_logging]: [running]
[init.svc.edgetpu_vendor_service]: [stopped]
[init.svc.hal_neuralnetworks_darwinn]: [running]
[init.svc.neuralnetworks_hal_service_armnn]: [running]
### abrolhos supplier links (gsa?)
supplier:platform:1cc40000.sysmmu
### find tpu/mali firmware & libs
/vendor/etc/init/android.hardware.neuralnetworks@service-darwinn-aidl.rc
/vendor/etc/init/vendor.google.edgetpu_vendor_service@1.0-service.rc
/vendor/etc/init/android.hardware.edgetpu.logging@service-edgetpu-logging.rc
/vendor/etc/vintf/manifest/vendor.google.edgetpu_vendor_service@1.0-service.xml
/vendor/etc/vintf/manifest/android.hardware.neuralnetworks@service-darwinn-aidl.xml
/vendor/lib/libedgetpu_client.google.so
/vendor/lib/libedgetpu_util.so
/vendor/bin/hw/android.hardware.neuralnetworks@service-darwinn-aidl
/vendor/bin/hw/android.hardware.edgetpu.logging@service-edgetpu-logging
/vendor/bin/hw/vendor.google.edgetpu_vendor_service@1.0-service
/vendor/firmware/google/edgetpu-abrolhos.fw
/vendor/lib64/com.google.edgetpu_app_service-V2-ndk.so
/vendor/lib64/com.google.edgetpu_vendor_service-V2-ndk.so
/vendor/lib64/libdarwinn_hal.so
/vendor/lib64/libedgetpu_client.google.so
/vendor/lib64/libedgetpu_tflite_compiler.so
/vendor/lib64/libedgetpu_util.so
### neuralnetworks HAL binaries
android.hardware.neuralnetworks@1.3-service-armnn
android.hardware.neuralnetworks@service-darwinn-aidl
### mali userspace
libGLES_mali.so
vulkan.mali.so
```
</details>
