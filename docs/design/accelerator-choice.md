# Accelerator choice for pVM passthrough on gs101: GPU vs EdgeTPU

Status: discussion (not decided). Log of updates at the bottom.
Labels: **[V-dev]** verified on device, **[V-src]** verified in source code, **[V-paper]** verified in paper text, **[I]** inference / to verify.

## 1. What ASGARD needs from the platform

| ASGARD requirement | Paper text |
|---|---|
| Every DMA-capable peripheral is behind an IOMMU controlled by EL2 | §II-B: "pKVM requires all DMA-capable peripherals in an SoC to be placed behind an IOMMU"; §III-B: accelerator "behind a dedicated IOMMU" [V-paper] |
| INV1: TEEvisor exclusively controls Stage-2, all IOMMUs and their page tables | §IV-A "Exclusive Stage-2 & IOMMU Control" [V-paper] |
| INV2: protected DMA path; only the accelerator's IOMMU maps enclave pages | §IV-A "Establishing Protected I/O Paths" [V-paper] |
| INV3: trustworthy reset; TEEvisor owns the reset interface from secure boot; reset may need to "reload the authentic firmware" | §IV-A "Trustworthy Reset Control" [V-paper] |
| GPA->PA translation by the IOMMU: guest uses identity IOVA = GPA; TEEvisor IOMMU translates GPA -> PA; no IOMMU interface exposed to the guest | §IV-B "Coarse-Grained IOMMU Control" [V-paper] |
| Power/clock delegated to the host ("resource management rather than resource isolation"); safe because IOMMU and peripheral share a power domain | §IV-B "Unprivileged IOMMU Power and Clock Management" [V-paper] |
| Host can always reclaim the accelerator; TEEvisor wipes pages and resets before host access | §IV-A "Secure Accelerator Reclamation" [V-paper] |
| Interrupts go through the host; suppression = availability loss; rogue interrupts = small integrity risk | §IV-C, §VI-A "Attacks by Raising Rogue NPU Interrupts" [V-paper] |
| Unmodified, proprietary accelerator stack runs inside a Linux guest (RKNN runtime) | §IV-A, §IV-B, §V [V-paper] |

AnBridge §III-A/B: DoS is out of scope; "the availability of the pVMs is delegated to the host" [V-paper].

## 2. gs101 facts

### GPU (Mali-G78 MP20)
- No translating IOMMU in front of the GPU: no `iommu`/`iommu_group` link, no `iommus` DT property [V-dev].
- Four S2MPUs `s2mpu_g3d0..3`, compatible `google,s2mpu`, no platform driver bound [V-dev]; the kernel exports `pkvm_iommu_s2mpu_register` [V-dev]. These S2MPUs are controlled by pKVM at EL2 [I, strong].
- pKVM EL2 S2MPU driver exists in ACK `android13-5.10`: `arch/arm64/kvm/hyp/nvhe/iommu/s2mpu.c` [V-src]:
  - permission-only on physical addresses (R/W bits), no translation; 1 GiB regions, 4 KiB granule SMPT, 8 VIDs;
  - one static `host_mpt` mirroring host stage-2 (`host_stage2_idmap_*` hooks); **no per-VM / device-assignment support**;
  - reset state blocks all DMA; on suspend hyp sets blocking; host must call the resume HVC before DMA.
- Host registration hands the S2MPU MMIO to EL2: `nvhe/iommu.c` unmaps it from host stage-2 [V-src].
- No GPU firmware file on the device [V-dev]. G78 is a job-manager GPU without firmware [I, to verify against kbase source].
- Userspace: closed Android blobs `libGLES_mali.so`, `vulkan.mali.so` [V-dev]. Mesa Panfrost lists Valhall v9 = G57, G68 (GLES 3.1, OpenCL 3.0 via Rusticl); **G78 is not listed** [V-src: Mesa docs].

### EdgeTPU (abrolhos)
- Behind `1cc40000.sysmmu` (iommu_group 7) [V-dev]. The SysMMU is programmed by the host EL1 driver `drivers/iommu/samsung-iommu.c` (allocates its own page tables, writes the FLPT base register, no hypercalls) [V-src]. So it is not EL2-controlled today.
- Firmware `edgetpu-abrolhos.fw` [V-dev], loaded into a DT carveout by the host and authenticated by GSA: `gsa_load_tpu_fw_image()`, then `gsa_send_tpu_cmd(GSA_TPU_START)`; shutdown via `GSA_TPU_SHUTDOWN`; power via ACPM `exynos_acpm_set_rate()` [V-src: abrolhos-firmware.c, abrolhos-pm.c].
- Firmware runs on a separate control core and bypasses the IOMMU: "There is no IOVA in Abrolhos, since firmware the IOMMU is bypassed and the only translation in effect is the one done by instruction remap registers" [V-src].
- Userspace fully closed and Android-only: `libdarwinn_hal.so`, `libedgetpu_tflite_compiler.so`, NNAPI HAL `android.hardware.neuralnetworks@service-darwinn-aidl` (a running service) [V-dev].

## 3. Discussion points

### 3.1 Host-mediated GSA (TPU)
- Availability: acceptable. Both papers give availability to the host (AnBridge §III-B; ASGARD §IV-A reclamation, §IV-B power/clock).
- Not only availability:
  1. INV3 needs a reset the host cannot skip or fake. If the only TPU reset path is host -> GSA, the host can skip it and then reclaim a TPU with residual state. Fix: EL2 talks to GSA itself (GSA mailbox owned by EL2 and filtered, because the host also uses GSA for other things) -> larger TCB [I].
  2. Firmware code and data live in a host-memory carveout and the firmware bypasses the IOMMU [V-src]. While the pVM uses the TPU, the firmware's data area is host-readable unless the carveout is moved to EL2/pVM ownership [I].
  3. Iago-style replies: ASGARD's hypercalls avoid this because they are "fully handled by the TEEvisor, and not passed to the REEvisor" (§VI-A). A host GSA proxy reintroduces it [V-paper + I].

### 3.2 Closed userspace
- ASGARD itself runs the proprietary RKNN runtime in the guest, so closed code alone does not block the approach [V-paper]. Its cost in ASGARD: no custom execution plans, so models had to be partitioned statically (§V) [V-paper].
- Real problems on Pixel [I]:
  - Pixel blobs are Android (bionic) libraries, and the TPU path goes through Android HAL services; AnBridge's guest is Linux.
  - A blob is tied to one kernel-driver UAPI version.
  - We cannot change or audit them.
- GPU has a possible open path: guest uses upstream `drm/panfrost` + Mesa (GLES 3.1 / OpenCL via Rusticl) instead of kbase + blobs. G78 support is not confirmed [to verify].

### 3.3 S2MPU-only GPU vs ASGARD's IOMMU
- Same as ASGARD: EL2 already owns the GPU's DMA protection unit (INV1 already holds for the GPU) [V-src/V-dev]. Its reset-to-block state removes ASGARD's power-domain bypass concern [V-src].
- To add: per-assignment S2MPU view for `s2mpu_g3d*`: allow pVM-owned pages, deny host pages (also protects the host from the guest). Today only one `host_mpt` exists [V-src].
- Missing compared to ASGARD: no GPA->PA translation. The Mali GPU's own MMU (page tables written by the driver) outputs physical addresses directly [I, Mali MMU, to verify in kbase].
  ASGARD's "identity IOVA = GPA in the guest + IOMMU translates" cannot be used.
- Options [I]:
  - A. GPA == PA: back the pVM's memory with a contiguous physical region mapped at IPA == PA. Unmodified drivers; needs crosvm + pKVM memory changes.
  - B. Paravirtual: the guest GPU driver asks EL2 for PA of its own (pinned) pages and writes PAs into GPU page tables. Safety comes from S2MPU (GPU can only reach pVM pages). Small read-only hypercall; driver change in open-source kernel code only.
  - C. Shadow GPU page tables in EL2 (trap MMU register writes). Large TCB; against ASGARD's coarse-grained principle.

## 4. Current recommendation
GPU. The TPU problems (GSA reset path, firmware in host memory bypassing the IOMMU, Android-only closed stack) depend on components we cannot change. The GPU problem (no translation) is a design problem we can solve in pKVM + the guest driver.

## 5. Verified follow-ups (2026-11-28 23:20)

### 5.1 Mali kbase on gs101 (kernel/google-modules/gpu, branch android-gs-raviole-5.10-android14)
- **JM build**: `Kbuild` enables CSF only `ifneq ($(CONFIG_SOC_GS101),y)`, else `MALI_USE_CSF ?= 0`; `MALI_RELEASE_NAME ?= '"r38p1-01eac0"'` [V-src]. On device: 0 `kbase_csf_` symbols, JM symbols present [V-dev]. The CSF firmware path is only compiled for CSF [V-src].
- **GPU MMU** (`gpu/mali_kbase_gpu_regmap.h`, `mmu/mali_kbase_mmu_hw_direct.c`, `mmu/mali_kbase_mmu_mode_aarch64.c`) [V-src]:
  - 16 address spaces `MMU_AS0 0x400 .. MMU_AS15 0x7C0`; per-AS `AS_TRANSTAB` (0x00), `AS_MEMATTR` (0x08), `AS_COMMAND` (0x18), `AS_TRANSCFG` (0x30); commands UPDATE/LOCK/UNLOCK/FLUSH_PT/FLUSH_MEM.
  - Format `AS_TRANSCFG_ADRMODE_AARCH64_4K`; `MMU_HW_OUTA_BITS 40`.
  - `kbase_mmu_hw_configure()` writes `transtab` into AS_TRANSTAB, then `AS_COMMAND_UPDATE`.
  - Root table: `pgd = page_to_phys(p)`; leaf `entry_set_ate(..., phy, ...)` ORs `as_phys_addr_t(phy)`; table `entry_set_pte`: `(phy & PAGE_MASK) | ENTRY_ACCESS_BIT | ENTRY_IS_PTE`. **All are raw physical addresses.**
  - Pages: `kbase_mem_alloc_page()` uses `dma_map_page()` then `WARN_ON(dma_addr != page_to_phys(p))`, so the driver assumes DMA address == PA.
- **Reset**: `GPU_COMMAND` at 0x030; `GPU_COMMAND_SOFT_RESET 0x01` ("Stop all external bus interfaces, and then reset the entire GPU"), `GPU_COMMAND_HARD_RESET 0x02`, IRQ bit `RESET_COMPLETED (1 << 8)` (`gpu/backend/mali_kbase_gpu_regmap_jm.h`) [V-src]. Pixel platform: `.hardware_reset_callback = gpu_pm_hw_reset`, which power-cycles the "top" domain ("GPU state loss is intended") (`platform/pixel/pixel_gpu_power.c`) [V-src]. Where `kbase_pm_do_reset` writes GPU_COMMAND was not found in the readable part [not verified].
- **IRQs** `JOB`, `MMU`, `GPU`; power domains `top`, `cores` [V-dev, V-src `assign_irqs`, `GPU_PM_DOMAIN_NAMES`].

### 5.2 Open-source userspace for G78
- Upstream `drm/panfrost` `gpu_models[]`: G57 (0x9001, 0x9003, 0x9093), G68 (0x9004); **no G78** [V-src: raw.githubusercontent.com/torvalds/linux/master/drivers/gpu/drm/panfrost/panfrost_gpu.c].
- Mesa docs table: v9 = G57, G68 only [V-src]. Android Mesa mirror `pan_props.c` (main): G57 0x9091/0x9093, no G78; device reports `0x9202` [V-src, V-dev].
- Conclusion: G78 is **not supported** by Panfrost/Mesa today. An open stack would need adding G78 support ourselves. Otherwise the guest must use kbase + Arm userspace blobs.
- TFLite GPU delegate: "TFLite GPU backend uses OpenGL ES 3.1 compute shaders or OpenCL" (tensorflow/lite/delegates/gpu README); docs only describe Android and iOS; plain-Linux support not confirmed [V-src / not verified].

### 5.3 pKVM pVM memory (ACK android13-5.10)
- Host pins each pVM page on stage-2 fault: `pkvm_mem_abort()` -> `pin_user_pages(hva, 1, FOLL_HWPOISON | FOLL_LONGTERM | FOLL_WRITE, ...)`, then `pkvm_host_donate_guest(pfn, gfn)`; list `kvm->arch.pkvm.pinned_pages` "is only ever freed on VM destroy" (`arch/arm64/kvm/mmu.c`) [V-src].
- Memslots cannot change after the VM runs ("In protected mode, cannot modify memslots once a VM has run") [V-src]. So GPA->PA is stable for the VM lifetime [I, from code reading].
- Pages are donated lazily (on first CPU fault), not all at boot [V-src].
- Donation: `host_stage2_set_owner_locked()` -> `pkvm_iommu_host_stage2_idmap(addr, addr+size, prot)` with prot 0 for non-host owner, so host DMA is cut off [V-src, `nvhe/mem_protect.c`].
- Teardown: guest pages marked `HOST_PAGE_NEED_POISONING` and zeroed by `hyp_zero_page()` before returning to host [V-src].
- pVM hypercalls: FEATURES, HYP_MEMINFO, MEM_SHARE, MEM_UNSHARE, MMIO_GUARD_INFO/ENROLL/MAP/UNMAP; **none returns a PA** [V-src, `nvhe/pkvm.c`].
- Comment in `__host_set_page_state_range()` (android13-5.10 and android14-5.15): "THIS WILL NOT WORK WHEN DEVICE ASSIGNMENT IS SUPPORTED AS THE GUEST MIGHT HAVE ACCESS TO DMA" ... "as Android-14 doesn't support device assignment this should be fine." Share/unshare do not update IOMMUs [V-src].

### 5.4 GPU IOMMU check against the factory DTB (2026-12-02)
Source: `vendor_boot.img` (header v4, 2 DTBs: `soc_id` 0x9845000 and 0x9845001) and `dtbo.img` (18 overlays) from `image-raven-ap2a.240905.003.f1.zip`,
parsed with `scripts/extract_dtb.py` + `scripts/fdt_query.py` (no dtc). Cross-checked with the live DT (`/sys/firmware/devicetree/base`, readable as shell).
- `/mali@1C500000` (`compatible = arm,malit6xx`) has **no `iommus` property** in both base DTBs [V-src: factory DTB] and on the device [V-dev: property list of `mali@1C500000`].
- All 22 nodes with `iommus` (bigocean, drmdecon x3, aoc, mfc, abrolhos, lwis_*, smfc, g2d) point to `samsung,sysmmu-v8` instances; none is the GPU [V-src].
  27 `sysmmu@` nodes exist; none sits in the GPU address range [V-src].
- GPU-side protection is only `s2mpu_g3d0..3` (`google,s2mpu`, props: `compatible`, `power-domain-id`, `reg`, `phandle`; no link to the mali node).
  Their `reg` differs per SoC revision: soc_id 0x9845000: 0x20090000/0x200a0000/0x200b0000/0x200c0000; soc_id 0x9845001: 0x20080000/0x20090000/0x200a0000/0x200b0000 [V-src].
- Overlays: only dtbo16/17 (board_id 0x201, rev 0x201/0x202) reference `mali`, for a thermal `cooling-device` map. No overlay adds `iommus` or a GPU SysMMU [V-src].
- Conclusion: confirmed, the GPU has **no SysMMU** (no translating IOMMU). The GPU's own MMU (`AS_TRANSTAB`, §5.1) is the only translation, and it outputs PAs. §6 (GPA->PA) stays required.

## 6. GPU address translation: what must be built

Every address the GPU consumes as physical must be a real PA: (1) `AS_TRANSTAB` root, (2) every table PTE, (3) every leaf ATE [V-src 5.1]. In a pVM, unmodified kbase writes GPAs (guest `page_to_phys`), and the GPU puts them on the bus as PAs. Nothing translates them, so S2MPU blocks the access or the GPU hits the wrong page [I].

Option B (paravirtual GPA->PA), components:
- EL2: new pVM hypercall `GPA_TO_PA(ipa, n)`: walk the VM's stage-2 (`vm->pgt`), return PA only for pages `PKVM_PAGE_OWNED` by the caller; fault-in or fail for not-yet-donated pages.
- EL2: device assignment (ASGARD `acquire_device`/`release_device`): donate GPU MMIO pages to the pVM; give the GPU's `s2mpu_g3d0..3` a separate MPT = pages owned by this pVM (host pages denied); keep it updated on later donations; handle MEM_SHARE pages by policy; on release/teardown: GPU reset, revoke S2MPU, then wipe/reclaim.
- EL2: interrupt forwarding for JOB/MMU/GPU (as ASGARD `ICH_LRn_EL2`).
- Guest kbase: use PA in `entry_set_ate`, `entry_set_pte`, and the `transtab` setup; cache PA per page; drop the Pixel platform power/ACPM code (host keeps power, like ASGARD §V "fake addresses for the power and clock control registers").
- Guest: GPU DMA must not use the host-shared bounce buffer (swiotlb / restricted DMA pool) [I, to verify guest DMA config].
- Security: a wrong or malicious PA from the guest only reaches pVM-owned pages (S2MPU). Guest learns PAs of its own pages [I].

Option A (GPA == PA): back guest RAM with a physically contiguous host region mapped at IPA == PA. kbase stays unmodified. Needs a reserved contiguous carveout (DT/boot changes), crosvm memory allocation changes, and a guest memory layout that does not collide with crosvm's MMIO map [I].

## 7. Still open
- Whether GPU soft/hard reset clears all internal state (L2, tiler, registers) enough for INV3; Arm docs needed.
- Whether a Linux (non-Android) userspace for Mali-G78 r38p1 exists (Arm DDK), or a Panfrost port is needed.
- Guest DMA configuration in pKVM pVMs (restricted DMA pool).
- Which masters the two `google,gs101-s2mpu-v1` S2MPUs (11880000, 14480000) cover.

## References
- ASGARD paper: `papers/ASGARD.pdf` §II-B, §III-B, §IV-A, §IV-B, §IV-C, §V, §VI-A.
- AnBridge paper: `papers/anbridge-dsn26.pdf` §III-A, §III-B, §VIII (Access to peripherals).
- ACK android13-5.10 pKVM IOMMU: https://android.googlesource.com/kernel/common/+/refs/heads/android13-5.10/arch/arm64/kvm/hyp/nvhe/iommu/s2mpu.c , .../arch/arm64/include/asm/kvm_s2mpu.h , .../arch/arm64/kvm/hyp/nvhe/iommu.c , .../arch/arm64/kvm/iommu/s2mpu.c , .../arch/arm64/kvm/iommu.c
- Pixel kernel (kernel/gs, android-gs-raviole-5.10-android13): https://android.googlesource.com/kernel/gs/+/refs/heads/android-gs-raviole-5.10-android13/drivers/iommu/samsung-iommu.c , .../drivers/soc/google/s2mpu/s2mpu-core.c
- EdgeTPU driver (android-gs-raviole-mainline): https://android.googlesource.com/kernel/google-modules/edgetpu/+/refs/heads/android-gs-raviole-mainline/drivers/edgetpu/ (abrolhos-firmware.c, abrolhos-pm.c, abrolhos-platform.c, mobile-firmware.h)
- Mesa Panfrost docs: https://docs.mesa3d.org/drivers/panfrost.html
- Mali kbase (kernel/google-modules/gpu, android-gs-raviole-5.10-android14): https://android.googlesource.com/kernel/google-modules/gpu/+/refs/heads/android-gs-raviole-5.10-android14/mali_kbase/ (Kbuild, Kconfig, gpu/mali_kbase_gpu_regmap.h, gpu/backend/mali_kbase_gpu_regmap_jm.h, mmu/mali_kbase_mmu_hw_direct.c, mmu/mali_kbase_mmu_mode_aarch64.c, mmu/mali_kbase_mmu.c, mali_kbase_mem_pool.c, backend/gpu/mali_kbase_pm_driver.c, platform/pixel/pixel_gpu_power.c, mali_kbase_core_linux.c)
- Upstream panfrost model table: https://raw.githubusercontent.com/torvalds/linux/master/drivers/gpu/drm/panfrost/panfrost_gpu.c ; bindings arm,mali-bifrost.yaml, arm,mali-valhall-csf.yaml (same repo)
- Mesa Panfrost model table (Android mirror): https://android.googlesource.com/platform/external/mesa3d/+/refs/heads/main/src/panfrost/lib/pan_props.c
- TFLite GPU delegate README: https://github.com/tensorflow/tensorflow/tree/master/tensorflow/lite/delegates/gpu
- pKVM memory (ACK android13-5.10): .../arch/arm64/kvm/mmu.c , .../arch/arm64/kvm/hyp/nvhe/mem_protect.c , .../arch/arm64/kvm/hyp/nvhe/pkvm.c , .../arch/arm64/kvm/hyp/nvhe/hyp-main.c ; android14-5.15 mem_protect.c
- Device evidence: `docs/device/device-state-log.md` entries 2026-11-28 22:42, 22:54, 23:06, 23:18.

## Update log
- 2026-11-28 23:10 CST (commit `5fcd410` + uncommitted): first version.
- 2026-11-28 23:25 CST (commit `5fcd410` + uncommitted): add §5 verified follow-ups (kbase, Panfrost, pKVM memory), §6 GPU address translation design, §7 open items.
- 2026-12-02 20:45 CST (commit `5fcd410` + uncommitted): add §5.4, factory DTB check (no SysMMU in front of the GPU, confirmed).
