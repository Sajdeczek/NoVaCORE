#!/usr/bin/env python3
"""Exercise the firmware SD title catalogue and NS launch adapter with mocks."""
from __future__ import annotations

import pathlib
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]

STUB_3DS = r'''#ifndef TEST_3DS_H
#define TEST_3DS_H
#include <stdbool.h>
#include <stdint.h>
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int32_t Result;
typedef enum FS_MediaType { MEDIATYPE_SD = 1, MEDIATYPE_NAND = 2 } FS_MediaType;
typedef struct AM_TitleInfo { u64 titleID; u64 size; u16 version; u32 titleType; } AM_TitleInfo;
#define R_FAILED(value) ((value) < 0)
#define R_SUCCEEDED(value) ((value) >= 0)
#endif
'''

AM_HEADER = r'''#ifndef TEST_AM_H
#define TEST_AM_H
#include <3ds.h>
Result amInit(void);
void amExit(void);
Result AM_GetTitleCount(FS_MediaType media, u32 *count);
Result AM_GetTitleList(u32 *read, FS_MediaType media, u32 count, u64 *ids);
Result AM_GetTitleInfo(FS_MediaType media, u32 count, u64 *ids, AM_TitleInfo *info);
Result AM_GetTitleProductCode(FS_MediaType media, u64 id, char *product_code);
#endif
'''

NS_HEADER = r'''#ifndef TEST_NS_H
#define TEST_NS_H
#include <3ds.h>
Result nsInit(void);
void nsExit(void);
Result NS_LaunchTitle(u64 title_id, u32 flags, u32 *process_id);
#endif
'''

HARNESS = r'''#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <3ds.h>
#include <3ds/services/am.h>
#include <3ds/services/ns.h>
#include "novacore/novahome_titles.h"

#define APP_ID(i) (UINT64_C(0x0004000000000000) | (UINT64_C(0x12340000) + (u64)(i)))
#define DEMO_ID UINT64_C(0x0004000201234567)
#define UPDATE_ID UINT64_C(0x0004000E12345678)
#define DLC_ID UINT64_C(0x0004008C12345678)

static Result mock_am_init_result;
static Result mock_am_count_result;
static Result mock_am_list_result;
static Result mock_am_info_result;
static Result mock_ns_init_result;
static Result mock_ns_launch_result;
static u32 mock_title_total = 4U;
static u32 mock_am_exit_count;
static u32 mock_ns_exit_count;
static u32 mock_ns_init_count;
static u32 mock_ns_launch_count;
static u64 mock_launched_title;
static u32 mock_launch_flags;

Result amInit(void) { return mock_am_init_result; }
void amExit(void) { ++mock_am_exit_count; }
Result AM_GetTitleCount(FS_MediaType media, u32 *count)
{
    assert(media == MEDIATYPE_SD);
    if (mock_am_count_result < 0) return mock_am_count_result;
    *count = mock_title_total;
    return 0;
}
Result AM_GetTitleList(u32 *read, FS_MediaType media, u32 count, u64 *ids)
{
    u32 i;
    assert(media == MEDIATYPE_SD);
    if (mock_am_list_result < 0) return mock_am_list_result;
    for (i = 0U; i < count; ++i) {
        switch (i) {
            case 0U: ids[i] = APP_ID(0); break;
            case 1U: ids[i] = DEMO_ID; break;
            case 2U: ids[i] = UPDATE_ID; break;
            case 3U: ids[i] = DLC_ID; break;
            default: ids[i] = APP_ID(i); break;
        }
    }
    *read = count;
    return 0;
}
Result AM_GetTitleInfo(FS_MediaType media, u32 count, u64 *ids, AM_TitleInfo *info)
{
    u32 i;
    assert(media == MEDIATYPE_SD);
    if (mock_am_info_result < 0) return mock_am_info_result;
    for (i = 0U; i < count; ++i) {
        info[i].titleID = ids[i];
        info[i].size = (u64)(i + 1U) * 4096U;
        info[i].version = (u16)(10U + i);
        info[i].titleType = 0U;
    }
    return 0;
}
Result AM_GetTitleProductCode(FS_MediaType media, u64 id, char *product_code)
{
    assert(media == MEDIATYPE_SD);
    (void)id;
    (void)strcpy(product_code, "CTR-P-TEST");
    return 0;
}
Result nsInit(void) { ++mock_ns_init_count; return mock_ns_init_result; }
void nsExit(void) { ++mock_ns_exit_count; }
Result NS_LaunchTitle(u64 title_id, u32 flags, u32 *process_id)
{
    ++mock_ns_launch_count;
    mock_launched_title = title_id;
    mock_launch_flags = flags;
    if (process_id != NULL) *process_id = 0x1234U;
    return mock_ns_launch_result;
}

int main(void)
{
    NovaLumaTitleCatalog catalog;
    NovaLumaTitleEntry first;
    NovaLumaTitleEntry invalid;
    NovaLumaTitleScanStatus status;
    u32 process_id = 0U;
    int32_t launch_result;
    const int32_t invalid_result = (int32_t)UINT32_C(0xD8E007F7);

    assert(nova_luma_title_scan_sd(NULL) == NOVA_LUMA_TITLE_SCAN_INVALID_ARGUMENT);
    assert(!nova_luma_title_get(NULL, 0U, &first));
    nova_luma_title_catalog_init(&catalog);
    assert(catalog.count == 0U);

    status = nova_luma_title_scan_sd(&catalog);
    assert(status == NOVA_LUMA_TITLE_SCAN_OK);
    assert(catalog.installed_total == 4U && catalog.count == 2U);
    assert(!catalog.truncated && mock_am_exit_count == 1U);
    assert(nova_luma_title_get(&catalog, 0U, &first));
    assert(first.title_id == APP_ID(0));
    assert(first.installed_size == 4096U && first.version == 10U);
    assert(strcmp(first.product_code, "CTR-P-TEST") == 0);
    assert(nova_luma_title_is_launchable(&first));
    assert(!nova_luma_title_get(&catalog, 2U, &first));

    assert(nova_luma_title_get(&catalog, 0U, &first));
    launch_result = nova_luma_title_launch(&first, &process_id);
    assert(launch_result == 0);
    assert(mock_ns_init_count == 1U && mock_ns_exit_count == 1U);
    assert(mock_ns_launch_count == 1U && mock_launched_title == APP_ID(0));
    assert(mock_launch_flags == 0U && process_id == 0x1234U);

    /* Invalid categories must never reach the NS launch service. */
    memset(&invalid, 0, sizeof(invalid));
    invalid.title_id = UPDATE_ID;
    assert(!nova_luma_title_is_launchable(&invalid));
    assert(nova_luma_title_launch(&invalid, NULL) == invalid_result);
    assert(nova_luma_title_launch(NULL, NULL) == invalid_result);
    assert(mock_ns_launch_count == 1U);

    /* A failed NS init is propagated, and nsExit is not called without init. */
    mock_ns_init_result = -77;
    assert(nova_luma_title_launch(&first, NULL) == -77);
    assert(mock_ns_init_count == 2U && mock_ns_exit_count == 1U);
    mock_ns_init_result = 0;
    mock_ns_launch_result = -88;
    process_id = 0xBEEFU;
    assert(nova_luma_title_launch(&first, &process_id) == -88);
    assert(mock_ns_exit_count == 2U && process_id == 0xBEEFU);

    /* Service failures stay visible and close only services they opened. */
    mock_am_init_result = -11;
    assert(nova_luma_title_scan_sd(&catalog) == NOVA_LUMA_TITLE_SCAN_AM_UNAVAILABLE);
    assert(catalog.last_service_result == -11);
    assert(mock_am_exit_count == 1U);
    mock_am_init_result = 0;
    mock_am_list_result = -12;
    assert(nova_luma_title_scan_sd(&catalog) == NOVA_LUMA_TITLE_SCAN_PARTIAL);
    assert(catalog.last_service_result == -12 && mock_am_exit_count == 2U);

    /* A large catalogue remains bounded and reports truncation. */
    mock_am_list_result = 0;
    mock_title_total = 90U;
    status = nova_luma_title_scan_sd(&catalog);
    assert(status == NOVA_LUMA_TITLE_SCAN_PARTIAL);
    assert(catalog.truncated && catalog.count <= NOVA_LUMA_TITLE_CAPACITY);
    assert(catalog.installed_total == 90U);
    puts("NoVaCORE firmware title discovery and NS launch adapter tests: PASS");
    return 0;
}
'''


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="novacore-firmware-title-launch-") as temp_name:
        temp = pathlib.Path(temp_name)
        (temp / "3ds/services").mkdir(parents=True)
        (temp / "3ds.h").write_text(STUB_3DS, encoding="utf-8")
        (temp / "3ds/services/am.h").write_text(AM_HEADER, encoding="utf-8")
        (temp / "3ds/services/ns.h").write_text(NS_HEADER, encoding="utf-8")
        (temp / "test.c").write_text(HARNESS, encoding="utf-8")
        binary = temp / "test_firmware_title_launch"
        command = [
            "cc", "-std=c99", "-Wall", "-Wextra", "-Werror", "-pedantic", "-O2",
            "-I", str(temp), "-I", str(ROOT / "firmware/luma/include"),
            str(temp / "test.c"), str(ROOT / "firmware/luma/novahome_titles.c"),
            "-o", str(binary),
        ]
        compiled = subprocess.run(command, capture_output=True, text=True)
        if compiled.returncode != 0:
            raise RuntimeError(compiled.stderr)
        executed = subprocess.run([str(binary)], capture_output=True, text=True)
        if executed.returncode != 0:
            raise RuntimeError(executed.stdout + executed.stderr)
    print("NoVaCORE firmware title discovery and NS launch adapter tests: PASS")


if __name__ == "__main__":
    main()
