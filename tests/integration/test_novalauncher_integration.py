#!/usr/bin/env python3
"""Check the default hotkey dispatch patch and its Luma fallback route."""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH_1 = ROOT / "firmware/luma/patches/0001-add-novacore-rosalina-submenu.patch"
PATCH_2 = ROOT / "firmware/luma/patches/0002-native-novalauncher.patch"
FIXTURE_DIR = ROOT / "tests/integration/fixtures"
sys.path.insert(0, str(ROOT / "tools"))
from apply_luma_integration import patch_novalauncher_dispatch


def run(command: list[str], cwd: pathlib.Path) -> None:
    subprocess.run(command, cwd=cwd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def main() -> None:
    git = shutil.which("git")
    if not git:
        raise SystemExit("git is required for the NovaLauncher patch test")

    with tempfile.TemporaryDirectory(prefix="novacore-launcher-dispatch-") as temp_name:
        repo = pathlib.Path(temp_name)
        (repo / "sysmodules/rosalina/source").mkdir(parents=True)
        (repo / "sysmodules/rosalina/include").mkdir(parents=True)
        shutil.copy2(FIXTURE_DIR / "menus.c.pinned-snippet", repo / "sysmodules/rosalina/source/menus.c")
        shutil.copy2(FIXTURE_DIR / "menu.c.pinned-launch-loop", repo / "sysmodules/rosalina/source/menu.c")
        shutil.copy2(FIXTURE_DIR / "Makefile.rosalina.pinned", repo / "sysmodules/rosalina/Makefile")

        run([git, "init", "-q"], repo)
        run([git, "config", "user.email", "test@example.invalid"], repo)
        run([git, "config", "user.name", "NoVaCORE tests"], repo)
        run([git, "add", "."], repo)
        run([git, "commit", "-qm", "pinned Luma source fixtures"], repo)

        for patch in (PATCH_1, PATCH_2):
            run([git, "apply", "--check", str(patch)], repo)
            run([git, "apply", str(patch)], repo)
        # The dispatch is deliberately applied by the same small-anchor
        # patcher used by the real integration script, not by the Makefile patch.
        patch_novalauncher_dispatch(repo)

        menu = (repo / "sysmodules/rosalina/source/menu.c").read_text(encoding="utf-8")
        makefile = (repo / "sysmodules/rosalina/Makefile").read_text(encoding="utf-8")
        legacy = (repo / "sysmodules/rosalina/source/menus.c").read_text(encoding="utf-8")
        assert '#include "novacore/novalauncher.h"' in menu
        assert "NovaLauncher_Show();" in menu
        assert "menuShow(&rosalinaMenu);" not in menu
        assert "PluginLoader__UpdateMenu();" in menu
        assert "source/novacore" in makefile
        assert "include/novacore" in makefile
        assert "Menu rosalinaMenu" in legacy
        assert '"NoVaCORE..."' in legacy

        # The default Luma combo is not redefined; NovaLauncher receives the
        # same dispatch point and has a separate emergency legacy-menu route.
        launcher_source = (ROOT / "firmware/luma/novalauncher.c").read_text(encoding="utf-8")
        assert "NovaLauncher_IsLegacyShortcutHeld(held, menuCombo)" in launcher_source
        assert "menuShow(&rosalinaMenu);" in launcher_source
        assert "? 100 : -1" in launcher_source
        assert "waitInputWithTimeoutEx(&held, wait_ms)" in launcher_source
        model_source = (ROOT / "firmware/launcher/launcher_model.c").read_text(encoding="utf-8")
        assert '"Quick start"' in model_source
        assert 'ACTION_ITEM("NovaHome", "NovaHome", NOVA_LAUNCHER_NOVAHOME)' in model_source
        assert '"Installed SD applications and demos can be launched"' in model_source
        assert '"Old 3DS 300 MHz mode: unsupported"' in model_source
        assert 'NOVA_LAUNCHER_ACTION_TOGGLE_ADVANCED_MODE' in model_source
        assert 'NOVA_LAUNCHER_COMPATIBILITY' in model_source
        assert 'NOVA_LAUNCHER_NOVAHOME' in model_source
        assert 'NOVA_LAUNCHER_COMMUNITY' in model_source
        assert 'NOVA_LAUNCHER_UPDATE_CENTER' in model_source
        assert 'NOVA_LAUNCHER_RECOVERY_CENTER' in model_source
        assert 'Failures handled by NoVa adapters use NOVA-xxxx codes.' in model_source
        assert 'This is a NoVa-owned informational condition' not in model_source
        assert 'NOVA_ERROR_PULSE_BACKEND_NOT_CONFIGURED' not in model_source
        renderer_source = (ROOT / "firmware/luma/novalauncher.c").read_text(encoding="utf-8")
        disabled_branch = renderer_source.split("if (g_nova_pulse.state == NOVA_PULSE_DISABLED)", 1)[1].split("if (g_nova_pulse.has_error)", 1)[0]
        assert 'NOVA-1901' not in disabled_branch
        assert 'not an error.' in disabled_branch
        assert 'A: NoVa code details' not in disabled_branch
        assert 'INFO_ITEM("NovaPulse active sessions: disabled by default"' in model_source
        error_source = (ROOT / 'app/source/diagnostics/error_catalog.c').read_text(encoding='utf-8')
        assert '"NOVA-1901"' in error_source
        title_source = (ROOT / 'firmware/luma/novahome_titles.c').read_text(encoding='utf-8')
        assert 'AM_GetTitleList' in title_source and 'AM_GetTitleProductCode' in title_source
        assert 'NS_LaunchTitle' in title_source
        assert 'NOVA_TITLE_CATEGORY_APPLICATION' in title_source
        error_center = (ROOT / 'docs/ERROR_CENTER.md').read_text(encoding='utf-8')
        assert 'plain' in error_center and 'DISABLED' in error_center
        assert 'does not open Error' in error_center
        assert '`NOVA-1901` is reserved for a different situation' in error_center
        assert 'The normal page displays `NOVA-1901`' not in error_center
        assert 'model->page == NOVA_LAUNCHER_COMMUNITY && index == 0U' not in model_source
        assert 'model->page == NOVA_LAUNCHER_UPDATE_CENTER && index == 0U' not in model_source
        assert 'spoof' in (ROOT / 'docs/CTGP7_COMPATIBILITY.md').read_text(encoding='utf-8').lower()
        assert 'no network requests' in (ROOT / 'BUILD_REPORT.md').read_text(encoding='utf-8').lower()

    print("NoVaCORE NovaLauncher dispatch patch and legacy fallback: PASS")


if __name__ == "__main__":
    main()
