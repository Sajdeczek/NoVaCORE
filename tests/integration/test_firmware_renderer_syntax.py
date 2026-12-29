#!/usr/bin/env python3
"""Compile the native NovaLauncher firmware sources against narrow Luma/libctru stubs."""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]

THREEDS = r'''#ifndef TEST_3DS_H
#define TEST_3DS_H
#include <stdbool.h>
#include <stdint.h>
typedef uint8_t u8;
typedef int16_t s16;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int32_t s32;
typedef int64_t s64;
typedef int32_t Result;
typedef u32 FS_ArchiveID;
typedef u64 FS_Archive;
typedef struct FS_Path { int type; u32 size; const void *data; } FS_Path;
#define ARCHIVE_SDMC 9U
#define PATH_EMPTY 1
#define PATH_ASCII 3
#define FS_OPEN_READ 1U
#define FS_OPEN_WRITE 2U
#define FS_OPEN_CREATE 4U
#define R_SUCCEEDED(value) ((value) >= 0)
#define R_FAILED(value) ((value) < 0)
#define MEMREGION_APPLICATION 0
u32 osGetMemRegionSize(int region);
u32 osGetMemRegionUsed(int region);
Result APT_GetAppCpuTimeLimit(u32 *limit);
FS_Path fsMakePath(int type, const void *path);
Result FSUSER_OpenArchive(FS_Archive *archive, FS_ArchiveID id, FS_Path path);
Result FSUSER_CloseArchive(FS_Archive archive);
Result FSUSER_CreateDirectory(FS_Archive archive, FS_Path path, u32 attributes);
Result FSUSER_DeleteFile(FS_Archive archive, FS_Path path);
Result FSUSER_RenameFile(FS_Archive src_archive, FS_Path src_path, FS_Archive dst_archive, FS_Path dst_path);
typedef struct AM_TitleInfo { u64 titleID; u64 size; u16 version; u32 titleType; } AM_TitleInfo;
typedef enum FS_MediaType { MEDIATYPE_SD = 1, MEDIATYPE_NAND = 2 } FS_MediaType;
#define R_FAILED(value) ((value) < 0)
Result amInit(void);
void amExit(void);
Result AM_GetTitleCount(FS_MediaType media, u32 *count);
Result AM_GetTitleList(u32 *read, FS_MediaType media, u32 count, u64 *ids);
Result AM_GetTitleInfo(FS_MediaType media, u32 count, u64 *ids, AM_TitleInfo *info);
Result AM_GetTitleProductCode(FS_MediaType media, u64 id, char *product_code);
#define KEY_A     (1U << 0)
#define KEY_B     (1U << 1)
#define KEY_X     (1U << 2)
#define KEY_Y     (1U << 3)
#define KEY_L     (1U << 4)
#define KEY_R     (1U << 5)
#define KEY_ZL    (1U << 11)
#define KEY_ZR    (1U << 12)
#define KEY_UP    (1U << 6)
#define KEY_DOWN  (1U << 7)
#define KEY_LEFT  (1U << 9)
#define KEY_RIGHT (1U << 10)
#define KEY_START (1U << 8)
#define KEY_SELECT (1U << 13)
#define KEY_TOUCH (1U << 14)
u64 svcGetSystemTick(void);
Result svcGetSystemInfo(s64 *out, u32 type, u32 param);
typedef struct circlePosition { s16 dx; s16 dy; } circlePosition;
typedef struct touchPosition { u16 px; u16 py; } touchPosition;
u32 hidKeysHeld(void);
void hidCircleRead(circlePosition *pos);
void hidCstickRead(circlePosition *pos);
void hidTouchRead(touchPosition *pos);
void hidSetRepeatParameters(u16 delay, u16 interval);
#endif
'''

DRAW = r'''#ifndef TEST_DRAW_H
#define TEST_DRAW_H
#include <3ds.h>
#define FB_BOTTOM_SIZE (320U * 240U * 2U)
void Draw_Lock(void);
void Draw_Unlock(void);
void Draw_ClearFramebuffer(void);
void Draw_FlushFramebuffer(void);
void *Draw_GetFramebufferCache(void);
u32 Draw_GetFramebufferCacheSize(void);
void Draw_DrawCharacter(u32 x, u32 y, u32 color, char c);
u32 Draw_DrawString(u32 x, u32 y, u32 color, const char *text);
#endif
'''

MENU = r'''#ifndef TEST_MENU_H
#define TEST_MENU_H
#include <3ds.h>
typedef struct Menu { const char *title; } Menu;
extern u32 menuCombo;
extern bool isN3DS;
extern bool menuShouldExit;
u32 waitInputWithTimeout(s32 msec);
u32 waitInputWithTimeoutEx(u32 *outHeldKeys, s32 msec);
void menuShow(Menu *menu);
#endif
'''


def main() -> None:
    launcher_source = (ROOT / "firmware/luma/novalauncher.c").read_text(encoding="utf-8")
    assert "? 100 : -1" in launcher_source
    assert "waitInputWithTimeoutEx(&held, wait_ms)" in launcher_source
    assert "waitInputWithTimeoutEx(&held, 1000)" not in launcher_source
    assert "if (pressed == 0U)" in launcher_source
    assert "NOVA_LAUNCHER_INPUT_TESTER" in launcher_source
    assert "NOVA_LAUNCHER_QUICK_PANEL" in launcher_source
    assert "NOVA_HOME_ID_QUICK_PANEL" in launcher_source
    assert "hidCircleRead(&circle)" in launcher_source
    assert "hidTouchRead(&touch)" in launcher_source
    assert "/* Paint the initial Home screen before waiting for the first input. */" in launcher_source
    assert "static void nova_draw_home_dashboard(void)" in launcher_source
    assert "static void nova_draw_home_grid(void)" in launcher_source
    assert "nova_home_activate_selected" in launcher_source
    assert "nova_home_load_from_sd" in launcher_source
    assert "nova_home_save_to_sd" in launcher_source
    assert "nova_luma_home_store_load" in launcher_source
    assert "nova_luma_home_store_save" in launcher_source
    assert "nova_luma_title_scan_sd" in launcher_source
    title_draw = launcher_source.split("static void nova_draw_title_library(void)", 1)[1].split("static void nova_draw_homebrew_library", 1)[0]
    assert "nova_luma_title_scan_sd" not in title_draw, "AM title scans must not run while the framebuffer is locked"
    assert "CONTROL CENTER" in launcher_source
    assert "nova_draw_resource_monitor" in launcher_source
    assert "APT_GetAppCpuTimeLimit" in launcher_source
    assert "NOVA_HOME_ID_RESOURCE_MONITOR" in launcher_source
    home_source = (ROOT / "app/source/home/home_model.c").read_text(encoding="utf-8")
    assert "NOVA_HOME_ID_INPUT_TESTER" in home_source
    assert "NOVA_HOME_ID_QUICK_PANEL" in home_source
    storage_source = (ROOT / "firmware/luma/novahome_storage.c").read_text(encoding="utf-8")
    assert '"/novacore/home/layout.nvh"' in storage_source
    assert "IFile_Flush(&file)" in storage_source
    assert "NOVA_HOME_BACKUP_PATH" in storage_source
    assert "complete new generation is ready:" in storage_source
    assert "nova_home_store_load(model, &store)" in storage_source
    assert "nova_home_store_save(model, &store)" in storage_source
    assert "Failures handled by NoVa adapters use NOVA-xxxx codes." in launcher_source
    assert "nova_error_origin_name(record.origin, g_locale)" in launcher_source
    disabled_branch = launcher_source.split("if (g_nova_pulse.state == NOVA_PULSE_DISABLED)", 1)[1].split("if (g_nova_pulse.has_error)", 1)[0]
    assert "NOVA-1901" not in disabled_branch
    assert "not an error." in disabled_branch
    assert "A: NoVa code details" not in disabled_branch
    assert "snprintf(code" in launcher_source
    assert "DispMessage" not in launcher_source
    model_source = (ROOT / "firmware/launcher/launcher_model.c").read_text(encoding="utf-8")
    assert "NOVA_ERROR_UPDATE_NOT_CONFIGURED" not in model_source
    assert "NOVA_ERROR_PULSE_BACKEND_NOT_CONFIGURED" not in model_source
    error_source = (ROOT / "app/source/diagnostics/error_catalog.c").read_text(encoding="utf-8")
    assert '"NOVA-1B01"' in error_source
    assert '"NOVA-1901"' in error_source
    assert "nova_launcher_navigate_home_tile(&g_launcher, selected.id)" in launcher_source
    assert launcher_source.index("nova_render_current_screen();", launcher_source.index("void NovaLauncher_Show")) < launcher_source.index("waitInputWithTimeoutEx(&held, wait_ms)", launcher_source.index("void NovaLauncher_Show"))
    cc = shutil.which("cc")
    if not cc:
        raise SystemExit("A host C compiler is required for this syntax test")
    with tempfile.TemporaryDirectory(prefix="novacore-firmware-syntax-") as temp_name:
        temp = pathlib.Path(temp_name)
        (temp / "3ds").mkdir()
        (temp / "menus").mkdir()
        (temp / "3ds.h").write_text(THREEDS, encoding="utf-8")
        (temp / "3ds/types.h").write_text('#include "../3ds.h"\n', encoding="utf-8")
        (temp / "3ds/services").mkdir(parents=True)
        (temp / "3ds/services/am.h").write_text('#include <3ds.h>\n', encoding="utf-8")
        (temp / "3ds/services/ns.h").write_text(
            'Result nsInit(void);\nvoid nsExit(void);\nResult NS_LaunchTitle(u64 title_id, u32 flags, u32 *process_id);\n',
            encoding="utf-8")
        (temp / "ifile.h").write_text(r'''#ifndef TEST_IFILE_H
#define TEST_IFILE_H
#include <3ds.h>
typedef struct IFile { u32 handle; u64 pos; u64 size; } IFile;
Result IFile_Open(IFile *file, FS_ArchiveID archive_id, FS_Path archive_path, FS_Path file_path, u32 flags);
Result IFile_Close(IFile *file);
Result IFile_GetSize(IFile *file, u64 *size);
Result IFile_SetSize(IFile *file, u64 size);
Result IFile_Read(IFile *file, u64 *total, void *buffer, u32 len);
Result IFile_Write(IFile *file, u64 *total, const void *buffer, u32 len, u32 flags);
Result IFile_Flush(IFile *file);
#endif
''', encoding="utf-8")
        (temp / "draw.h").write_text(DRAW, encoding="utf-8")
        (temp / "menu.h").write_text(MENU, encoding="utf-8")
        (temp / "menus.h").write_text('#include "menu.h"\nextern Menu rosalinaMenu;\n', encoding="utf-8")
        (temp / "menus/n3ds.h").write_text(
            'void N3DSMenu_ChangeClockRate(void);\nvoid N3DSMenu_EnableDisableL2Cache(void);\nvoid N3DSMenu_UpdateStatus(void);\n',
            encoding="utf-8",
        )
        source_files = [
            ROOT / "firmware/luma/novalauncher.c",
            ROOT / "firmware/luma/novahome_storage.c",
            ROOT / "firmware/luma/novahome_titles.c",
            ROOT / "firmware/launcher/launcher_model.c",
            ROOT / "app/source/diagnostics/error_catalog.c",
            ROOT / "app/source/diagnostics/error_bridge.c",
            ROOT / "app/source/diagnostics/event_log.c",
            ROOT / "app/source/community/community_status.c",
            ROOT / "app/source/home/home_model.c",
            ROOT / "firmware/adapter/performance_capabilities.c",
            ROOT / "app/source/update/update.c",
            ROOT / "app/source/update/sha256.c",
            ROOT / "firmware/backend/backend.c",
            ROOT / "firmware/core/performance_service.c",
        ]
        include_dirs = [
            temp,
            ROOT / "firmware/luma/include",
            ROOT / "firmware/launcher",
            ROOT / "app/include",
            ROOT / "firmware/adapter",
            ROOT / "firmware/backend/include",
            ROOT / "firmware/core",
        ]
        command = [cc, "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-Os", "-fsyntax-only"]
        for include in include_dirs:
            command.extend(["-I", str(include)])
        command.extend(str(path) for path in source_files)
        completed = subprocess.run(command, check=False, capture_output=True, text=True)
        if completed.returncode != 0:
            raise SystemExit(completed.stderr or completed.stdout or "firmware syntax check failed")
    print("NoVaCORE native NovaLauncher + NovaHome storage/title launch adapters syntax: PASS")


if __name__ == "__main__":
    main()
