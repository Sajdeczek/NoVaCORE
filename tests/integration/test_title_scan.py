#!/usr/bin/env python3
"""Exercise the read-only AM and /3ds title scanners against host fixtures."""
from __future__ import annotations

import pathlib
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]

STUB = r'''#ifndef TEST_3DS_H
#define TEST_3DS_H
#include <stdint.h>
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int32_t Result;
typedef enum FS_MediaType { MEDIATYPE_SD = 1, MEDIATYPE_NAND = 2 } FS_MediaType;
typedef struct AM_TitleInfo { u64 titleID; u64 size; u16 version; u32 titleType; } AM_TitleInfo;
#define R_FAILED(value) ((value) < 0)
#define R_SUCCEEDED(value) ((value) >= 0)
Result amInit(void);
void amExit(void);
Result AM_GetTitleCount(FS_MediaType media, u32 *count);
Result AM_GetTitleList(u32 *read, FS_MediaType media, u32 count, u64 *ids);
Result AM_GetTitleInfo(FS_MediaType media, u32 count, u64 *ids, AM_TitleInfo *info);
Result AM_GetTitleProductCode(FS_MediaType media, u64 id, char *product_code);
#endif
'''

HARNESS = r'''#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include <3ds.h>

#include "nova/title_catalog.h"
#include "nova/title_scan.h"

static int mock_am_init_result;
static unsigned int mock_am_exit_count;

Result amInit(void) { return mock_am_init_result; }
void amExit(void) { ++mock_am_exit_count; }
Result AM_GetTitleCount(FS_MediaType media, u32 *count)
{
    assert(media == MEDIATYPE_SD);
    *count = 2U;
    return 0;
}
Result AM_GetTitleList(u32 *read, FS_MediaType media, u32 count, u64 *ids)
{
    assert(media == MEDIATYPE_SD);
    assert(count == 2U);
    ids[0] = UINT64_C(0x000400000FF40A00);
    ids[1] = UINT64_C(0x0004000201234567);
    *read = 2U;
    return 0;
}
Result AM_GetTitleInfo(FS_MediaType media, u32 count, u64 *ids, AM_TitleInfo *info)
{
    u32 i;
    assert(media == MEDIATYPE_SD && count == 2U);
    for (i = 0U; i < count; ++i) {
        info[i].titleID = ids[i];
        info[i].size = 1024U * (i + 1U);
        info[i].version = (u16)(10U + i);
        info[i].titleType = 0U;
    }
    return 0;
}
Result AM_GetTitleProductCode(FS_MediaType media, u64 id, char *product_code)
{
    assert(media == MEDIATYPE_SD);
    (void)id;
    strcpy(product_code, "CTR-P-TEST");
    return 0;
}

static void make_file(const char *path)
{
    FILE *file = fopen(path, "wb");
    assert(file != NULL);
    assert(fputs("fixture", file) >= 0);
    assert(fclose(file) == 0);
}

int main(void)
{
    char temporary_root[] = "/tmp/novacore-title-scan-XXXXXX";
    NovaTitleCatalog catalog;
    NovaTitleScanReport report;
    NovaTitleEntry entry;
    NovaTitleScanStatus scan_status;
    assert(mkdtemp(temporary_root) != NULL);
    assert(chdir(temporary_root) == 0);
    assert(mkdir("sdmc:", 0700) == 0);
    assert(mkdir("sdmc:/3ds", 0700) == 0);
    assert(mkdir("sdmc:/3ds/Tools", 0700) == 0);
    assert(mkdir("sdmc:/3ds/NoVaCORE", 0700) == 0);
    make_file("sdmc:/3ds/Checkpoint.3dsx");
    make_file("sdmc:/3ds/Tools/FTP.3dsx");
    make_file("sdmc:/3ds/NoVaCORE/NoVaCORE.3dsx"); /* Scanner intentionally skips itself. */
    make_file("sdmc:/3ds/readme.txt");

    nova_title_catalog_init(&catalog);
    memset(&report, 0, sizeof(report));
    scan_status = nova_title_scan_sd(&catalog, &report);
    assert(scan_status == NOVA_TITLE_SCAN_OK);
    assert(report.installed_total == 2U && report.installed_added == 2U);
    assert(report.homebrew_found == 2U && report.homebrew_added == 2U);
    assert(catalog.count == 4U && catalog.installed_count == 2U && catalog.homebrew_count == 2U);
    assert(mock_am_exit_count == 1U);
    assert(nova_title_catalog_get_origin(&catalog, NOVA_TITLE_ORIGIN_INSTALLED_SD, 0U, &entry));
    assert(entry.version == 10U && entry.installed_size == 1024U);
    assert(strcmp(entry.product_code, "CTR-P-TEST") == 0);
    assert(nova_title_catalog_get_origin(&catalog, NOVA_TITLE_ORIGIN_HOMEBREW_3DSX, 0U, &entry));
    assert(strstr(entry.path, ".3dsx") != NULL);

    /* AM failure must not prevent the independent SD homebrew scan. */
    mock_am_init_result = -1;
    nova_title_catalog_init(&catalog);
    scan_status = nova_title_scan_sd(&catalog, &report);
    assert(scan_status == NOVA_TITLE_SCAN_AM_UNAVAILABLE);
    assert(catalog.installed_count == 0U && catalog.homebrew_count == 2U);
    assert(report.homebrew_added == 2U);
    puts("NoVaCORE title scanner integration tests: PASS");
    return 0;
}
'''


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="novacore-title-scan-") as temp_name:
        temp = pathlib.Path(temp_name)
        (temp / "3ds.h").write_text(STUB, encoding="utf-8")
        (temp / "test.c").write_text(HARNESS, encoding="utf-8")
        binary = temp / "test_title_scan"
        command = [
            "cc", "-std=c99", "-Wall", "-Wextra", "-Werror", "-pedantic", "-O2",
            "-I", str(temp), "-I", str(ROOT / "app/include"),
            str(temp / "test.c"),
            str(ROOT / "app/source/titles/title_catalog.c"),
            str(ROOT / "app/source/titles/title_scan_3ds.c"),
            str(ROOT / "app/source/titles/title_scan_homebrew_3ds.c"),
            "-o", str(binary),
        ]
        compiled = subprocess.run(command, capture_output=True, text=True)
        if compiled.returncode != 0:
            raise RuntimeError(compiled.stderr)
        executed = subprocess.run([str(binary)], capture_output=True, text=True)
        if executed.returncode != 0:
            raise RuntimeError(executed.stdout + executed.stderr)
    print("NoVaCORE title scanner integration tests: PASS")


if __name__ == "__main__":
    main()
