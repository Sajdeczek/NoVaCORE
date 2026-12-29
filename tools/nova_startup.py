#!/usr/bin/env python3
"""Add a one-shot, user-disableable NovaHome open after the system shell starts.

This runs inside the existing Rosalina thread only after the Home Menu shell
has opened. It does not autoboot a .3dsx or replace Nintendo's HOME Menu.
"""
from __future__ import annotations

from pathlib import Path

SENTINEL = "menuRequestNovaStartupOpen"


def patch_nova_startup(repo: Path) -> None:
    menu_c = repo / "sysmodules/rosalina/source/menu.c"
    menu_h = repo / "sysmodules/rosalina/include/menu.h"
    main_c = repo / "sysmodules/rosalina/source/main.c"
    launcher_h = repo / "sysmodules/rosalina/include/novacore/novalauncher.h"

    for path in (menu_c, menu_h, main_c, launcher_h):
        if not path.is_file():
            raise FileNotFoundError(f"Pinned Rosalina startup source is missing: {path.relative_to(repo)}")

    menu_text = menu_c.read_text(encoding="utf-8")
    menu_h_text = menu_h.read_text(encoding="utf-8")
    main_text = main_c.read_text(encoding="utf-8")
    launcher_h_text = launcher_h.read_text(encoding="utf-8")

    if SENTINEL in menu_text and "novaStartupRequestSent" in main_text:
        required = (
            "NovaLauncher_ShouldStartAtBoot()",
            "NovaLauncher_Show();",
            "750 * 1000 * 1000LL",
        )
        missing = [item for item in required if item not in menu_text]
        if missing or "menuRequestNovaStartupOpen();" not in main_text:
            raise RuntimeError("Partial NoVa startup integration; missing: " + ", ".join(missing))
        return

    if SENTINEL in menu_text or "novaStartupRequestSent" in main_text:
        raise RuntimeError("Partial NoVa startup integration detected; refusing to overwrite")

    include_anchor = '#include "novacore/novalauncher.h"'
    if menu_text.count(include_anchor) != 1:
        raise RuntimeError("NovaLauncher header include missing from pinned menu.c")
    menu_text = menu_text.replace(
        include_anchor,
        include_anchor + "\n\nstatic volatile u32 novaStartupOpenPending = 0;\n\n"
        "void menuRequestNovaStartupOpen(void)\n"
        "{\n"
        "    __sync_lock_test_and_set(&novaStartupOpenPending, 1);\n"
        "}\n\n"
        "static bool novaConsumeStartupOpen(void)\n"
        "{\n"
        "    return __sync_lock_test_and_set(&novaStartupOpenPending, 0) != 0;\n"
        "}\n",
        1,
    )

    loop_anchor = """        if (menuShouldExit)
            continue;

        Cheat_ApplyCheats();"""
    loop_replacement = """        if (menuShouldExit)
            continue;

        /* One-shot NoVaHome startup after the system shell has opened. This
         * reuses the established menu thread/framebuffer lifecycle and adds
         * no resident worker or polling while a game is running. */
        if (!g_blockMenuOpen && novaConsumeStartupOpen() && NovaLauncher_ShouldStartAtBoot())
        {
            svcSleepThread(750 * 1000 * 1000LL);
            if (!menuShouldExit && !preTerminationRequested)
            {
                menuEnter();
                if (isN3DS) N3DSMenu_UpdateStatus();
                PluginLoader__UpdateMenu();
                NovaLauncher_Show();
                menuLeave();
            }
            continue;
        }

        Cheat_ApplyCheats();"""
    if menu_text.count(loop_anchor) != 1:
        raise RuntimeError("Pinned menu thread loop anchor changed; refusing startup patch")
    menu_text = menu_text.replace(loop_anchor, loop_replacement, 1)

    menu_h_anchor = "void menuThreadMain(void);"
    if menu_h_text.count(menu_h_anchor) != 1:
        raise RuntimeError("Pinned menu.h thread declaration changed")
    menu_h_text = menu_h_text.replace(
        menu_h_anchor,
        "void menuRequestNovaStartupOpen(void);\n" + menu_h_anchor,
        1,
    )

    launcher_anchor = "void NovaLauncher_Show(void);"
    if launcher_h_text.count(launcher_anchor) != 1:
        raise RuntimeError("NovaLauncher public declaration changed")
    launcher_h_text = launcher_h_text.replace(
        launcher_anchor,
        "bool NovaLauncher_ShouldStartAtBoot(void);\n" + launcher_anchor,
        1,
    )

    handler_anchor = "static void handleShellNotification(u32 notificationId)"
    if main_text.count(handler_anchor) != 1:
        raise RuntimeError("Pinned shell notification handler changed")
    main_text = main_text.replace(
        handler_anchor,
        "static bool novaStartupRequestSent = false;\n\n" + handler_anchor,
        1,
    )
    shell_anchor = """        handleShellOpened();
        menuShouldExit = false;"""
    shell_replacement = """        handleShellOpened();
        menuShouldExit = false;
        /* The 0x213 notification also occurs during initial system startup.
         * Queue NovaHome only once per Rosalina lifetime, not on every return
         * from a game to the HOME Menu. The boot-menu SD flag can opt out. */
        if (!novaStartupRequestSent)
        {
            novaStartupRequestSent = true;
            menuRequestNovaStartupOpen();
        }"""
    if main_text.count(shell_anchor) != 1:
        raise RuntimeError("Pinned Shell-open notification block changed")
    main_text = main_text.replace(shell_anchor, shell_replacement, 1)

    menu_c.write_text(menu_text, encoding="utf-8")
    menu_h.write_text(menu_h_text, encoding="utf-8")
    main_c.write_text(main_text, encoding="utf-8")
    launcher_h.write_text(launcher_h_text, encoding="utf-8")
