#!/usr/bin/env python3
"""Validate the NoVa-branded early boot menu and optional BAX toggle."""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import tempfile
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from nova_boot_menu import HELPER_SOURCE, patch_nova_boot_menu  # noqa: E402

FIXTURE = ROOT / "tests/integration/fixtures/config.c.pinned-snippet"


def test_source_patch() -> None:
    with tempfile.TemporaryDirectory(prefix="nova-boot-menu-") as temp_name:
        repo = pathlib.Path(temp_name)
        target = repo / "arm9/source/config.c"
        target.parent.mkdir(parents=True)
        shutil.copy2(FIXTURE, target)
        patch_nova_boot_menu(repo)
        first = target.read_text(encoding="utf-8")
        patch_nova_boot_menu(repo)
        second = target.read_text(encoding="utf-8")
        assert first == second, "boot menu patch is not idempotent"
        for expected in (
            "NoVaCORE BOOT MENU",
            "NOVA_BOOT_MENU_ACCENT",
            "novaToggleBaxAnimation",
            "novaDrawBaxBootStatus(NULL)",
            "BAX: ON (X)",
            "MENU_BUTTONS | BUTTON_X | BUTTON_Y",
            "NovaHome auto: %s (Y) | %s",
            "Luma compatibility payloads",
            "Save and continue boot",
        ):
            assert expected in second, f"missing boot menu integration: {expected}"
        assert "Boot chainloader\"," not in second
        assert "Save and exit\"" not in second


def test_bax_file_toggle_runtime() -> None:
    compiler = shutil.which("cc") or shutil.which("gcc")
    if not compiler:
        raise SystemExit("C compiler is required for BAX boot-toggle test")

    harness = r'''
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef uint32_t u32;
typedef uint8_t u8;
#define SPACING_Y 10
#define BUTTON_X (1u << 10)
static bool stage_present;
static bool chain_marker_present;
static bool active_present;
static bool disabled_present;
static bool fail_copy;
static bool fail_copy_partial;
static bool fail_delete_active;
static bool fail_delete_autostart;
static bool fail_write;
static bool autostart_disabled;
static char last_draw[160];
static u32 getFileSize(const char *path)
{
    if (strcmp(path, "sdmc:/bax/boot.firm") == 0) return stage_present ? 128u : 0u;
    if (strcmp(path, "sdmc:/bax/novacore_bax_chain.enabled") == 0) return chain_marker_present ? 48u : 0u;
    if (strcmp(path, "sdmc:/bax/novacore_intro.bax") == 0) return active_present ? 64u : 0u;
    if (strcmp(path, "sdmc:/bax/novacore_intro.bax.disabled") == 0) return disabled_present ? 64u : 0u;
    if (strcmp(path, "sdmc:/novacore_autostart.disabled") == 0) return autostart_disabled ? 1u : 0u;
    return 0u;
}
static bool fileWrite(const void *buffer, const char *path, u32 size)
{
    (void)buffer; (void)size;
    if (fail_write || strcmp(path, "sdmc:/novacore_autostart.disabled") != 0) return false;
    autostart_disabled = true;
    return true;
}
static bool fileCopy(const char *src, const char *dst, bool replace, void *buffer, size_t buffer_size)
{
    (void)replace; (void)buffer; (void)buffer_size;
    if (fail_copy) {
        if (fail_copy_partial && strcmp(dst, "sdmc:/bax/novacore_intro.bax.disabled") == 0)
            disabled_present = true;
        return false;
    }
    if (strcmp(src, "sdmc:/bax/novacore_intro.bax") == 0 &&
        strcmp(dst, "sdmc:/bax/novacore_intro.bax.disabled") == 0) {
        if (!active_present || disabled_present) return false;
        disabled_present = true;
        return true;
    }
    if (strcmp(src, "sdmc:/bax/novacore_intro.bax.disabled") == 0 &&
        strcmp(dst, "sdmc:/bax/novacore_intro.bax") == 0) {
        if (!disabled_present || active_present) return false;
        active_present = true;
        return true;
    }
    return false;
}
static bool fileDelete(const char *path)
{
    if (strcmp(path, "sdmc:/bax/novacore_intro.bax") == 0) {
        if (fail_delete_active) return false;
        active_present = false;
        return true;
    }
    if (strcmp(path, "sdmc:/bax/novacore_intro.bax.disabled") == 0) {
        disabled_present = false;
        return true;
    }
    if (strcmp(path, "sdmc:/novacore_autostart.disabled") == 0) {
        if (fail_delete_autostart) return false;
        autostart_disabled = false;
        return true;
    }
    return false;
}
static u32 drawString(bool top, u32 x, u32 y, u32 color, const char *str)
{
    (void)top; (void)x; (void)y; (void)color;
    (void)snprintf(last_draw, sizeof(last_draw), "%s", str);
    return 0;
}
'''
    source = harness + "\n" + HELPER_SOURCE + r'''
int main(void)
{
    u8 scratch[16];
    (void)scratch;
    stage_present = false;
    active_present = true;
    if (novaToggleBaxAnimation() || !active_present || disabled_present) return 1;

    stage_present = true;
    chain_marker_present = true;
    if (!novaToggleBaxAnimation() || active_present || !disabled_present) return 2;
    if (!novaToggleBaxAnimation() || !active_present || disabled_present) return 3;

    fail_copy = true;
    fail_copy_partial = true;
    if (novaToggleBaxAnimation() || !active_present || disabled_present) return 4;
    fail_copy = false;
    fail_copy_partial = false;

    fail_delete_active = true;
    if (novaToggleBaxAnimation() || !active_present || disabled_present) return 5;
    fail_delete_active = false;

    /* Autostart defaults ON, Y persists an opt-out marker, and Y re-enables it. */
    if (getFileSize("sdmc:/novacore_autostart.disabled") != 0u) return 6;
    if (!novaToggleHomeAutostart() || !autostart_disabled) return 7;
    fail_delete_autostart = true;
    if (novaToggleHomeAutostart() || !autostart_disabled) return 8;
    fail_delete_autostart = false;
    if (!novaToggleHomeAutostart() || autostart_disabled) return 9;
    fail_write = true;
    if (novaToggleHomeAutostart() || autostart_disabled) return 10;
    fail_write = false;

    novaDrawBaxBootStatus(NULL);
    if (strstr(last_draw, "NovaHome auto: ON") == NULL) return 11;
    if (strstr(last_draw, "BAX: ON") == NULL) return 12;
    return 0;
}
'''
    with tempfile.TemporaryDirectory(prefix="nova-bax-runtime-") as temp_name:
        c_file = pathlib.Path(temp_name) / "test_bax.c"
        executable = pathlib.Path(temp_name) / "test_bax"
        c_file.write_text(source, encoding="utf-8")
        subprocess.run(
            [compiler, "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic",
             "-fsanitize=address,undefined", str(c_file), "-o", str(executable)],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        subprocess.run([str(executable)], check=True)


def main() -> None:
    test_source_patch()
    test_bax_file_toggle_runtime()
    print("NoVaCORE early boot menu patch + BAX toggle runtime: PASS")


if __name__ == "__main__":
    main()
