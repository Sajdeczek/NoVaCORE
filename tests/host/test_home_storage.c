#define _XOPEN_SOURCE 700
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#include "nova/home_fs.h"
#include "nova/home_store.h"

#define TEST_CAPACITY NOVA_HOME_STORE_MAX_FILE_SIZE

typedef struct MemoryStore {
    uint8_t bytes[TEST_CAPACITY];
    size_t length;
    bool exists;
    bool fail_write;
} MemoryStore;

static void test_write_u16(uint8_t *out, uint16_t value)
{
    out[0] = (uint8_t)(value & 0xFFU);
    out[1] = (uint8_t)(value >> 8);
}

static void test_write_u32(uint8_t *out, uint32_t value)
{
    out[0] = (uint8_t)(value & 0xFFU);
    out[1] = (uint8_t)((value >> 8) & 0xFFU);
    out[2] = (uint8_t)((value >> 16) & 0xFFU);
    out[3] = (uint8_t)(value >> 24);
}

static uint32_t test_crc32(const uint8_t *data, size_t length)
{
    uint32_t crc = 0xFFFFFFFFU;
    size_t i;
    for (i = 0U; i < length; ++i) {
        unsigned int bit;
        crc ^= data[i];
        for (bit = 0U; bit < 8U; ++bit)
            crc = (crc >> 1) ^ ((crc & 1U) ? 0xEDB88320U : 0U);
    }
    return crc ^ 0xFFFFFFFFU;
}

static void make_v1_legacy_copy(const MemoryStore *source, MemoryStore *legacy)
{
    size_t old_payload_length;
    assert(source != NULL && legacy != NULL && source->length >= 20U);
    memset(legacy, 0, sizeof(*legacy));
    old_payload_length = source->length - 20U;
    memcpy(legacy->bytes, source->bytes, 16U);
    test_write_u16(legacy->bytes + 4U, 1U);
    memcpy(legacy->bytes + 16U, source->bytes + 20U, old_payload_length);
    legacy->length = 16U + old_payload_length;
    test_write_u32(legacy->bytes + 8U, (uint32_t)old_payload_length);
    test_write_u32(legacy->bytes + 12U,
                   test_crc32(legacy->bytes + 16U, old_payload_length));
    legacy->exists = true;
}

static NovaHomeStoreResult memory_read(void *context, uint8_t *buffer,
                                       size_t capacity, size_t *read_length)
{
    MemoryStore *memory = (MemoryStore *)context;
    if (!memory->exists) return NOVA_HOME_STORE_NOT_FOUND;
    if (memory->length > capacity) return NOVA_HOME_STORE_CORRUPT;
    memcpy(buffer, memory->bytes, memory->length);
    *read_length = memory->length;
    return NOVA_HOME_STORE_OK;
}

static bool memory_write(void *context, const uint8_t *buffer, size_t length)
{
    MemoryStore *memory = (MemoryStore *)context;
    if (memory->fail_write || length > sizeof(memory->bytes)) return false;
    memcpy(memory->bytes, buffer, length);
    memory->length = length;
    memory->exists = true;
    return true;
}

static void test_memory_round_trip(void)
{
    NovaHomeModel original, restored, untouched;
    MemoryStore memory;
    MemoryStore legacy;
    uint8_t valid_bytes[TEST_CAPACITY];
    size_t valid_length;
    NovaHomeStore store;
    NovaHomeStore legacy_store;
    NovaHomeTile tile;

    memset(&memory, 0, sizeof(memory));
    store.context = &memory;
    store.read = memory_read;
    store.write_atomic = memory_write;

    nova_home_init(&original);
    assert(nova_home_toggle_favorite(&original, 2U));
    assert(nova_home_move(&original, 1, 0));
    assert(nova_home_reorder_selected(&original, -1));
    original.view_mode = NOVA_HOME_VIEW_LIST;
    original.sort_mode = NOVA_HOME_SORT_ALPHABETICAL;
    original.favorites_only = true;
    assert(nova_home_get_selected(&original, &tile));
    assert(tile.id == 2U);
    assert(nova_home_store_save(&original, &store) == NOVA_HOME_STORE_OK);
    valid_length = memory.length;
    memcpy(valid_bytes, memory.bytes, valid_length);

    nova_home_init(&restored);
    restored.favorites_only = true;
    strcpy(restored.search, "stale runtime filter");
    assert(nova_home_store_load(&restored, &store) == NOVA_HOME_STORE_OK);
    assert(restored.count == original.count);
    assert(restored.view_mode == NOVA_HOME_VIEW_LIST);
    assert(restored.sort_mode == NOVA_HOME_SORT_ALPHABETICAL);
    assert(restored.favorites_only && restored.search[0] == '\0');
    /* Clear transient display filters to check persisted custom tile order. */
    nova_home_set_favorites_only(&restored, false);
    restored.sort_mode = NOVA_HOME_SORT_CUSTOM;
    assert(nova_home_get_visible(&restored, 0U, &tile));
    assert(tile.id == 2U && nova_home_is_favorite(&tile));
    assert(nova_home_get_visible(&restored, 1U, &tile));
    assert(tile.id == 1U);

    /* V2 preference bytes are validated even if a modified file has a valid CRC. */
    nova_home_init(&untouched);
    untouched.tiles[0].flags |= NOVA_HOME_TILE_HIDDEN;
    memcpy(memory.bytes, valid_bytes, valid_length);
    memory.bytes[16U] = 0xFFU; /* invalid view enum */
    test_write_u32(memory.bytes + 12U,
                   test_crc32(memory.bytes + 16U, valid_length - 16U));
    assert(nova_home_store_load(&untouched, &store) == NOVA_HOME_STORE_CORRUPT);
    assert((untouched.tiles[0].flags & NOVA_HOME_TILE_HIDDEN) != 0U);

    memcpy(memory.bytes, valid_bytes, valid_length);
    memory.bytes[19U] = 1U; /* reserved byte must remain zero */
    test_write_u32(memory.bytes + 12U,
                   test_crc32(memory.bytes + 16U, valid_length - 16U));
    assert(nova_home_store_load(&untouched, &store) == NOVA_HOME_STORE_CORRUPT);
    assert((untouched.tiles[0].flags & NOVA_HOME_TILE_HIDDEN) != 0U);
    memcpy(memory.bytes, valid_bytes, valid_length);

    /* Version 1 files remain readable and receive default view preferences. */
    make_v1_legacy_copy(&memory, &legacy);
    legacy_store.context = &legacy;
    legacy_store.read = memory_read;
    legacy_store.write_atomic = memory_write;
    nova_home_init(&restored);
    assert(nova_home_store_load(&restored, &legacy_store) == NOVA_HOME_STORE_OK);
    assert(restored.view_mode == NOVA_HOME_VIEW_GRID);
    assert(restored.sort_mode == NOVA_HOME_SORT_CUSTOM);
    assert(!restored.favorites_only);
    assert(restored.count == original.count);

    nova_home_init(&untouched);
    untouched.tiles[0].flags |= NOVA_HOME_TILE_HIDDEN;
    memory.bytes[memory.length - 1U] ^= 0x40U;
    assert(nova_home_store_load(&untouched, &store) == NOVA_HOME_STORE_CORRUPT);
    assert((untouched.tiles[0].flags & NOVA_HOME_TILE_HIDDEN) != 0U);

    memory.bytes[memory.length - 1U] ^= 0x40U;
    memory.bytes[4] = 0x03U;
    assert(nova_home_store_load(&untouched, &store) == NOVA_HOME_STORE_UNSUPPORTED_VERSION);

    memory.exists = false;
    assert(nova_home_store_load(&untouched, &store) == NOVA_HOME_STORE_NOT_FOUND);
    memory.exists = true;
    memory.fail_write = true;
    assert(nova_home_store_save(&original, &store) == NOVA_HOME_STORE_IO_ERROR);
}

static void test_filesystem_atomic_store(void)
{
    char temporary_root[] = "/tmp/novacore-home-XXXXXX";
    char root[256];
    char file_path[300];
    NovaHomeFsStore fs;
    NovaHomeFsStore invalid_fs;
    NovaHomeStore store;
    NovaHomeModel original, loaded;
    FILE *file;

    assert(!nova_home_fs_init(&invalid_fs, "/tmp/../unsafe"));
    assert(mkdtemp(temporary_root) != NULL);
    assert(snprintf(root, sizeof(root), "%s/novacore/home", temporary_root) > 0);
    assert(nova_home_fs_init(&fs, root));
    assert(nova_home_fs_prepare(&fs));
    store = nova_home_fs_interface(&fs);

    nova_home_init(&original);
    assert(nova_home_toggle_favorite(&original, 5U));
    original.view_mode = NOVA_HOME_VIEW_LIST;
    original.sort_mode = NOVA_HOME_SORT_ALPHABETICAL;
    assert(nova_home_store_save(&original, &store) == NOVA_HOME_STORE_OK);
    nova_home_init(&loaded);
    assert(nova_home_store_load(&loaded, &store) == NOVA_HOME_STORE_OK);
    assert(nova_home_is_favorite(&loaded.tiles[4]));
    assert(loaded.view_mode == NOVA_HOME_VIEW_LIST);
    assert(loaded.sort_mode == NOVA_HOME_SORT_ALPHABETICAL);

    /* Simulate power loss after the previous file was moved to .bak. */
    assert(snprintf(file_path, sizeof(file_path), "%s/layout.nvh", root) > 0);
    {
        char backup_path[320];
        assert(snprintf(backup_path, sizeof(backup_path), "%s/layout.nvh.bak", root) > 0);
        assert(rename(file_path, backup_path) == 0);
        nova_home_init(&loaded);
        assert(nova_home_store_load(&loaded, &store) == NOVA_HOME_STORE_OK);
        assert(nova_home_is_favorite(&loaded.tiles[4]));
        assert(access(file_path, F_OK) == 0);
    }

    file = fopen(file_path, "wb");
    assert(file != NULL);
    assert(fwrite("bad", 1U, 3U, file) == 3U);
    assert(fclose(file) == 0);
    assert(nova_home_store_load(&loaded, &store) == NOVA_HOME_STORE_CORRUPT);
    assert(loaded.count == original.count);

    (void)remove(file_path);
    (void)snprintf(file_path, sizeof(file_path), "%s/layout.nvh.bak", root);
    (void)remove(file_path);
    (void)snprintf(file_path, sizeof(file_path), "%s/layout.nvh.tmp", root);
    (void)remove(file_path);
    (void)rmdir(root);
    (void)snprintf(file_path, sizeof(file_path), "%s/novacore", temporary_root);
    (void)rmdir(file_path);
    (void)rmdir(temporary_root);
}

int main(void)
{
    test_memory_round_trip();
    test_filesystem_atomic_store();
    puts("NoVaCORE NovaHome storage tests: PASS");
    return 0;
}
