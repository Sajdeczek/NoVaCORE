#!/usr/bin/env python3
"""Integrate NoVaCORE's NovaLauncher into a pinned, unmodified Luma checkout.

The original Rosalina menu, plugin loader and upstream tools remain compiled.
NovaLauncher becomes the default UI for the existing Rosalina hotkey; the
original Luma menu remains reachable with the configured hotkey plus R.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from nova_boot_menu import patch_nova_boot_menu
from nova_startup import patch_nova_startup

PIN = "78d2a27cc92220bde8365caa48e3291363f2e253"
PATCHES = (
    Path("firmware/luma/patches/0001-add-novacore-rosalina-submenu.patch"),
    Path("firmware/luma/patches/0002-native-novalauncher.patch"),
    Path("firmware/luma/patches/0003-novacore-errdisp.patch"),
)
COPY_MAP = {
    "firmware/luma/novalauncher.c": "sysmodules/rosalina/source/novacore/novalauncher.c",
    "firmware/luma/novahome_storage.c": "sysmodules/rosalina/source/novacore/novahome_storage.c",
    "firmware/luma/novahome_titles.c": "sysmodules/rosalina/source/novacore/novahome_titles.c",
    "firmware/luma/include/novacore/novahome_storage.h": "sysmodules/rosalina/include/novacore/novahome_storage.h",
    "firmware/luma/include/novacore/novahome_titles.h": "sysmodules/rosalina/include/novacore/novahome_titles.h",
    "firmware/launcher/launcher_model.c": "sysmodules/rosalina/source/novacore/launcher_model.c",
    "app/source/diagnostics/error_catalog.c": "sysmodules/rosalina/source/novacore/error_catalog.c",
    "app/source/diagnostics/error_bridge.c": "sysmodules/rosalina/source/novacore/error_bridge.c",
    "app/source/diagnostics/errdisp_map.c": "sysmodules/rosalina/source/novacore/errdisp_map.c",
    "app/source/diagnostics/event_log.c": "sysmodules/rosalina/source/novacore/event_log.c",
    "app/source/community/community_status.c": "sysmodules/rosalina/source/novacore/community_status.c",
    "app/source/home/home_model.c": "sysmodules/rosalina/source/novacore/home_model.c",
    "app/source/home/home_store.c": "sysmodules/rosalina/source/novacore/home_store.c",
    "firmware/adapter/performance_capabilities.c": "sysmodules/rosalina/source/novacore/performance_capabilities.c",
    "app/source/update/update.c": "sysmodules/rosalina/source/novacore/update.c",
    "app/source/update/sha256.c": "sysmodules/rosalina/source/novacore/sha256.c",
    "firmware/backend/backend.c": "sysmodules/rosalina/source/novacore/backend.c",
    "firmware/core/performance_service.c": "sysmodules/rosalina/source/novacore/performance_service.c",
    "firmware/core/performance_service.h": "sysmodules/rosalina/include/novacore/performance_service.h",
    "firmware/luma/include/novacore/novalauncher.h": "sysmodules/rosalina/include/novacore/novalauncher.h",
    "firmware/launcher/launcher_model.h": "sysmodules/rosalina/include/novacore/launcher_model.h",
    "app/include/nova/error_catalog.h": "sysmodules/rosalina/include/novacore/nova/error_catalog.h",
    "app/include/nova/profile_store.h": "sysmodules/rosalina/include/novacore/nova/profile_store.h",
    "app/include/nova/game_profile.h": "sysmodules/rosalina/include/novacore/nova/game_profile.h",
    "app/include/nova/error_bridge.h": "sysmodules/rosalina/include/novacore/nova/error_bridge.h",
    "app/include/nova/errdisp_map.h": "sysmodules/rosalina/include/novacore/nova/errdisp_map.h",
    "app/include/nova/community_status.h": "sysmodules/rosalina/include/novacore/nova/community_status.h",
    "app/include/nova/event_log.h": "sysmodules/rosalina/include/novacore/nova/event_log.h",
    "app/include/nova/home_model.h": "sysmodules/rosalina/include/novacore/nova/home_model.h",
    "app/include/nova/home_store.h": "sysmodules/rosalina/include/novacore/nova/home_store.h",
    "firmware/adapter/performance_capabilities.h": "sysmodules/rosalina/include/novacore/performance_capabilities.h",
    "app/include/nova/update.h": "sysmodules/rosalina/include/novacore/nova/update.h",
    "app/include/nova/sha256.h": "sysmodules/rosalina/include/novacore/nova/sha256.h",
    "firmware/backend/include/nova/backend.h": "sysmodules/rosalina/include/novacore/nova/backend.h",
}
EXPECTED_DIRTY_PREFIXES = (
    "arm9/source/config.c",
    "sysmodules/rosalina/Makefile",
    "sysmodules/rosalina/source/menu.c",
    "sysmodules/rosalina/source/main.c",
    "sysmodules/rosalina/include/menu.h",
    "sysmodules/rosalina/source/menus.c",
    "sysmodules/rosalina/source/errdisp.c",
    "sysmodules/rosalina/include/novacore.h",
    "sysmodules/rosalina/source/novacore.c",
    "sysmodules/rosalina/source/novacore/",
    "sysmodules/rosalina/include/novacore/",
)


def run_git(repo: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(repo), *args], text=True, stderr=subprocess.STDOUT
    ).rstrip()


def allowed_existing_changes(repo: Path) -> bool:
    status = run_git(repo, "status", "--porcelain")
    if not status:
        return True
    for line in status.splitlines():
        path = line[3:].strip().strip('"')
        if not any(path == prefix or path.startswith(prefix) for prefix in EXPECTED_DIRTY_PREFIXES):
            print(f"Refusing to overwrite unrelated local change: {line}", file=sys.stderr)
            return False
    return True


def patch_state(repo: Path) -> tuple[bool, bool, bool]:
    menus = repo / "sysmodules/rosalina/source/menus.c"
    menu = repo / "sysmodules/rosalina/source/menu.c"
    makefile = repo / "sysmodules/rosalina/Makefile"
    errdisp = repo / "sysmodules/rosalina/source/errdisp.c"
    menus_text = menus.read_text(encoding="utf-8") if menus.is_file() else ""
    menu_text = menu.read_text(encoding="utf-8") if menu.is_file() else ""
    make_text = makefile.read_text(encoding="utf-8") if makefile.is_file() else ""
    errdisp_text = errdisp.read_text(encoding="utf-8") if errdisp.is_file() else ""
    legacy = (
        (repo / "sysmodules/rosalina/source/novacore.c").is_file()
        and (repo / "sysmodules/rosalina/include/novacore.h").is_file()
        and '"NoVaCORE..."' in menus_text
        and '#include "novacore.h"' in menus_text
    )
    launcher = (
        '#include "novacore/novalauncher.h"' in menu_text
        and "NovaLauncher_Show();" in menu_text
        and "source/novacore" in make_text
        and "include/novacore" in make_text
    )
    error_display = (
        '#include "novacore/nova/errdisp_map.h"' in errdisp_text
        and "NoVaCORE Error Center" in errdisp_text
        and "nova_errdisp_code_from_class" in errdisp_text
        and "nova_errdisp_summary_from_class" in errdisp_text
    )
    return legacy, launcher, error_display


def apply_patch(repo: Path, patch: Path) -> None:
    subprocess.check_call(["git", "-C", str(repo), "apply", "--check", str(patch)])
    subprocess.check_call(["git", "-C", str(repo), "apply", str(patch)])


def patch_novalauncher_dispatch(repo: Path) -> None:
    menu = repo / "sysmodules/rosalina/source/menu.c"
    source = menu.read_text(encoding="utf-8")
    include = '#include "novacore/novalauncher.h"'
    call = "NovaLauncher_Show();"
    if include in source and call in source:
        return
    include_anchor = '#include "shell.h"'
    dispatch_anchor = "menuShow(&rosalinaMenu);"
    if source.count(include_anchor) != 1 or source.count(dispatch_anchor) != 1:
        raise RuntimeError("Pinned Rosalina menu dispatch anchors changed; refusing launcher integration")
    source = source.replace(include_anchor, include_anchor + "\n" + include, 1)
    source = source.replace(dispatch_anchor, call, 1)
    menu.write_text(source, encoding="utf-8")


def copy_novacore_sources(project_root: Path, repo: Path) -> None:
    for source_rel, target_rel in COPY_MAP.items():
        source = project_root / source_rel
        target = repo / target_rel
        if not source.is_file():
            raise FileNotFoundError(f"NoVaCORE source missing: {source_rel}")
        target.parent.mkdir(parents=True, exist_ok=True)
        # These destinations are exclusively owned by NoVaCORE. They can be
        # refreshed on repeat builds; upstream Luma files are never overwritten.
        shutil.copy2(source, target)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path("upstream/Luma3DS"))
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[1]
    repo = (args.repo if args.repo.is_absolute() else project_root / args.repo).resolve()
    if not (repo / ".git").exists():
        print(f"Not a Git checkout: {repo}", file=sys.stderr)
        return 2

    try:
        head = run_git(repo, "rev-parse", "HEAD")
    except subprocess.CalledProcessError as exc:
        print(exc.output, file=sys.stderr)
        return 2
    if head != PIN:
        print(f"Refusing unpinned Luma revision. Expected {PIN}; found {head}.", file=sys.stderr)
        return 3

    if not allowed_existing_changes(repo):
        print("Use a clean pinned checkout or preserve unrelated changes separately.", file=sys.stderr)
        return 4

    legacy_applied, launcher_applied, error_display_applied = patch_state(repo)
    patch1 = project_root / PATCHES[0]
    patch2 = project_root / PATCHES[1]
    patch3 = project_root / PATCHES[2]
    if not legacy_applied:
        try:
            apply_patch(repo, patch1)
        except subprocess.CalledProcessError as exc:
            print(f"Could not apply original additive NoVaCORE submenu patch: {exc}", file=sys.stderr)
            return 5
    if not launcher_applied:
        try:
            apply_patch(repo, patch2)
        except subprocess.CalledProcessError as exc:
            print(f"Could not update the Rosalina build source list: {exc}", file=sys.stderr)
            return 6
    if not error_display_applied:
        try:
            apply_patch(repo, patch3)
        except subprocess.CalledProcessError as exc:
            print(f"Could not add the NoVaCORE ErrDisp presentation: {exc}", file=sys.stderr)
            return 9

    try:
        patch_novalauncher_dispatch(repo)
        copy_novacore_sources(project_root, repo)
        patch_nova_boot_menu(repo)
        patch_nova_startup(repo)
    except (OSError, FileNotFoundError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 7

    # Verify both the UI dispatch and the original rescue route survived.
    menu_text = (repo / "sysmodules/rosalina/source/menu.c").read_text(encoding="utf-8")
    menus_text = (repo / "sysmodules/rosalina/source/menus.c").read_text(encoding="utf-8")
    launcher_source = (repo / "sysmodules/rosalina/source/novacore/novalauncher.c").read_text(encoding="utf-8")
    errdisp_source = (repo / "sysmodules/rosalina/source/errdisp.c").read_text(encoding="utf-8")
    if "NovaLauncher_Show();" not in menu_text or "menuShow(&rosalinaMenu);" not in launcher_source:
        print("Launcher dispatch or legacy Luma menu fallback is missing after integration.", file=sys.stderr)
        return 8
    if "NovaLauncher_IsLegacyShortcutHeld" not in launcher_source:
        print("Emergency shortcut implementation is missing.", file=sys.stderr)
        return 8
    if "PluginLoader__UpdateMenu();" not in menu_text:
        print("Luma Plugin Loader update path was unexpectedly removed.", file=sys.stderr)
        return 8
    if ("NoVaCORE Error Center" not in errdisp_source
            or "nova_errdisp_code_from_class" not in errdisp_source
            or "nova_errdisp_summary_from_class" not in errdisp_source):
        print("NoVaCORE ErrDisp mapping/display patch is missing.", file=sys.stderr)
        return 10

    print("NoVaCORE v0.20.0-dev integrated: NovaLauncher + NoVa Boot Menu + ErrDisp bridge + NoVa-owned performance policy.")
    print("Default shortcut: unchanged Luma Rosalina combo (normally L+Down+Select).")
    print("Emergency / advanced Luma menu: hold the configured combo plus R while NovaLauncher is open.")
    print("Original Rosalina menu, plugin loader, boot config options and recovery path are retained.")
    print("SELECT boot menu is NoVa-branded; Y toggles one-shot NovaHome startup, X toggles an installed BAX animation.")
    print("NoVaCORE sources copied into sysmodules/rosalina/{source,include}/novacore/.")
    print("Displayable Luma err:f fatal-error screens use NoVa categories and summaries while retaining the native diagnostic body.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
