# NoVaCORE

**Version:** 0.20.0-dev
**Default language:** English (Polish remains available)  
**Project type:** Luma3DS hybrid CFW fork with firmware-integrated NovaHome, NovaLauncher, NoVa Error Center and NoVa-owned performance policy  
**Primary target:** Old Nintendo 3DS family  
**Secondary target:** New Nintendo 3DS family

NoVaCORE is intended to grow into an independent CFW ecosystem. **This release is still a Luma3DS hybrid, not an independent native CFW.** The active `boot.firm` is built from the pinned Luma3DS source with additive NoVaCORE changes. Luma remains the compatibility backend for software that requires its runtime, while the NoVaCORE modules and UI are being separated behind their own APIs.

## v0.20.0-dev — Input Remapper foundation and English default

- Added a portable per-title input-remapping core with button swap, redirect and disable support for A/B/X/Y, L/R, ZL/ZR, START/SELECT and all four D-pad directions.
- Added strict profile validation and text serialization/parsing, keyed by the exact 16-digit title ID.
- Added host tests for disabled-by-default behavior, button swaps, disabled inputs, round-trip persistence and invalid mappings.
- Set the companion NovaLauncher default language to English; Polish remains available with Y.
- Updated the Game Profiles page to describe the remapper and clearly state that the HID runtime hook and interactive profile editor are still pending.
- No game receives remapped input yet; this release adds the tested mapping engine, not a finished runtime hook.

## v0.18.9-dev — Input Tester and NovaHome diagnostics

- Adds a live Input Tester to NovaHome Tools and NovaLauncher Diagnostics.
- Displays held face/shoulder/directional buttons, Circle Pad, New 3DS C-Stick, and touchscreen coordinates.
- Samples analog/touch state at 10 Hz only while the tester is open; all other pages retain indefinite input waits and no periodic redraw.
- The tester is read-only and does not remap controls or inject input.

## v0.18.8-dev — Resource Monitor and NovaHome polish

- Added a NoVaCORE Resource Monitor page with read-only application-memory usage/free-space figures and APT CPU-time-budget status; X refreshes the snapshot.
- Added a compact RAM-use indicator to NovaHome without a polling timer or background worker.
- Added Resource Monitor to the NovaHome Tools folder and Information & Help; older saved NVHM layouts gain the tile on load when capacity allows.
- The monitor reports the application memory region, not total physical console RAM, and does not change CPU scheduling or claim FPS improvements.

## v0.18.7-dev — NoVa-owned performance policy boundary

- Moved CPU boost, L2 cache and restore-standard decision logic into `firmware/core/performance_service.c`; NovaLauncher now calls the NoVa policy API rather than invoking Luma menu controls directly.
- Kept a narrow Luma platform adapter for hardware operations that still depend on Luma's existing New 3DS implementation. This transfers policy/orchestration ownership, not the low-level kernel clock/cache driver.
- The service checks model support, reads hardware state before mutation, verifies resulting state after a request, rejects unknown/Old 3DS control requests, and fails closed on read/write errors.
- Added `NOVA_BACKEND_CAP_NOVA_PERFORMANCE_POLICY` and host tests for New 3DS CPU/L2 policy, restore-standard, model rejection and adapter failures.

## v0.18.7-dev — NoVa Error Center and native-boot groundwork

- Added a NoVaCORE Error Center presentation for displayable fatal reports delivered through Rosalina `err:f`: stable `NOVA-xxxx` categories and short NoVa summaries appear above the original process, title, result and exception details.
- Added a native boot policy contract with strict evidence gates for model support, ARM9/ARM11 sections, image integrity, storage readiness and a complete Horizon patch set. This is a host-tested policy model, not a bootable FIRM.

## v0.18.5-dev — firmware NovaHome startup and NoVa Boot Menu

- Embedded NovaHome and NovaLauncher in the firmware-side Rosalina module. Firmware startup no longer depends on the optional `NoVaCORE.3dsx` companion.
- Added a one-shot NovaHome open after the system Shell reports its initial startup notification. It reuses Rosalina's existing menu thread, framebuffer lifecycle and HID path; it does not create another resident UI process or worker.
- NovaHome auto-start is enabled by default. Hold **SELECT** at power-on to open the NoVa-branded early boot menu; press **Y** to disable or re-enable NovaHome auto-start. The preference is stored as `SD:/novacore_autostart.disabled`.
- Rebranded the early SELECT boot configuration screen as **NoVaCORE BOOT MENU** with NoVa accent styling and clearer Luma compatibility wording. Its underlying ARM9 configuration engine and boot/recovery choices are still Luma's; it is not the independent NoVaBoot backend.
- Added **X** in NoVa Boot Menu to enable/disable an already-installed BAX intro for the next boot. It only toggles the animation file after the BAX package marker and second-stage FIRM are present; it never replaces root `SD:/boot.firm`.
- Refreshed NovaHome as a two-column tile-card dashboard with category labels, focus borders, favourites and clear actions. The design uses the existing built-in font and Luma drawing API; no Mivuu code, artwork or fonts are copied.
- Reduced NoVaCORE's optional runtime overhead: event logging is off by default, NovaPulse state is initialized only when its page is opened, title scanning is on demand, and the launcher creates no additional worker or periodic render loop.
- Kept the original Luma menu, Plugin Loader, upstream tools and recovery route as compatibility/rescue features. The default Rosalina shortcut remains configurable and unchanged.

## Current feature status

| Feature | Status in v0.20.0-dev |
|---|---|
| Firmware NovaHome | Embedded in Rosalina firmware; no companion `.3dsx` needed for the screen |
| NovaHome startup | One-shot auto-open after initial Shell startup notification; opt-out with Y in SELECT boot menu |
| NovaHome games | AM scan of installed SD applications/demos, capped at 64; confirmed NS title-launch requests; hardware validation pending |
| HOME suspend/resume | Uses Nintendo's physical HOME button and HOME Menu; one suspended title, no NoVa save states |
| NovaHome tile layout | NVHM v2 persistence through firmware SD adapter; v1 migration retained |
| NovaLauncher | NoVa-owned renderer and policy layer in the existing Rosalina thread; original Luma menu remains reachable |
| NoVa Boot Menu | NoVa-branded presentation over Luma's early ARM9 config menu; not an independent bootloader |
| NoVaCORE ErrDisp bridge | NoVa heading/category summary/codes for reports delivered through Rosalina `err:f`; native diagnostic body and `/luma/errdisp.txt` retained |
| Native NoVaBoot | Host-tested boot-policy contract only; no native ARM9/ARM11 FIRM entry |
| BAX animation toggle | X toggles a previously installed BAX animation for next boot; BAX FIRM must be supplied separately |
| Resource policy | No NoVa background worker/polling while overlay is closed; event log disabled by default; optional pages initialize lazily |
| Performance policy | CPU/L2 action policy and verification are NoVa-owned; low-level hardware toggles still use the Luma New 3DS adapter |
| Resource Monitor | Read-only application-region RAM and APT CPU-time-budget snapshot; user-triggered refresh, no polling |
| Input Tester | Read-only live button/Circle Pad/C-Stick/touch diagnostics; 10 Hz sampling only while visible |
| Quick Panel | Shortcuts to common tools plus Beginner/Advanced and session logging controls |
| Game performance gains | Not measured; no FPS/RAM/battery improvements are claimed |
| Button remapper | Portable per-title mapping engine and profile format implemented; interactive editor, SD adapter and runtime HID hook pending |
| Independent native CFW / NoVaBoot | Not implemented; architecture and transition plan only |

## Boot menu controls

- Hold **SELECT** while powering on to open **NoVaCORE BOOT MENU**.
- **Y** toggles the one-shot NovaHome auto-open preference. Default: ON.
- **X** toggles an installed BAX animation (`novacore_intro.bax` / `.disabled`) for the next boot. It does not install BAX.
- D-pad and A continue to operate the existing boot configuration choices. The existing Luma chainloader/recovery route is preserved.
- NovaHome opens once after the initial system Shell startup event. It is an overlay over the Nintendo system shell, not a replacement for the Nintendo HOME Menu.

See `docs/NOVA_BOOT_MENU.md` and `docs/BOOT_ANIMATION.md` for exact behavior and limitations.

## Build the hybrid firmware (`boot.firm`)

Install the official devkitPro 3DS toolchain and the tools required by pinned Luma (`devkitARM`, `libctru`, `makerom`, `firmtool`, Git and Python 3). Then run:

```sh
make luma-fetch
make test
make luma-build
```

The active backend is built from pinned Luma commit `78d2a27cc92220bde8365caa48e3291363f2e253`; NoVaCORE source modules and NovaLauncher are added without deleting upstream Plugin Loader or recovery features. The expected firmware artifact is `upstream/Luma3DS/boot.firm`.

## Optional companion and release packages

```sh
make companion
make package BOOT_FIRM=upstream/Luma3DS/boot.firm
```

The optional companion is `app/novacore.3dsx`; it is not the firmware, is not required for NovaHome startup and remains useful for separate diagnostics/profile experiments. The SD release packager refuses to run without a real, non-empty `boot.firm`; it never creates a placeholder. It adds `/novacore/` but deliberately does not overwrite or delete the user's `/luma/` directory, `boot.3dsx`, Nintendo data or user applications.

An optional BAX-first SD package can be assembled only when the maintainer supplies a real BAX FIRM, a real NoVaCORE FIRM and a real `.bax` animation:

```sh
make package-bax BAX_FIRM=/path/to/bax.firm \
  BAX_ANIMATION=/path/to/novacore_intro.bax \
  BOOT_FIRM=upstream/Luma3DS/boot.firm
```

This produces a two-stage boot chain. It is not the default and does not make NoVaCORE independent of Luma.

## Tests and limitations

Run `make test` for host C tests, integration checks, firmware-renderer syntax checks, title-launch adapter mocks, boot menu/startup tests, BAX package tests and privacy/package checks. Host tests do not replace a full devkitARM build or a physical-console test.

- This authoring environment does not contain devkitARM, makerom or firmtool; no `boot.firm` or `.3dsx` binary was generated.
- The full upstream Luma checkout could not be fetched in this environment. Integration is tested against pinned-source fixtures and verified source anchors, but a full compile against the pinned tree remains required.
- No physical Old 3DS or New 3DS test was run for v0.18.8-dev. The Shell notification timing, automatic overlay opening, SELECT boot menu interaction and BAX chain toggle need hardware verification.
- NovaHome firmware title discovery uses AM and launch requests use `NS_LaunchTitle`; host mocks verify behavior, but the actual title transition must be validated on both hardware families.
- Nintendo's HOME button and HOME Menu provide suspend/resume. The system holds one suspended title; launching another closes the first. No multi-game NoVa save-state system exists.
- The NoVa-branded SELECT menu still uses Luma's ARM9 config engine and boot logic. Native NoVaBoot is not implemented.
- BAX remains a separate third-party first-stage FIRM supplied by the maintainer/user. No BAX firmware or animation binary is bundled. The NoVa Boot Menu only toggles an animation file in a verified optional BAX package for the next start.
- 3DSX direct launching from NovaHome is not implemented; keep Luma's compatibility route for homebrew which requires it.
- NoVaCORE owns the New 3DS CPU boost/cache decision policy, while the current Luma adapter still performs the supported low-level toggles. Old 3DS has no custom overclock or undervolting. NoVaCORE does not modify undocumented clocks, voltages, GPU frequencies or Horizon services.
- Resource changes in this version reduce NoVaCORE's own optional UI work; they do not prove improved in-game FPS, RAM headroom, thermals or battery life.
- The remapping engine and profile format are included, but no game receives remapped input yet; the interactive editor, SD profile adapter, title-launch activation and runtime HID hook remain future work.
- NovaPulse has no server/client networking and is disabled by default. This release makes no network requests.

## License and credits

NoVaCORE retains GPL-3.0 and LumaTeam/upstream attribution for the Luma-derived portions. Publish the exact corresponding source with every binary release. `Sajdeczek` is the project creator and maintainer.
