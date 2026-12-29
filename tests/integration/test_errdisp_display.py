#!/usr/bin/env python3
"""Compile and exercise the patched pinned-Luma ErrDisp renderer with stubs."""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests/integration/fixtures/errdisp.c.pinned-snippet"
PATCH = ROOT / "firmware/luma/patches/0003-novacore-errdisp.patch"


def main() -> None:
    git = shutil.which("git")
    cc = shutil.which("cc")
    if not git or not cc:
        raise SystemExit("git and a C compiler are required for the ErrDisp integration test")

    with tempfile.TemporaryDirectory(prefix="novacore-errdisp-") as temp_name:
        temp = pathlib.Path(temp_name)
        repo = temp / "repo"
        source = repo / "sysmodules/rosalina/source/errdisp.c"
        source.parent.mkdir(parents=True)
        shutil.copy2(FIXTURE, source)
        subprocess.run([git, "init", "-q"], cwd=repo, check=True)
        subprocess.run([git, "apply", "--check", str(PATCH)], cwd=repo, check=True)
        subprocess.run([git, "apply", str(PATCH)], cwd=repo, check=True)

        stubs = temp / "stubs"
        stubs.mkdir()
        (stubs / "3ds.h").write_text(r'''#ifndef TEST_3DS_H
#define TEST_3DS_H
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
typedef uint32_t u32;
typedef uint32_t Handle;
#define RM_FS 0x11U
#define R_MODULE(value) (((uint32_t)(value) >> 10U) & 0xFFU)
enum {
    ERRF_ERRTYPE_GENERIC = 0,
    ERRF_ERRTYPE_CORRUPTED = 1,
    ERRF_ERRTYPE_CARD_REMOVED = 2,
    ERRF_ERRTYPE_EXCEPTION = 3,
    ERRF_ERRTYPE_FAILURE = 4,
    ERRF_ERRTYPE_LOG_ONLY = 5,
    ERRF_ERRTYPE_NAND_DAMAGED = 6
};
typedef struct ERRF_FatalErrInfo {
    u32 type;
    u32 resCode;
} ERRF_FatalErrInfo;
#endif
''', encoding="utf-8")
        (stubs / "draw.h").write_text(r'''#ifndef TEST_DRAW_H
#define TEST_DRAW_H
#include <3ds.h>
#define COLOR_RED 1U
#define COLOR_WHITE 2U
#define SPACING_Y 12U
void Draw_Lock(void);
u32 Draw_DrawString(u32 x, u32 y, u32 color, const char *text);
void Draw_FlushFramebuffer(void);
void Draw_Unlock(void);
#endif
''', encoding="utf-8")
        for name in ("errdisp.h", "menu.h", "memory.h", "ifile.h"):
            (stubs / name).write_text("/* test stub */\n", encoding="utf-8")
        overlay_include = temp / "overlay_include" / "novacore" / "nova"
        overlay_include.mkdir(parents=True)
        for header_name in ("errdisp_map.h", "error_catalog.h", "profile_store.h", "game_profile.h"):
            shutil.copy2(ROOT / "app/include/nova" / header_name, overlay_include / header_name)
        (stubs / "fmt.h").write_text(r'''#ifndef TEST_FMT_H
#define TEST_FMT_H
#include <3ds.h>
int ERRF_FormatError(char *out, const ERRF_FatalErrInfo *info, bool is_log_file);
#endif
''', encoding="utf-8")

        harness = temp / "harness.c"
        harness.write_text(r'''#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <3ds.h>
#include "draw.h"

static char g_lines[4][256];
static unsigned int g_line_count;
void Draw_Lock(void) { }
void Draw_FlushFramebuffer(void) { }
void Draw_Unlock(void) { }
u32 Draw_DrawString(u32 x, u32 y, u32 color, const char *text)
{
    (void)x; (void)color;
    if (g_line_count < 4U) {
        snprintf(g_lines[g_line_count], sizeof(g_lines[g_line_count]), "%s", text);
    }
    ++g_line_count;
    return y + 10U;
}
int ERRF_FormatError(char *out, const ERRF_FatalErrInfo *info, bool is_log_file)
{
    (void)is_log_file;
    return sprintf(out, "Native result: 0x%08lx", (unsigned long)info->resCode);
}
#include "sysmodules/rosalina/source/errdisp.c"

static void run_case(u32 type, u32 result, const char *expected_code,
                     const char *expected_summary)
{
    ERRF_FatalErrInfo info;
    info.type = type;
    info.resCode = result;
    memset(g_lines, 0, sizeof(g_lines));
    g_line_count = 0U;
    ERRF_DisplayError(&info);
    assert(g_line_count == 4U);
    assert(strstr(g_lines[0], "NoVaCORE Error Center") != NULL);
    assert(strstr(g_lines[0], expected_code) != NULL);
    assert(strstr(g_lines[1], expected_summary) != NULL);
    assert(strstr(g_lines[2], "Native result") != NULL);
    assert(strstr(g_lines[2], "0x") != NULL);
    assert(strstr(g_lines[3], "reboot") != NULL);
}

int main(void)
{
    run_case(ERRF_ERRTYPE_CARD_REMOVED, 0xA1U, "NOVA-2001", "Removable media is unavailable");
    run_case(ERRF_ERRTYPE_NAND_DAMAGED, 0xB2U, "NOVA-2002", "NAND/storage integrity");
    run_case(ERRF_ERRTYPE_GENERIC, (0x11U << 10U), "NOVA-2003", "filesystem/storage operation");
    run_case(ERRF_ERRTYPE_EXCEPTION, 0xC3U, "NOVA-2101", "CPU exception");
    run_case(ERRF_ERRTYPE_FAILURE, 0xD4U, "NOVA-2201", "system component");
    run_case(ERRF_ERRTYPE_GENERIC, 0x01U, "NOVA-2202", "system fatal error");
    run_case(ERRF_ERRTYPE_CORRUPTED, 0xE4U, "NOVA-2FFF", "does not recognize");
    run_case(99U, 0xE5U, "NOVA-2FFF", "does not recognize");
    puts("NoVaCORE ErrDisp screen mapping + native-diagnostic preservation: PASS");
    return 0;
}
''', encoding="utf-8")
        executable = temp / "harness"
        subprocess.run(
            [cc, "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-I", str(stubs),
             "-I", str(temp / "overlay_include"), "-I", str(temp / "overlay_include" / "novacore"),
             "-I", str(repo / "sysmodules/rosalina/include"),
             "-I", str(repo), str(harness), str(ROOT / "app/source/diagnostics/errdisp_map.c"),
             str(ROOT / "app/source/diagnostics/error_catalog.c"), "-o", str(executable)],
            check=True,
        )
        subprocess.run([str(executable)], check=True)


if __name__ == "__main__":
    main()
