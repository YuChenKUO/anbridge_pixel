# Flash log (Pixel 6 Pro, raven, serial ends ...04KF)

Every flash or device-state change, newest last. Entry header: local time (timezone) and repo commit.

---

## 2026-11-29 13:40 CST: flash stock AP2A.240905.003.F1 (Android 14, android-14.0.0_r73), step by step

- Repo commit: `5fcd410` (+ uncommitted changes)
- Image: `raven-ap2a.240905.003.f1-factory-c3298655.zip`, SHA-256 `c329865565a3ebf04b17a8005e388da7e237a79644b86fba4451bd7cdbd8966e`, extracted to `E:\pixel\images\raven-ap2a.240905.003.f1\`.
- Plan and reasons: `docs/device/flash-plan-android14.md` §5a. Pre-flash `getvar all`: `docs/device/device-state-log.md` (13:33 entry).
- Commands are run by the user with `!` (the agent's flash commands are blocked by Claude Code auto mode); the agent runs reboots and read-only checks.

### Step 1: bootloader -> slot b (user ran it)
```
fastboot flash bootloader bootloader-raven-slider-14.5-12088207.img
```
- Result: OKAY (3.9 s). Wrote `ufs`, `partition:0..3`, `bl1_b pbl_b bl2_b abl_b bl31_b tzsw_b gsa_b ldfw_b`, then "Loading sideload ufsfwupdate".
- Harmless messages before the write: `fetch:super ... Invalid command` (fastboot 37 tries to read super; the old bootloader does not support `fetch`), "skip copying bootloader_b image avb footer".

<details><summary>raw output</summary>

```
Fetching super (offset=0, size=100000)             FAILED (fetch:super:0x00000000:0x00100000 request failed: remote: 'Invalid command fetch:super:0x00000000:0x00100000')
Failed to fetch first 1048576 bytes of super partition
Warning: skip copying bootloader_b image avb footer (bootloader_b partition size: 0, bootloader_b image size: 14125140).
Sending 'bootloader_b' (13794 KB)                  OKAY [  0.345s]
Writing 'bootloader_b'                             (bootloader) Flashing pack version slider-14.5-12088207
(bootloader) flashing platform gs101
(bootloader) Validating partition ufs
(bootloader) Validating partition partition:0
(bootloader) Validating partition partition:1
(bootloader) Validating partition partition:2
(bootloader) Validating partition partition:3
(bootloader) Validating partition bl1_b
(bootloader) Validating partition pbl_b
(bootloader) Validating partition bl2_b
(bootloader) Validating partition abl_b
(bootloader) Validating partition bl31_b
(bootloader) Validating partition tzsw_b
(bootloader) Validating partition gsa_b
(bootloader) Validating partition ldfw_b
(bootloader) Flashing partition ufs
(bootloader) Flashing partition partition:0
(bootloader) Flashing partition partition:1
(bootloader) Flashing partition partition:2
(bootloader) Flashing partition partition:3
(bootloader) Flashing partition bl1_b
(bootloader) Flashing partition pbl_b
(bootloader) Flashing partition bl2_b
(bootloader) Flashing partition abl_b
(bootloader) Flashing partition bl31_b
(bootloader) Flashing partition tzsw_b
(bootloader) Flashing partition gsa_b
(bootloader) Flashing partition ldfw_b
(bootloader) Loading sideload ufsfwupdate
OKAY [  3.566s]
Finished. Total time: 3.928s
```
</details>

### Step 2: reboot-bootloader + check (13:45 CST, agent)
- `version-bootloader: slider-14.5-12088207` (OK), `version-baseband: g5123b-107485-221101-B-9242015` (old, expected), `current-slot: b`, `unlocked: yes`.
- `slot-successful:b: no` (was yes; reset by flashing, expected to be set again after Android boots [I]), `slot-unbootable:b: no`.

### Step 3: radio -> slot b (user ran it)
```
fastboot flash radio radio-raven-g5123b-135085-240517-b-11857288.img
```
- Result: OKAY (2.8 s). "Flashing pack version g5123b-135085-240517-M-11857288", "Flashing partition modem_b".
- The `fetch:super` message changed to `'Fetching restricted partition: super is not allowed'` (new bootloader knows `fetch`). Harmless.

<details><summary>raw output</summary>

```
Fetching super (offset=0, size=100000)             FAILED (fetch:super:0x00000000:0x00100000 request failed: remote: 'Fetching restricted partition: super is not allowed')
Failed to fetch first 1048576 bytes of super partition
Warning: skip copying radio_b image avb footer (radio_b partition size: 0, radio_b image size: 97566860).
Sending 'radio_b' (95280 KB)                       OKAY [  2.384s]
Writing 'radio_b'                                  (bootloader) Flashing pack version g5123b-135085-240517-M-11857288
(bootloader) Flashing partition modem_b
OKAY [  0.371s]
Finished. Total time: 2.798s
```
</details>

### Step 4: reboot-bootloader + check (13:46 CST, agent)
- `version-bootloader: slider-14.5-12088207`, `version-baseband: g5123b-135085-240517-B-11857288` (OK), `current-slot: b`, `unlocked: yes`.
- Battery: `battery-soc: 0 %` but `battery-soc-ok: yes`, `battery-voltage: 4366 mV` (was 97 % / 4393 mV before). Likely the new bootloader's gauge reading right after reboot [I]; voltage shows the battery is near full.

### Step 5: `fastboot -w update image-raven-ap2a.240905.003.f1.zip` (user ran it, ~13:50 CST)
- Result: exit code 0, "Finished. Total time: 169.133s", then "Rebooting".
- android-info checks passed: `version-baseband`, `product`, `version-bootloader` OKAY. "Setting current slot to 'b'".
- Written (all OKAY): `boot_b`, `dtbo_b`, `pvmfw_b`, `vendor_boot_b`, `vbmeta_b`, `vbmeta_system_b`, `vbmeta_vendor_b`;
  `super` as 20 sparse chunks from the bootloader (no fastbootd stage). liblp: `system_b`, `system_ext_b`, `product_b`, `vendor_b`, `vendor_dlkm_b` created, `system_a` = 16,801,792 B (system_other).
- Erased `userdata` and `metadata` ("not automatically formatting ... raw not supported"; Android formats them on first boot [I]). "wipe task partition not found: cache" (no cache partition on raven).
- `pvmfw_a` not written (still the old U-Boot pvmfw).
- fastboot extracted images to the Windows temp dir during the run; C: free space afterwards still 25 G (temp files removed).

<details><summary>raw output (repeated "Sending sparse 'super' n/20" / "Writing 'super'" lines removed; all were OKAY)</summary>

```
--------------------------------------------
Bootloader Version...: slider-14.5-12088207
Baseband Version.....: g5123b-135085-240517-B-11857288
Serial Number........: 1C291FDEE004KF
--------------------------------------------
extracting android-info.txt (0 MB) to RAM...
Checking 'version-baseband'                        OKAY [  0.000s]
Checking 'product'                                 OKAY [  0.000s]
Checking 'version-bootloader'                      OKAY [  0.000s]
Setting current slot to 'b'                        OKAY [  0.120s]
extracting fastboot-info.txt (0 MB) to RAM...
extracting super_empty.img (0 MB) to RAM...
extracting super_empty.img (0 MB) to disk... took 0.001s
extracting system.img (953 MB) to disk... took 3.503s
extracting system_ext.img (269 MB) to disk... took 0.986s
extracting product.img (3061 MB) to disk... took 11.051s
extracting vendor.img (562 MB) to disk... took 2.088s
extracting vendor_dlkm.img (46 MB) to disk... took 0.126s
extracting system_other.img (16 MB) to disk... took 0.064s
extracting super_empty.img (0 MB) to RAM...
Fetching super (offset=0, size=100000)             FAILED (fetch:super:0x00000000:0x00100000 request failed: remote: 'Fetching restricted partition: super is not allowed')
Failed to fetch first 1048576 bytes of super partition
extracting boot.img (64 MB) to disk... took 0.151s
archive does not contain 'boot.sig'
extracting super_empty.img (0 MB) to RAM...
Sending 'boot_b' (65536 KB)                        OKAY [  1.625s]
Writing 'boot_b'                                   OKAY [  0.293s]
extracting super_empty.img (0 MB) to RAM...
Fetching super (offset=0, size=100000)             FAILED (fetch:super:0x00000000:0x00100000 request failed: remote: 'Fetching restricted partition: super is not allowed')
Failed to fetch first 1048576 bytes of super partition
extracting dtbo.img (16 MB) to disk... took 0.017s
archive does not contain 'dtbo.sig'
extracting super_empty.img (0 MB) to RAM...
Sending 'dtbo_b' (16384 KB)                        OKAY [  0.391s]
Writing 'dtbo_b'                                   OKAY [  0.077s]
extracting super_empty.img (0 MB) to RAM...
Fetching super (offset=0, size=100000)             FAILED (fetch:super:0x00000000:0x00100000 request failed: remote: 'Fetching restricted partition: super is not allowed')
Failed to fetch first 1048576 bytes of super partition
extracting pvmfw.img (1 MB) to disk... took 0.008s
archive does not contain 'pvmfw.sig'
extracting super_empty.img (0 MB) to RAM...
Sending 'pvmfw_b' (1024 KB)                        OKAY [  0.028s]
Writing 'pvmfw_b'                                  OKAY [  0.008s]
extracting super_empty.img (0 MB) to RAM...
Fetching super (offset=0, size=100000)             FAILED (fetch:super:0x00000000:0x00100000 request failed: remote: 'Fetching restricted partition: super is not allowed')
Failed to fetch first 1048576 bytes of super partition
extracting vendor_boot.img (64 MB) to disk... took 0.304s
archive does not contain 'vendor_boot.sig'
extracting super_empty.img (0 MB) to RAM...
Sending 'vendor_boot_b' (65536 KB)                 OKAY [  1.612s]
Writing 'vendor_boot_b'                            OKAY [  0.240s]
extracting super_empty.img (0 MB) to RAM...
Fetching super (offset=0, size=100000)             FAILED (fetch:super:0x00000000:0x00100000 request failed: remote: 'Fetching restricted partition: super is not allowed')
Failed to fetch first 1048576 bytes of super partition
extracting vbmeta.img (0 MB) to disk... took 0.001s
archive does not contain 'vbmeta.sig'
extracting super_empty.img (0 MB) to RAM...
Sending 'vbmeta_b' (8 KB)                          OKAY [  0.001s]
Writing 'vbmeta_b'                                 OKAY [  0.003s]
extracting super_empty.img (0 MB) to RAM...
Fetching super (offset=0, size=100000)             FAILED (fetch:super:0x00000000:0x00100000 request failed: remote: 'Fetching restricted partition: super is not allowed')
Failed to fetch first 1048576 bytes of super partition
extracting vbmeta_system.img (0 MB) to disk... took 0.001s
archive does not contain 'vbmeta_system.sig'
extracting super_empty.img (0 MB) to RAM...
Sending 'vbmeta_system_b' (4 KB)                   OKAY [  0.001s]
Writing 'vbmeta_system_b'                          OKAY [  0.003s]
extracting super_empty.img (0 MB) to RAM...
Fetching super (offset=0, size=100000)             FAILED (fetch:super:0x00000000:0x00100000 request failed: remote: 'Fetching restricted partition: super is not allowed')
Failed to fetch first 1048576 bytes of super partition
extracting vbmeta_vendor.img (0 MB) to disk... took 0.001s
archive does not contain 'vbmeta_vendor.sig'
extracting super_empty.img (0 MB) to RAM...
Sending 'vbmeta_vendor_b' (4 KB)                   OKAY [  0.001s]
Writing 'vbmeta_vendor_b'                          OKAY [  0.002s]
Erasing 'userdata'                                 OKAY [  0.482s]
Erase successful, but not automatically formatting.
File system type raw not supported.
Erasing 'metadata'                                 OKAY [  0.008s]
Erase successful, but not automatically formatting.
File system type raw not supported.
Erasing 'userdata'                                 OKAY [  0.389s]
Erase successful, but not automatically formatting.
File system type raw not supported.
wipe task partition not found: cache
Erasing 'metadata'                                 OKAY [  0.007s]
Erase successful, but not automatically formatting.
File system type raw not supported.
Rebooting                                          OKAY [  0.000s]
Finished. Total time: 169.133s
[liblp] Partition system_b will resize from 0 bytes to 999452672 bytes
[liblp] Partition system_ext_b will resize from 0 bytes to 282521600 bytes
[liblp] Partition product_b will resize from 0 bytes to 3210502144 bytes
[liblp] Partition vendor_b will resize from 0 bytes to 589533184 bytes
[liblp] Partition vendor_dlkm_b will resize from 0 bytes to 49057792 bytes
[liblp] Partition system_a will resize from 0 bytes to 16801792 bytes

[exited with code 0]
```
</details>

---

## 2026-12-02 20:10 CST: step 6 (bootloader/radio to slot a) + enable pKVM

- Repo commit: `5fcd410` (+ uncommitted changes)
- User ok for steps a-g (flash-plan §5a step 6 + `fastboot oem pkvm enable`).
- Pre-check over adb (20:09): fingerprint still `google/raven/raven:14/AP2A.240905.003.F1/12235381:user/release-keys` (no OTA), `settings get global ota_disable_automatic_update` = `1`.

### a/b: `adb reboot bootloader` + checks (agent)
- `current-slot: b`, `slot-successful:b: yes`, `slot-unbootable:b: no`, `slot-retry-count:b: 2`, `slot-successful:a: no`, `slot-unbootable:a: no`
- `unlocked: yes`, `version-bootloader: slider-14.5-12088207`, `version-baseband: g5123b-135085-240517-B-11857288`, `battery-soc-ok: yes`, `battery-voltage: 4302 mV`
- Gate passed (slot b marked successful after the AP2A boot).

### c: `fastboot --slot=other flash bootloader bootloader-raven-slider-14.5-12088207.img` (user ran it)
- Result: OKAY (3.5 s). Target `bootloader_a`; wrote `ufs`, `partition:0..3`, `bl1_a pbl_a bl2_a abl_a bl31_a tzsw_a gsa_a ldfw_a`, "Loading sideload ufsfwupdate".
- Same harmless `fetch:super ... not allowed` and "skip copying bootloader_a image avb footer" messages as in step 1.
- Read-only check after: `current-slot: b` (unchanged), `slot-successful:b: yes`.

### d: `fastboot --slot=other flash radio radio-raven-g5123b-135085-240517-b-11857288.img` (user ran it)
- Result: OKAY (2.8 s). Target `radio_a`; "Flashing pack version g5123b-135085-240517-M-11857288", "Flashing partition modem_a".
- Read-only check after: `current-slot: b`, `slot-successful:b: yes`.
- Both slots now have bootloader `slider-14.5-12088207` and radio `g5123b-135085-240517-B-11857288` (AGENTS.md §2 rule 6).

### e: `fastboot oem pkvm enable` (user ran it)
```
(bootloader) pKVM is enabled (fastboot=enabled misc=auto)
OKAY [  0.039s]
```

### f/g: `getvar current-slot` (= b), `fastboot reboot` (agent, 20:12 CST)
- Booted in ~25 s, `sys.boot_completed=1`, slot `_b`, fingerprint unchanged.
- pKVM on: `ro.boot.hypervisor.vm.supported=1`, `protected_vm.supported=1`, `version=kvm.arm-protected`, `/dev/kvm` present. Details in device-state-log.md (2026-12-02 20:13).

### Final state
- Both slots: bootloader `slider-14.5-12088207`, radio `g5123b-135085-240517-B-11857288`.
- Slot b (active, successful): AP2A.240905.003.F1 user build, new `pvmfw_b`. Slot a: only `system_other`, old `pvmfw_a`, not bootable for Android.
- Unlocked; pKVM enabled.
