#!/usr/bin/env python3
"""Run the firmware NovaHome adapter against a deterministic SD/FS mock."""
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
typedef uint32_t u32;
typedef uint64_t u64;
typedef int32_t Result;
typedef u32 Handle;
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
FS_Path fsMakePath(int type, const void *path);
Result FSUSER_OpenArchive(FS_Archive *archive, FS_ArchiveID id, FS_Path path);
Result FSUSER_CloseArchive(FS_Archive archive);
Result FSUSER_CreateDirectory(FS_Archive archive, FS_Path path, u32 attributes);
Result FSUSER_DeleteFile(FS_Archive archive, FS_Path path);
Result FSUSER_RenameFile(FS_Archive src_archive, FS_Path src_path, FS_Archive dst_archive, FS_Path dst_path);
#endif
'''

IFILE = r'''#ifndef TEST_IFILE_H
#define TEST_IFILE_H
#include <3ds.h>
typedef struct IFile { Handle handle; u64 pos; u64 size; } IFile;
Result IFile_Open(IFile *file, FS_ArchiveID archive_id, FS_Path archive_path, FS_Path file_path, u32 flags);
Result IFile_Close(IFile *file);
Result IFile_GetSize(IFile *file, u64 *size);
Result IFile_SetSize(IFile *file, u64 size);
Result IFile_Read(IFile *file, u64 *total, void *buffer, u32 len);
Result IFile_Write(IFile *file, u64 *total, const void *buffer, u32 len, u32 flags);
Result IFile_Flush(IFile *file);
#endif
'''

HARNESS = r'''#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "ifile.h"
#include "novacore/novahome_storage.h"

#define OK 0
#define ALREADY_EXISTS ((Result)0xC82044BEu)
#define NOT_FOUND ((Result)0xC8804478u)
#define IO_FAILURE ((Result)0xC88044ABu)
#define FILE_CAPACITY 2048U

typedef struct MockFile {
    const char *path;
    bool exists;
    u8 data[FILE_CAPACITY];
    size_t size;
} MockFile;

static MockFile g_files[] = {
    {"/novacore/home/layout.nvh", false, {0}, 0},
    {"/novacore/home/layout.nvh.tmp", false, {0}, 0},
    {"/novacore/home/layout.nvh.bak", false, {0}, 0}
};
static bool g_novacore_dir;
static bool g_home_dir;
static bool g_fail_temp_publish;
static bool g_fail_write;

static MockFile *find_file(const char *path)
{
    size_t i;
    for (i = 0; i < sizeof(g_files) / sizeof(g_files[0]); ++i)
        if (strcmp(g_files[i].path, path) == 0) return &g_files[i];
    return NULL;
}

static const char *path_text(FS_Path path)
{
    return (const char *)path.data;
}

FS_Path fsMakePath(int type, const void *path)
{
    FS_Path out;
    out.type = type;
    out.size = path != NULL ? (u32)strlen((const char *)path) + 1U : 0U;
    out.data = path;
    return out;
}

Result FSUSER_OpenArchive(FS_Archive *archive, FS_ArchiveID id, FS_Path path)
{
    (void)id; (void)path;
    *archive = 1U;
    return OK;
}

Result FSUSER_CloseArchive(FS_Archive archive)
{
    (void)archive;
    return OK;
}

Result FSUSER_CreateDirectory(FS_Archive archive, FS_Path path, u32 attributes)
{
    const char *name = path_text(path);
    bool *present = NULL;
    (void)archive; (void)attributes;
    if (strcmp(name, "/novacore") == 0) present = &g_novacore_dir;
    if (strcmp(name, "/novacore/home") == 0) present = &g_home_dir;
    assert(present != NULL);
    if (*present) return ALREADY_EXISTS;
    *present = true;
    return OK;
}

Result FSUSER_DeleteFile(FS_Archive archive, FS_Path path)
{
    MockFile *file = find_file(path_text(path));
    (void)archive;
    if (file == NULL || !file->exists) return NOT_FOUND;
    file->exists = false;
    file->size = 0U;
    return OK;
}

Result FSUSER_RenameFile(FS_Archive src_archive, FS_Path src_path,
                         FS_Archive dst_archive, FS_Path dst_path)
{
    MockFile *src = find_file(path_text(src_path));
    MockFile *dst = find_file(path_text(dst_path));
    (void)src_archive; (void)dst_archive;
    if (src == NULL || dst == NULL || !src->exists) return NOT_FOUND;
    if (g_fail_temp_publish && strcmp(src->path, "/novacore/home/layout.nvh.tmp") == 0 &&
        strcmp(dst->path, "/novacore/home/layout.nvh") == 0)
        return IO_FAILURE;
    if (dst->exists) return ALREADY_EXISTS;
    memcpy(dst->data, src->data, src->size);
    dst->size = src->size;
    dst->exists = true;
    src->exists = false;
    src->size = 0U;
    return OK;
}

Result IFile_Open(IFile *file, FS_ArchiveID archive_id, FS_Path archive_path,
                  FS_Path file_path, u32 flags)
{
    MockFile *entry = find_file(path_text(file_path));
    (void)archive_id; (void)archive_path;
    if (entry == NULL) return NOT_FOUND;
    if (!entry->exists && (flags & FS_OPEN_CREATE) != 0U) {
        entry->exists = true;
        entry->size = 0U;
    }
    if (!entry->exists) return NOT_FOUND;
    file->handle = (Handle)(entry - g_files) + 1U;
    file->pos = 0U;
    file->size = entry->size;
    return OK;
}

static MockFile *file_from_handle(Handle handle)
{
    if (handle == 0U || handle > sizeof(g_files) / sizeof(g_files[0])) return NULL;
    return &g_files[handle - 1U];
}

Result IFile_Close(IFile *file)
{
    file->handle = 0U;
    return OK;
}

Result IFile_GetSize(IFile *file, u64 *size)
{
    MockFile *entry = file_from_handle(file->handle);
    if (entry == NULL) return IO_FAILURE;
    *size = entry->size;
    return OK;
}

Result IFile_SetSize(IFile *file, u64 size)
{
    MockFile *entry = file_from_handle(file->handle);
    if (entry == NULL || size > FILE_CAPACITY) return IO_FAILURE;
    entry->size = (size_t)size;
    file->size = size;
    return OK;
}

Result IFile_Read(IFile *file, u64 *total, void *buffer, u32 len)
{
    MockFile *entry = file_from_handle(file->handle);
    size_t available, count;
    if (entry == NULL) return IO_FAILURE;
    available = file->pos < entry->size ? entry->size - (size_t)file->pos : 0U;
    count = available < len ? available : len;
    memcpy(buffer, entry->data + (size_t)file->pos, count);
    file->pos += count;
    *total = count;
    return OK;
}

Result IFile_Write(IFile *file, u64 *total, const void *buffer, u32 len, u32 flags)
{
    MockFile *entry = file_from_handle(file->handle);
    (void)flags;
    if (entry == NULL || g_fail_write || file->pos + len > FILE_CAPACITY) return IO_FAILURE;
    memcpy(entry->data + (size_t)file->pos, buffer, len);
    file->pos += len;
    if (file->pos > entry->size) entry->size = (size_t)file->pos;
    *total = len;
    return OK;
}

Result IFile_Flush(IFile *file)
{
    return file_from_handle(file->handle) != NULL ? OK : IO_FAILURE;
}

static bool file_exists(const char *path)
{
    MockFile *file = find_file(path);
    return file != NULL && file->exists;
}

int main(void)
{
    NovaHomeModel first, loaded;
    NovaHomeTile tile;

    nova_home_init(&first);
    assert(nova_luma_home_store_save(&first) == NOVA_HOME_STORE_OK);
    assert(file_exists("/novacore/home/layout.nvh"));

    assert(nova_home_toggle_favorite(&first, NOVA_HOME_ID_GAMES));
    nova_home_toggle_view_mode(&first);
    nova_home_toggle_sort_mode(&first);
    nova_home_set_favorites_only(&first, true);
    assert(nova_luma_home_store_save(&first) == NOVA_HOME_STORE_OK);
    assert(file_exists("/novacore/home/layout.nvh"));
    assert(!file_exists("/novacore/home/layout.nvh.bak"));

    memset(&loaded, 0, sizeof(loaded));
    assert(nova_luma_home_store_load(&loaded) == NOVA_HOME_STORE_OK);
    assert(loaded.view_mode == NOVA_HOME_VIEW_LIST);
    assert(loaded.sort_mode == NOVA_HOME_SORT_ALPHABETICAL);
    assert(loaded.favorites_only);
    assert(nova_home_get_visible(&loaded, 0U, &tile));
    assert(tile.id == NOVA_HOME_ID_GAMES);
    assert(nova_home_is_favorite(&tile));

    /* Simulate power loss after main -> .bak and before temp -> main. */
    assert(FSUSER_RenameFile(1U, fsMakePath(PATH_ASCII, "/novacore/home/layout.nvh"),
                             1U, fsMakePath(PATH_ASCII, "/novacore/home/layout.nvh.bak")) == OK);
    assert(!file_exists("/novacore/home/layout.nvh"));
    assert(file_exists("/novacore/home/layout.nvh.bak"));
    nova_home_toggle_sort_mode(&loaded);
    g_fail_temp_publish = true;
    assert(nova_luma_home_store_save(&loaded) == NOVA_HOME_STORE_IO_ERROR);
    assert(file_exists("/novacore/home/layout.nvh.bak"));
    assert(!file_exists("/novacore/home/layout.nvh"));

    memset(&first, 0, sizeof(first));
    assert(nova_luma_home_store_load(&first) == NOVA_HOME_STORE_OK);
    assert(first.sort_mode == NOVA_HOME_SORT_ALPHABETICAL);
    assert(first.favorites_only);
    assert(nova_home_get_visible(&first, 0U, &tile));
    assert(nova_home_is_favorite(&tile));

    /* A subsequent save republishes a complete main file, then retires .bak. */
    g_fail_temp_publish = false;
    assert(nova_luma_home_store_save(&first) == NOVA_HOME_STORE_OK);
    assert(file_exists("/novacore/home/layout.nvh"));
    assert(!file_exists("/novacore/home/layout.nvh.bak"));

    /* A media write error is returned; the caller can keep its live model. */
    nova_home_toggle_view_mode(&first);
    g_fail_write = true;
    assert(nova_luma_home_store_save(&first) == NOVA_HOME_STORE_IO_ERROR);
    assert(first.view_mode == NOVA_HOME_VIEW_GRID);

    puts("NoVaCORE firmware NovaHome SD adapter runtime mock: PASS");
    return 0;
}
'''


def main() -> None:
    cc = shutil.which("cc")
    if not cc:
        raise SystemExit("A host C compiler is required for the firmware SD adapter mock test")
    with tempfile.TemporaryDirectory(prefix="novacore-home-fs-mock-") as temp_name:
        temp = pathlib.Path(temp_name)
        (temp / "3ds.h").write_text(THREEDS, encoding="utf-8")
        (temp / "ifile.h").write_text(IFILE, encoding="utf-8")
        harness = temp / "harness.c"
        harness.write_text(HARNESS, encoding="utf-8")
        exe = temp / "test_firmware_home_storage"
        cmd = [
            cc, "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic", "-O1",
            "-I", str(temp), "-I", str(ROOT / "firmware/luma/include"),
            "-I", str(ROOT / "app/include"),
            str(harness), str(ROOT / "firmware/luma/novahome_storage.c"),
            str(ROOT / "app/source/home/home_model.c"),
            str(ROOT / "app/source/home/home_store.c"),
            "-o", str(exe),
        ]
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        result = subprocess.run([str(exe)], check=True, capture_output=True, text=True)
        print(result.stdout.strip())


if __name__ == "__main__":
    main()
