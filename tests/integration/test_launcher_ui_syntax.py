#!/usr/bin/env python3
"""Host syntax-check the 3DS companion renderer using a narrow libctru stub."""
from __future__ import annotations

import pathlib
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]

STUB = r'''#ifndef TEST_3DS_H
#define TEST_3DS_H
#include <stdbool.h>
#include <stdint.h>
typedef uint32_t u32;
typedef int32_t Result;
typedef uint16_t u16;
typedef uint64_t u64;
typedef struct AM_TitleInfo { u64 titleID; u64 size; u16 version; u32 titleType; } AM_TitleInfo;
typedef enum FS_MediaType { MEDIATYPE_SD = 1, MEDIATYPE_NAND = 2 } FS_MediaType;
typedef struct PrintConsole { int unused; } PrintConsole;
#define GFX_TOP 0
#define GFX_BOTTOM 1
#define MEMREGION_APPLICATION 0
#define KEY_START (1U << 0)
#define KEY_UP (1U << 1)
#define KEY_DOWN (1U << 2)
#define KEY_A (1U << 3)
#define KEY_B (1U << 4)
#define KEY_X (1U << 5)
#define KEY_Y (1U << 6)
#define KEY_LEFT (1U << 7)
#define KEY_RIGHT (1U << 8)
#define KEY_L (1U << 9)
#define KEY_R (1U << 10)
#define KEY_ZL (1U << 11)
#define KEY_ZR (1U << 12)
#define R_SUCCEEDED(value) ((value) >= 0)
#define R_FAILED(value) ((value) < 0)
Result amInit(void);
void amExit(void);
Result AM_GetTitleCount(FS_MediaType media, u32 *count);
Result AM_GetTitleList(u32 *read, FS_MediaType media, u32 count, u64 *ids);
Result AM_GetTitleInfo(FS_MediaType media, u32 count, u64 *ids, AM_TitleInfo *info);
Result AM_GetTitleProductCode(FS_MediaType media, u64 id, char *product_code);
void gfxInitDefault(void);
void gfxExit(void);
void gfxFlushBuffers(void);
void gfxSwapBuffers(void);
void consoleInit(int screen, PrintConsole *console);
void consoleSelect(PrintConsole *console);
void consoleClear(void);
void hidScanInput(void);
u32 hidKeysDown(void);
bool aptMainLoop(void);
void gspWaitForVBlank(void);
Result APT_CheckNew3DS(bool *is_new);
Result APT_GetAppCpuTimeLimit(u32 *limit);
u32 osGetApplicationMemType(void);
u32 osGetMemRegionSize(int region);
u32 osGetMemRegionUsed(int region);
#endif
'''


def main() -> None:
    cc = "cc"
    with tempfile.TemporaryDirectory(prefix="novacore-launcher-ui-") as temp_name:
        temp = pathlib.Path(temp_name)
        (temp / "3ds.h").write_text(STUB, encoding="utf-8")
        sources = [
            ROOT / "app/source/ui/ui.c",
            ROOT / "app/source/diagnostics/collector.c",
            ROOT / "app/source/core/metrics.c",
            ROOT / "firmware/launcher/launcher_model.c",
            ROOT / "app/source/diagnostics/error_catalog.c",
            ROOT / "app/source/diagnostics/error_bridge.c",
            ROOT / "app/source/diagnostics/event_log.c",
            ROOT / "app/source/community/community_status.c",
            ROOT / "app/source/home/home_model.c",
            ROOT / "app/source/home/home_store.c",
            ROOT / "app/source/storage/home_fs.c",
            ROOT / "app/source/titles/title_catalog.c",
            ROOT / "app/source/titles/title_scan_3ds.c",
            ROOT / "app/source/titles/title_scan_homebrew_3ds.c",
        ]
        common = [cc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-pedantic", "-O2",
                  "-I", str(temp), "-I", str(ROOT / "app/include"),
                  "-I", str(ROOT / "firmware/launcher")]
        for index, source in enumerate(sources):
            subprocess.run(
                [*common, "-c", str(source), "-o", str(temp / f"source-{index}.o")],
                check=True,
                capture_output=True,
                text=True,
            )
        ui_source = (ROOT / "app/source/ui/ui.c").read_text(encoding="utf-8")
        assert ui_source.count("nova_home_init(&home);") == 1, (
            "NovaHome must be initialized once; leaving and reopening its page "
            "must not discard the persisted in-memory layout"
        )
        assert "home_store_ready" in ui_source and "nova_home_store_load" in ui_source
        assert "save_home_layout_if_ready" in ui_source
    print("NoVaCORE NovaLauncher companion UI syntax tests: PASS")


if __name__ == "__main__":
    main()
