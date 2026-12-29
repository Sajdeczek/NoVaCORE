#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "nova/game_profile.h"
#include "nova/profile_store.h"
#include "title_profile_hook.h"

typedef struct MockStore {
    char data[NOVA_PROFILE_TEXT_CAPACITY];
    size_t length;
    uint64_t stored_id;
    bool exists;
    bool fail_read;
    bool fail_write;
    unsigned int writes;
} MockStore;

static NovaStoreResult mock_read(void *context,
                                 uint64_t title_id,
                                 char *buffer,
                                 size_t capacity,
                                 size_t *read_length)
{
    MockStore *mock = (MockStore *)context;
    if (read_length != NULL) *read_length = 0U;
    if (mock->fail_read) return NOVA_STORE_IO_ERROR;
    if (!mock->exists || mock->stored_id != title_id) return NOVA_STORE_NOT_FOUND;
    if (mock->length > capacity) return NOVA_STORE_IO_ERROR;
    memcpy(buffer, mock->data, mock->length);
    if (read_length != NULL) *read_length = mock->length;
    return NOVA_STORE_OK;
}

static NovaStoreResult mock_write_new(void *context,
                                      uint64_t title_id,
                                      const char *buffer,
                                      size_t length)
{
    MockStore *mock = (MockStore *)context;
    if (mock->fail_write) return NOVA_STORE_IO_ERROR;
    if (mock->exists) return NOVA_STORE_ALREADY_EXISTS;
    if (length > sizeof(mock->data)) return NOVA_STORE_IO_ERROR;
    memcpy(mock->data, buffer, length);
    mock->length = length;
    mock->stored_id = title_id;
    mock->exists = true;
    ++mock->writes;
    return NOVA_STORE_OK;
}

static NovaProfileStore make_store(MockStore *mock)
{
    NovaProfileStore store;
    store.context = mock;
    store.read = mock_read;
    store.write_new = mock_write_new;
    return store;
}

static void test_title_id_helpers(void)
{
    uint64_t id = 0U;
    char formatted[NOVA_TITLE_ID_HEX_LENGTH + 1U];
    assert(nova_title_id_parse("000400000FF40A00", &id));
    assert(id == UINT64_C(0x000400000FF40A00));
    assert(nova_title_id_parse("0x000400000FF40A00", &id));
    nova_title_id_format(id, formatted);
    assert(strcmp(formatted, "000400000FF40A00") == 0);
    assert(!nova_title_id_parse("000400000FF40A0Z", &id));
    assert(!nova_title_id_parse("400000FF40A00", &id));
    assert(!nova_title_id_parse("+00400000FF40A00", &id));
    assert(!nova_title_id_parse("0000000000000000", &id));
}

static void test_profile_round_trip(void)
{
    NovaGameProfile source;
    NovaGameProfile parsed;
    char text[NOVA_PROFILE_TEXT_CAPACITY];
    size_t length = 0U;

    assert(nova_profile_make_default(UINT64_C(0x000400000FF40A00), &source));
    assert(nova_profile_serialize(&source, text, sizeof(text), &length));
    assert(length > 0U);
    assert(nova_profile_parse(text, length, &parsed));
    assert(parsed.title_id == source.title_id);
    assert(parsed.mode == NOVA_PROFILE_MODE_LOW_OVERHEAD);
    assert(parsed.disable_nova_overlay);
    assert(parsed.disable_background_diagnostics);
    assert(parsed.disable_event_log);
    assert(parsed.auto_created);
}

static void test_presets_and_policy(void)
{
    NovaGameProfile profile;
    NovaEffectivePolicy policy;

    assert(nova_profile_make_preset(UINT64_C(0x000400000FF40A00),
                                    NOVA_GAME_CLASS_LIGHT, &profile));
    assert(profile.enabled == false);
    assert(profile.mode == NOVA_PROFILE_MODE_NO_CHANGE);
    assert(nova_profile_resolve_policy(&profile, &policy));
    assert(!policy.profile_active);
    assert(policy.allow_nova_overlay);
    assert(policy.allow_background_diagnostics);

    assert(nova_profile_make_preset(UINT64_C(0x000400000FF40A00),
                                    NOVA_GAME_CLASS_DEMANDING, &profile));
    assert(profile.enabled);
    assert(profile.mode == NOVA_PROFILE_MODE_LOW_OVERHEAD);
    assert(nova_profile_resolve_policy(&profile, &policy));
    assert(policy.profile_active);
    assert(!policy.allow_nova_overlay);
    assert(!policy.allow_background_diagnostics);
    assert(!policy.allow_event_log);
    assert(policy.log_policy == NOVA_LOG_ERRORS);
}

static void test_auto_create_then_load(void)
{
    MockStore mock;
    NovaProfileStore store;
    NovaGameProfile profile;
    NovaTitleLaunchProfile launch;
    const uint64_t id = UINT64_C(0x000400000FF40A00);

    memset(&mock, 0, sizeof(mock));
    store = make_store(&mock);

    assert(nova_title_launch_prepare(id, &store, &launch));
    assert(launch.storage_status == NOVA_PROFILE_RESOLVE_CREATED);
    assert(launch.profile_loaded_or_created);
    assert(mock.exists && mock.writes == 1U);
    assert(launch.profile.title_id == id);
    assert(launch.policy.profile_active);
    assert(!launch.policy.allow_background_diagnostics);

    assert(nova_profile_resolve_title_launch(id, &store, &profile) ==
           NOVA_PROFILE_RESOLVE_LOADED);
    assert(mock.writes == 1U);
    assert(profile.auto_created);
}

static void test_write_failure_falls_back(void)
{
    MockStore mock;
    NovaProfileStore store;
    NovaGameProfile profile;

    memset(&mock, 0, sizeof(mock));
    mock.fail_write = true;
    store = make_store(&mock);
    assert(nova_profile_resolve_title_launch(UINT64_C(0x000400000FF40A00),
                                             &store, &profile) ==
           NOVA_PROFILE_RESOLVE_VOLATILE_DEFAULT);
    assert(profile.title_id == UINT64_C(0x000400000FF40A00));
    assert(profile.mode == NOVA_PROFILE_MODE_LOW_OVERHEAD);
}

static void test_corrupt_profile_not_overwritten(void)
{
    MockStore mock;
    NovaProfileStore store;
    NovaGameProfile profile;

    memset(&mock, 0, sizeof(mock));
    mock.exists = true;
    mock.stored_id = UINT64_C(0x000400000FF40A00);
    memcpy(mock.data, "not a profile\n", 14U);
    mock.length = 14U;
    store = make_store(&mock);

    assert(nova_profile_resolve_title_launch(mock.stored_id, &store, &profile) ==
           NOVA_PROFILE_RESOLVE_CORRUPT_FALLBACK);
    assert(profile.title_id == mock.stored_id);
    assert(mock.writes == 0U);
    assert(mock.length == 14U);
}

static void test_read_failure_and_bad_arguments(void)
{
    MockStore mock;
    NovaProfileStore store;
    NovaGameProfile profile;

    memset(&mock, 0, sizeof(mock));
    mock.fail_read = true;
    store = make_store(&mock);
    assert(nova_profile_resolve_title_launch(UINT64_C(0x000400000FF40A00),
                                             &store, &profile) ==
           NOVA_PROFILE_RESOLVE_VOLATILE_DEFAULT);
    assert(nova_profile_resolve_title_launch(0U, &store, &profile) ==
           NOVA_PROFILE_RESOLVE_INVALID_ARGUMENT);
    assert(nova_profile_resolve_title_launch(1U, NULL, &profile) ==
           NOVA_PROFILE_RESOLVE_INVALID_ARGUMENT);
}

int main(void)
{
    test_title_id_helpers();
    test_profile_round_trip();
    test_presets_and_policy();
    test_auto_create_then_load();
    test_write_failure_falls_back();
    test_corrupt_profile_not_overwritten();
    test_read_failure_and_bad_arguments();
    puts("NoVaCORE profile tests: PASS");
    return 0;
}
