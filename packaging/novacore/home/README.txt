NovaHome data directory (NoVaCORE v0.20.0-dev).

NovaHome is integrated into the firmware-side Rosalina module and can open
once after initial system Shell startup. The optional Homebrew companion is
separate and is not required for this screen.

The firmware overlay and optional companion share NVHM v2. The layout file is
`layout.nvh`; the SD adapter stages writes and retains a backup for recovery.
If SD access fails, the current session layout remains in memory. Keep this
folder and do not delete `layout.nvh.bak` during a save.

Auto-open is controlled separately by the early SELECT NoVa Boot Menu. Y
toggles `SD:/novacore_autostart.disabled`; the absence of that marker means
auto-open is enabled. The marker is not a layout file.

The default Tools folder includes Resource Monitor and Input Tester. Input Tester is read-only and samples buttons, Circle Pad, New 3DS C-Stick and touchscreen only while open. Existing NVHM layouts gain missing built-in shortcuts when capacity allows.
