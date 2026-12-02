# AGENTS.md

Guidance for AI coding agents working in this repository. Read this file fully before doing anything.

## 1. Project overview

- **Goal:** Reproduce **AnBridge** (`papers/anbridge-dsn26.pdf`) on a **Google Pixel 6 Pro (raven, Tensor gs101)**, and extend it so a TFLite workload inside a **pKVM protected VM (pVM)** uses a hardware **accelerator via I/O passthrough**.
- **Prior work:** The AnBridge reproduction (TFLite in a pVM with a **Linux guest**) has already been done on Ubuntu. The task now is to port it to the Pixel and add accelerator access. What I done(for your reference): https://hackmd.io/@305ut84LQB2E3RxOuVbWig/ByOGuhdofx   and    https://hackmd.io/@305ut84LQB2E3RxOuVbWig/HkE52SX3zx
- **Why ASGARD:** AnBridge does not describe how its pVM accesses accelerators. Its Threats to Validity section (§VIII) says it assumes secure peripheral access through a "temporary peripheral donation model" and cites **ASGARD** for this. We therefore follow ASGARD's design (`papers/ASGARD.pdf`) for I/O passthrough.
- **Important difference:** ASGARD was built on a **Rockchip RK3588S** board (Khadas Edge2) with Android 13 / kernel 5.10 pKVM, **not on a Pixel**. Its design must be adapted to gs101 (different IOMMU, interrupt and reset paths, different accelerator software stacks).
- **ASGARD source (reference only):** https://github.com/yonsei-sslab/asgard
- **Advisor's requirement:** Run Android 13 or later on the phone and test pKVM.

## 2. Device safety — HIGHEST PRIORITY

**The Pixel 6 Pro belongs to the lab. It must never be damaged or bricked.** When in doubt, stop and ask.

### Hard rules (never break these)
1. **Never run `fastboot flashing lock`** (or `lock_critical`) once custom images have been flashed.
2. **Never flash `bootloader` or `radio` partitions** unless the user has explicitly approved it after an anti-rollback check against the device's current bootloader version (`fastboot getvar all`).
3. **Never trigger or allow an OTA update.** The phone should stay on its current Android version (Android 14 at the time of writing) unless the user decides otherwise. Discussion is needed if we need another version.
4. **Never run any command that writes to the device without the user's explicit "ok".** This includes `fastboot flash`, `fastboot erase`, `fastboot flashing unlock` (wipes all data), `fastboot oem ...`, `fastboot --set-active`, `fastboot update`, and `adb` commands that modify system, vendor or boot partitions.
5. **Never flash a Pixel 6 bootloader from the May 2025 update or later.** Google: the May 2025 update "increments the anti-roll back version for the bootloader" and after it "you won't be able to flash and boot older Android 15 builds" (https://developers.google.com/android/images). The phone is on `slider-14.5-12088207` (Android 14, Sep 2024), between the Aug 2022 (Android 13) and May 2025 bumps, so staying below May 2025 keeps every Android 13/14 build flashable.
6. Keep **both slots' bootloader and radio at the same known version** after any bootloader/radio flash (`fastboot --slot=other flash bootloader|radio ...`, with user ok). An A/B fallback to a slot with an older bootloader can brick the device (Google, same page).
7. Before any flash, confirm there is a **known-good backup** (a matching factory image and the stock `boot.img`), and write down the recovery steps.

### Allowed without asking (read-only)
- `adb devices`, `adb shell getprop`, `adb shell uname -a`, `adb logcat`, `adb shell dmesg` (if permitted), `adb shell /apex/com.android.virt/bin/vm info`
- `fastboot devices`, `fastboot getvar ...`
- Append these outputs as a new timestamped entry in `docs/device/device-state-log.md` (see §4 Documentation rules).

### Ask first, even if low risk
- `adb reboot`, `adb reboot bootloader`, `adb root`, `adb push` to `/data/local/tmp/`, and starting or stopping VMs with the `vm` tool.

## 3. Working agreement: discuss before implementing

**Do not implement anything before the user approves the plan.** For every proposed change, first present:

1. **What** you will do.
2. **Scope:** files and components affected, and what is explicitly out of scope.
3. **Why**, with evidence. Cite specific sources, e.g. "ASGARD §V (Implementation Details): the TEEvisor controls `ICH_LRn_EL2` for interrupt forwarding", "AnBridge §IV: payload talks to the host via Binder/vsock", or a kernel or AOSP document.
4. **Expected effect:** what will work afterwards and how we will verify it.
5. **Risk to the device**, and whether any step needs flashing.
6. **Compute needs:** whether it needs a heavy build (see §5).

Wait until the user says "ok" before implementing.

**References:** Whenever you search for or use outside material to justify a design choice, tell the user exactly what you used (title + URL or file path + section). Record it in the related doc under `docs/`.

## 4. Repository layout

Keep files organized by purpose. Propose new top-level folders before creating them.

```
.
├── AGENTS.md / CLAUDE.md
├── papers/            # anbridge-dsn26.pdf, ASGARD.pdf, other reference papers
├── docs/              # all documentation (see below)
│   ├── design/        # design proposals and decisions (one file per topic)
│   ├── experiments/   # experiment logs: setup, commands, results
│   ├── device/        # device-state-log.md (getprop, getvar, logs), flash-log.md
│   └── references.md  # list of every external reference used, with URLs
├── host/              # host-side changes: pKVM / kernel patches, configs
├── guest/             # pVM guest: kernel configs, initrd, VM JSON configs
├── app/               # Android app / AnBridge payload / TFLite workload
├── scripts/           # helper scripts (adb, measurement, build wrappers)
└── third_party/       # external code used for reference (e.g. ASGARD), not modified
```

### Documentation rules
- **Every implementation step leaves a document** in `docs/`, containing: goal, what changed, why (with references), how to reproduce (exact commands), result, and open issues.
- **Every flash or device-state change** gets an entry in `docs/device/flash-log.md`: date, build/image used, partitions touched, outcome.
- **Events of the same kind go in the same file.** Do not create a new file per event or per day; append a new entry to the existing file (newest last).
  - Each entry starts with a heading that has the local date and time (with timezone), followed by the repo commit at that time (`git rev-parse --short HEAD`, noting "+ uncommitted changes" if the tree is dirty).
  - Raw command outputs go inside the entry (e.g. in `<details>` blocks), not in separate files.
  - Current files: `docs/device/device-state-log.md` (device state checks and logs: getprop, getvar, dmesg, `vm info`, ...), `docs/device/flash-log.md` (flashes and other device-state changes).
- Keep docs concise and factual.

## 5. Compute policy

- The phone is connected to the **user's personal computer**, which is used for development, `adb` and `fastboot`.
- **Do not run heavy jobs on the user's computer.** This includes AOSP builds, full kernel builds, large downloads and long compilations. Discuss them first; they will usually run on the department/lab workstations.
- AOSP needs roughly 400 GB of disk and 64 GB of RAM. Only small artifacts (e.g. `boot.img`, guest kernel/initrd, a few GB at most) are copied to the user's computer for flashing.
- Never commit large binaries (`*.img`, factory images, `*.zip`, model weights). Keep them out of git via `.gitignore`.
- **Before downloading or storing a large file on the user's computer** (images, factory zips, files pulled from the device, big dumps, toolchains), tell the user what it is, where it will go, and its size, and wait for "ok". Repo docs and normal implementation files do not need this. Prefer methods that avoid large local copies (e.g. run `readelf` on the device instead of pulling a library), and clean up large temporary files when done.
- **Ask before installing any tool or package** on the user's computer (apt, pip, Windows programs, drivers).

## 6. Git workflow

- Use git to track progress.
- **The agent does not run `git commit`, `git push`, or other history-changing commands.** Give the user the exact commands to run. Read-only commands (`git status`, `git diff`, `git log`) are fine.
- Commit messages are short and say **only what changed**. Examples:
  - `fix scripts/collect_props.sh`
  - `add docs/design/gpu-passthrough.md`
  - `update guest/vm_config.json memory size`

## 7. Communication

- **Reply to the user in Traditional Chinese (繁體中文).** Technical terms may stay in English (e.g. pVM, IOMMU, passthrough, stage-2).
- Code, comments, commit messages and files in this repo are in English.
- Be explicit about uncertainty: separate what is verified (paper, source code, device output) from what is your inference.
- **Do not answer from memory or guesses.** Before making a technical claim (kernel/driver behavior, hardware details, paper content), check it first: read the papers in `papers/` (`pdftotext` is installed), search the web and read primary sources (e.g. android.googlesource.com kernel code, official docs), or read it from the device (read-only). Cite the source next to the claim. If something still cannot be verified, label it clearly as inference / to verify.

## 8. Working notes (to be verified and updated, not final decisions)

These notes come from earlier discussion. Treat them as hypotheses until they are checked against the device or sources.

- **pKVM on Pixel 6 / 6 Pro** is not enabled by default; it is enabled with `fastboot oem pkvm enable` on an unlocked bootloader.
- **AOSP source availability:** Starting with Android 16, Google no longer publishes Pixel device trees or driver binaries in AOSP. Prefer **Android 14 or 15** branches, which still have public raven sources. AnBridge itself was evaluated on Android 14 (kernel 5.10, Pixel 7 Pro).
- **Accelerator candidates:**
  - **Mali-G78 GPU:** open-source kbase kernel driver; believed to have no GPU firmware to load (job-manager architecture); reset via MMIO. Open question: whether the GPU sits behind a translating SysMMU or only an S2MPU (GPA→PA translation problem).
  - **EdgeTPU:** open-source kernel driver, but firmware loading and reset go through GSA, and the userspace stack (NNAPI HAL) is closed.
- **Interrupts:** As in ASGARD §IV-C and §VI-D, every accelerator interrupt costs VM exits/entries, because the host manages interrupts and virtual interrupts are injected through the GIC list registers.
- **Device state:** The phone was found powered off, appearing to run Android 14, possibly with leftovers from someone else's experiments. Its current lock state, build type and pKVM status are **unknown** until read-only recon is done (see §2).
