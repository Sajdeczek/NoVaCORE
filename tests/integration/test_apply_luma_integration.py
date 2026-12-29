#!/usr/bin/env python3
"""Exercise the complete additive Luma integration and its idempotent refresh."""
from __future__ import annotations

import importlib.util
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
FIXTURE_DIR = ROOT / "tests/integration/fixtures"
SCRIPT = ROOT / "tools/apply_luma_integration.py"


def run(command: list[str], cwd: pathlib.Path) -> str:
    result = subprocess.run(command, cwd=cwd, check=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True)
    return result.stdout.strip()


def main() -> None:
    git = shutil.which("git")
    if not git:
        raise SystemExit("git is required for the Luma integration script test")

    sys.path.insert(0, str(SCRIPT.parent))
    spec = importlib.util.spec_from_file_location("novacore_apply_luma", SCRIPT)
    if spec is None or spec.loader is None:
        raise SystemExit("Could not load apply_luma_integration.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    with tempfile.TemporaryDirectory(prefix="novacore-apply-luma-") as temp_name:
        repo = pathlib.Path(temp_name) / "Luma3DS"
        (repo / "sysmodules/rosalina/source").mkdir(parents=True)
        (repo / "sysmodules/rosalina/include").mkdir(parents=True)
        (repo / "arm9/source").mkdir(parents=True)
        shutil.copy2(FIXTURE_DIR / "config.c.pinned-snippet", repo / "arm9/source/config.c")
        shutil.copy2(FIXTURE_DIR / "menu.h.pinned-startup", repo / "sysmodules/rosalina/include/menu.h")
        shutil.copy2(FIXTURE_DIR / "main.c.pinned-shell", repo / "sysmodules/rosalina/source/main.c")
        (repo / "sysmodules/rosalina/include/upstream-fixture.h").write_text(
            "/* tracked upstream include fixture */\n", encoding="utf-8"
        )
        shutil.copy2(FIXTURE_DIR / "menus.c.pinned-snippet", repo / "sysmodules/rosalina/source/menus.c")
        shutil.copy2(FIXTURE_DIR / "menu.c.pinned-launch-loop", repo / "sysmodules/rosalina/source/menu.c")
        shutil.copy2(FIXTURE_DIR / "errdisp.c.pinned-snippet", repo / "sysmodules/rosalina/source/errdisp.c")
        shutil.copy2(FIXTURE_DIR / "Makefile.rosalina.pinned", repo / "sysmodules/rosalina/Makefile")
        run([git, "init", "-q"], repo)
        run([git, "config", "user.email", "test@example.invalid"], repo)
        run([git, "config", "user.name", "NoVaCORE tests"], repo)
        run([git, "add", "."], repo)
        run([git, "commit", "-qm", "fixture"], repo)
        module.PIN = run([git, "rev-parse", "HEAD"], repo)

        original_argv = sys.argv[:]
        try:
            sys.argv = [str(SCRIPT), "--repo", str(repo)]
            assert module.main() == 0
            # Re-running the integrator must refresh only NoVa-owned files and
            # remain idempotent for both source patches.
            assert module.main() == 0
        finally:
            sys.argv = original_argv

        expected = [
            "sysmodules/rosalina/source/novacore/novalauncher.c",
            "sysmodules/rosalina/source/novacore/errdisp_map.c",
            "sysmodules/rosalina/source/novacore/novahome_storage.c",
            "sysmodules/rosalina/source/novacore/novahome_titles.c",
            "sysmodules/rosalina/source/novacore/launcher_model.c",
            "sysmodules/rosalina/source/novacore/error_catalog.c",
            "sysmodules/rosalina/source/novacore/event_log.c",
            "sysmodules/rosalina/source/novacore/home_model.c",
            "sysmodules/rosalina/source/novacore/performance_capabilities.c",
            "sysmodules/rosalina/source/novacore/update.c",
            "sysmodules/rosalina/source/novacore/sha256.c",
            "sysmodules/rosalina/source/novacore/backend.c",
            "sysmodules/rosalina/source/novacore/performance_service.c",
            "sysmodules/rosalina/include/novacore/novalauncher.h",
            "sysmodules/rosalina/include/novacore/nova/errdisp_map.h",
            "sysmodules/rosalina/include/novacore/novahome_storage.h",
            "sysmodules/rosalina/include/novacore/novahome_titles.h",
            "sysmodules/rosalina/include/novacore/launcher_model.h",
            "sysmodules/rosalina/include/novacore/nova/error_catalog.h",
            "sysmodules/rosalina/include/novacore/nova/profile_store.h",
            "sysmodules/rosalina/include/novacore/nova/game_profile.h",
            "sysmodules/rosalina/include/novacore/nova/event_log.h",
            "sysmodules/rosalina/include/novacore/nova/home_model.h",
            "sysmodules/rosalina/include/novacore/performance_capabilities.h",
            "sysmodules/rosalina/include/novacore/nova/update.h",
            "sysmodules/rosalina/include/novacore/nova/sha256.h",
            "sysmodules/rosalina/include/novacore/nova/backend.h",
            "sysmodules/rosalina/include/novacore/performance_service.h",
        ]
        for relative in expected:
            assert (repo / relative).is_file(), f"missing copied module: {relative}"

        menus = (repo / "sysmodules/rosalina/source/menus.c").read_text(encoding="utf-8")
        menu = (repo / "sysmodules/rosalina/source/menu.c").read_text(encoding="utf-8")
        assert "Menu rosalinaMenu" in menus
        assert "NovaLauncher_Show();" in menu
        assert "PluginLoader__UpdateMenu();" in menu
        assert "menuRequestNovaStartupOpen" in menu
        assert "NovaLauncher_ShouldStartAtBoot()" in menu
        main = (repo / "sysmodules/rosalina/source/main.c").read_text(encoding="utf-8")
        assert "novaStartupRequestSent" in main
        assert "menuRequestNovaStartupOpen();" in main
        config = (repo / "arm9/source/config.c").read_text(encoding="utf-8")
        assert "NoVaCORE BOOT MENU" in config
        assert "BUTTON_X | BUTTON_Y" in config
        errdisp = (repo / "sysmodules/rosalina/source/errdisp.c").read_text(encoding="utf-8")
        assert '#include "novacore/nova/errdisp_map.h"' in errdisp
        assert "NoVaCORE Error Center - NOVA-" in errdisp
        assert "ERRF_FormatError(buf, info, false)" in errdisp
        assert "nova_errdisp_summary_from_class(novaClass)" in errdisp
        assert "ERRF_GetNovaErrorClass" in errdisp
        launcher = (repo / "sysmodules/rosalina/source/novacore/novalauncher.c").read_text(encoding="utf-8")
        assert '#include "performance_service.h"' in launcher
        assert "nova_performance_apply(NOVA_PERFORMANCE_TOGGLE_CPU_BOOST" in launcher
        assert "nova_performance_apply(NOVA_PERFORMANCE_TOGGLE_L2_CACHE" in launcher
        assert launcher.count("N3DSMenu_ChangeClockRate();") == 1  # one narrow Luma hardware adapter
        assert launcher.count("N3DSMenu_EnableDisableL2Cache();") == 1  # one narrow Luma hardware adapter
        assert "NOVA_BACKEND_CAP_NOVA_PERFORMANCE_POLICY" in (repo / "sysmodules/rosalina/include/novacore/nova/backend.h").read_text(encoding="utf-8")
        assert "NOVA_LAUNCHER_INPUT_TESTER" in launcher
        assert "NOVA_LAUNCHER_QUICK_PANEL" in launcher
        assert "hidCircleRead(&circle)" in launcher
        home_model = (repo / "sysmodules/rosalina/source/novacore/home_model.c").read_text(encoding="utf-8")
        assert "NOVA_HOME_ID_INPUT_TESTER" in home_model
        assert "NOVA_HOME_ID_QUICK_PANEL" in home_model

    print("NoVaCORE Luma integration, native ErrDisp presentation, boot menu, startup hook and idempotence: PASS")


if __name__ == "__main__":
    main()
