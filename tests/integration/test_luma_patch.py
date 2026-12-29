#!/usr/bin/env python3
"""Apply the NoVaCORE patch to pinned Rosalina context and validate safe callbacks."""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = ROOT / "firmware/luma/patches/0001-add-novacore-rosalina-submenu.patch"
FIXTURE = ROOT / "tests/integration/fixtures/menus.c.pinned-snippet"
MODULE_SOURCE = ROOT / "firmware/luma/rosalina_novacore.c"


def run(command: list[str], cwd: pathlib.Path) -> None:
    subprocess.run(command, cwd=cwd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def write_stubs(root: pathlib.Path) -> None:
    stubs = root / "stubs"
    (stubs / "3ds").mkdir(parents=True)
    (stubs / "3ds.h").write_text(
        "#ifndef TEST_3DS_H\n#define TEST_3DS_H\n#include <stdbool.h>\n#endif\n",
        encoding="utf-8",
    )
    (stubs / "menu.h").write_text(r'''#ifndef TEST_MENU_H
#define TEST_MENU_H
#include <stdbool.h>
typedef enum MenuItemAction { MENU_END = 0, METHOD = 1, MENU = 2 } MenuItemAction;
typedef struct Menu Menu;
typedef struct MenuItem {
    const char *title;
    MenuItemAction action_type;
    union { struct Menu *menu; void (*method)(void); };
    bool (*visibility)(void);
} MenuItem;
struct Menu { const char *title; MenuItem items[25]; };
#endif
''', encoding="utf-8")
    (stubs / "novacore.h").write_text(
        '#ifndef TEST_NOVACORE_H\n#define TEST_NOVACORE_H\n#include "menu.h"\nextern Menu noVaCoreMenu;\n#endif\n',
        encoding="utf-8",
    )


def main() -> None:
    git = shutil.which("git")
    cc = shutil.which("cc")
    if not git or not cc:
        raise SystemExit("git and a C compiler are required for this integration test")
    if not PATCH.is_file() or not FIXTURE.is_file() or not MODULE_SOURCE.is_file():
        raise SystemExit("patch, source module or pinned source fixture is missing")

    with tempfile.TemporaryDirectory(prefix="novacore-luma-patch-") as temp:
        repo = pathlib.Path(temp)
        (repo / "sysmodules/rosalina/source").mkdir(parents=True)
        (repo / "sysmodules/rosalina/include").mkdir(parents=True)
        menus = repo / "sysmodules/rosalina/source/menus.c"
        menus.write_bytes(FIXTURE.read_bytes())
        run([git, "init", "-q"], repo)
        run([git, "config", "user.email", "test@example.invalid"], repo)
        run([git, "config", "user.name", "NoVaCORE tests"], repo)
        run([git, "add", "."], repo)
        run([git, "commit", "-qm", "pinned Luma menu fixture"], repo)
        run([git, "apply", "--check", str(PATCH)], repo)
        run([git, "apply", str(PATCH)], repo)

        patched = menus.read_text(encoding="utf-8")
        assert '#include "novacore.h"' in patched
        assert '        { "NoVaCORE...", MENU, .menu = &noVaCoreMenu },' in patched
        header = repo / "sysmodules/rosalina/include/novacore.h"
        module = repo / "sysmodules/rosalina/source/novacore.c"
        assert header.is_file() and module.is_file()
        source = module.read_text(encoding="utf-8")

        # All sections must be native Rosalina submenus, not custom blocking pages.
        for page in (
            '"Overview...", MENU',
            '"Performance...", MENU',
            '"Game Profiles...", MENU',
            '"Appearance...", MENU',
            '"About...", MENU',
            '"Credits...", MENU',
        ):
            assert page in source, f"missing native submenu: {page}"

        # NoVaCORE must never take over Rosalina's framebuffer or HID loop.
        for forbidden in (
            "Draw_", "waitInput(", "menuEnter(", "menuLeave(",
            "DispMessage(", "svcCreateThread", "FSUSER_",
        ):
            assert forbidden not in source, f"unsafe UI/lifecycle call present: {forbidden}"
        assert "Sajdeczek" in source
        assert "0.11.0-dev" in source

        write_stubs(repo)
        harness = repo / "harness.c"
        harness.write_text(r'''#include <assert.h>
#include <string.h>
#include "stubs/menu.h"
#include "stubs/novacore.h"
#include "sysmodules/rosalina/source/novacore.c"
int main(void)
{
    assert(noVaCoreMenu.items[0].action_type == MENU);
    assert(noVaCoreMenu.items[1].action_type == MENU);
    assert(noVaCoreMenu.items[2].action_type == MENU);
    assert(noVaCoreMenu.items[3].action_type == MENU);
    assert(noVaCoreMenu.items[4].action_type == MENU);
    assert(noVaCoreMenu.items[5].action_type == MENU);
    assert(strcmp(novaAppearanceMenu.items[0].title, "Compact preference: ON (reserved)") == 0);
    novaToggleCompactPreference();
    assert(strcmp(novaAppearanceMenu.items[0].title, "Compact preference: OFF (reserved)") == 0);
    novaToggleAccentPreference();
    assert(strcmp(novaAppearanceMenu.items[1].title, "Accent preference: AMBER (reserved)") == 0);
    novaToggleExtendedPreference();
    assert(strcmp(novaAppearanceMenu.items[2].title, "Extended details: ON (reserved)") == 0);
    novaResetAppearancePreferences();
    assert(strcmp(novaAppearanceMenu.items[0].title, "Compact preference: ON (reserved)") == 0);
    assert(strcmp(novaAppearanceMenu.items[1].title, "Accent preference: TEAL (reserved)") == 0);
    assert(strcmp(novaAppearanceMenu.items[2].title, "Extended details: OFF (reserved)") == 0);
    return 0;
}
''', encoding="utf-8")
        executable = repo / "harness"
        result = subprocess.run(
            [cc, "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-fsanitize=address,undefined",
             "-I", str(repo / "stubs"), "-I", str(repo), str(harness), "-o", str(executable)],
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            raise SystemExit(result.stderr)
        subprocess.run([str(executable)], check=True)

    print("NoVaCORE native submenu patch + callback safety + preference tests: PASS")


if __name__ == "__main__":
    main()
