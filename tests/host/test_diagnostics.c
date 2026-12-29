#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "nova/error_catalog.h"
#include "nova/event_log.h"
#include "nova/error_bridge.h"

static void test_error_catalog(void)
{
    const NovaErrorInfo *info;
    const NovaErrorText *en;
    const NovaErrorText *pl;

    assert(nova_error_catalog_count() >= 24U);
    info = nova_error_lookup(NOVA_ERROR_SD_UNAVAILABLE);
    assert(info != NULL);
    en = nova_error_text(info, NOVA_LOCALE_EN);
    pl = nova_error_text(info, NOVA_LOCALE_PL);
    assert(en != NULL && pl != NULL);
    assert(strstr(en->meaning, "SD card") != NULL);
    assert(strstr(pl->title, "SD") != NULL);
    info = nova_error_lookup((NovaErrorCode)0x7777);
    assert(info != NULL && info->code == NOVA_ERROR_UNKNOWN);
    assert(strcmp(nova_severity_name(NOVA_SEVERITY_WARNING, NOVA_LOCALE_PL), "Ostrzezenie") == 0);
    assert(nova_error_catalog_at(nova_error_catalog_count()) == NULL);
    assert(nova_error_catalog_status(NOVA_ERROR_SD_UNAVAILABLE) == NOVA_ERROR_CATALOG_RESERVED);
    assert(nova_error_catalog_status(NOVA_ERROR_BACKEND_UNAVAILABLE) == NOVA_ERROR_CATALOG_CONDITIONAL);
    assert(nova_error_catalog_status(NOVA_ERROR_TITLE_SCAN_FAILED) == NOVA_ERROR_CATALOG_CONDITIONAL);
    info = nova_error_lookup(NOVA_ERROR_TITLE_SCAN_FAILED);
    assert(info != NULL && strcmp(info->symbol, "NOVA-1801") == 0);
    assert(nova_error_catalog_status(NOVA_ERROR_UNKNOWN) == NOVA_ERROR_CATALOG_FALLBACK);
    assert(nova_error_lookup(NOVA_ERROR_PULSE_BACKEND_NOT_CONFIGURED)->code == NOVA_ERROR_PULSE_BACKEND_NOT_CONFIGURED);
    assert(strcmp(nova_error_lookup(NOVA_ERROR_PULSE_BACKEND_NOT_CONFIGURED)->symbol, "NOVA-1901") == 0);
    assert(nova_error_map_external(NOVA_ERROR_ORIGIN_NETWORK, NOVA_EXTERNAL_FAILURE_TIMEOUT) == NOVA_ERROR_PULSE_TIMEOUT);
    assert(nova_error_map_external(NOVA_ERROR_ORIGIN_COMPATIBILITY, NOVA_EXTERNAL_FAILURE_UNKNOWN) == NOVA_ERROR_COMPATIBILITY_FAILURE);
    assert(nova_error_map_external(NOVA_ERROR_ORIGIN_ROSALINA, NOVA_EXTERNAL_FAILURE_UNKNOWN) == NOVA_ERROR_COMPATIBILITY_FAILURE);
    assert(nova_error_map_external(NOVA_ERROR_ORIGIN_LUMA_PLUGIN, NOVA_EXTERNAL_FAILURE_UNKNOWN) == NOVA_ERROR_COMPATIBILITY_FAILURE);
    assert(nova_error_from_update_error(NOVA_UPDATE_ERROR_SIGNATURE_REJECTED) == NOVA_ERROR_UPDATE_SIGNATURE_REJECTED);
    assert(nova_error_from_update_error(NOVA_UPDATE_ERROR_HASH_REJECTED) == NOVA_ERROR_UPDATE_PACKAGE_REJECTED);
    assert(strcmp(nova_error_origin_name(NOVA_ERROR_ORIGIN_ROSALINA, NOVA_LOCALE_PL), "Warstwa zgodnosci") == 0);
    assert(strstr(nova_error_catalog_status_name(NOVA_ERROR_CATALOG_RESERVED, NOVA_LOCALE_PL), "Zarezerwowany") != NULL);

    assert(nova_error_from_profile_status(NOVA_PROFILE_RESOLVE_LOADED) == NOVA_ERROR_NONE);
    assert(nova_error_from_profile_status(NOVA_PROFILE_RESOLVE_CREATED) == NOVA_ERROR_NONE);
    assert(nova_error_from_profile_status(NOVA_PROFILE_RESOLVE_CORRUPT_FALLBACK) == NOVA_ERROR_PROFILE_CORRUPT);
    assert(nova_error_from_profile_status(NOVA_PROFILE_RESOLVE_VOLATILE_DEFAULT) == NOVA_ERROR_PROFILE_STORAGE_FAILED);
    assert(nova_error_from_profile_status(NOVA_PROFILE_RESOLVE_INVALID_ARGUMENT) == NOVA_ERROR_INTERNAL_STATE);
}

static void test_event_log(void)
{
    NovaEventLog log;
    NovaEventRecord record;
    char exported[NOVA_EVENT_LOG_EXPORT_CAPACITY];
    size_t written = 0U;
    unsigned int i;
    NovaErrorEnvelope envelope;

    nova_event_log_init(&log, false);
    assert(!nova_event_log_append(&log, 1U, NOVA_SEVERITY_INFO, NOVA_ERROR_NONE, "disabled"));
    assert(nova_event_log_count(&log) == 0U);

    nova_event_log_set_enabled(&log, true);
    assert(nova_event_log_append(&log, 12U, NOVA_SEVERITY_WARNING,
                                 NOVA_ERROR_THEME_INVALID, "Theme|bad\nvalue"));
    assert(nova_event_log_append(&log, 13U, NOVA_SEVERITY_ERROR,
                                 NOVA_ERROR_SD_UNAVAILABLE, "Card not ready"));
    assert(nova_event_log_count(&log) == 2U);
    nova_error_envelope_set(&envelope, NOVA_ERROR_ORIGIN_COMPATIBILITY,
                            NOVA_EXTERNAL_FAILURE_UNKNOWN, 0xA1B2C3D4U, true);
    assert(envelope.code == NOVA_ERROR_COMPATIBILITY_FAILURE);
    assert(nova_event_log_append_envelope(&log, 14U, NOVA_SEVERITY_ERROR,
                                          &envelope, "Compatibility component failed"));
    assert(nova_event_log_get_newest(&log, 0U, &record));
    assert(record.code == NOVA_ERROR_COMPATIBILITY_FAILURE);
    assert(record.origin == NOVA_ERROR_ORIGIN_COMPATIBILITY);
    assert(record.has_native_code && record.native_code == 0xA1B2C3D4U);
    assert(nova_event_log_get_newest(&log, 1U, &record));
    assert(record.sequence == 2U);
    assert(record.code == NOVA_ERROR_SD_UNAVAILABLE);
    assert(nova_event_log_get_newest(&log, 2U, &record));
    assert(record.sequence == 1U);
    assert(strcmp(record.detail, "Theme bad value") == 0);
    assert(!nova_event_log_get_newest(&log, 3U, &record));
    assert(nova_event_log_export_text(&log, exported, sizeof(exported), &written));
    assert(strstr(exported, "NOVA-1A01") != NULL);
    assert(strstr(exported, "Compatibility layer") != NULL);

    /* A foreign/native code must never be formatted as a fake NOVA-xxxx. */
    assert(nova_event_log_append(&log, 15U, NOVA_SEVERITY_ERROR,
                                 (NovaErrorCode)0xD9001234U, "Unknown external status"));
    assert(nova_event_log_get_newest(&log, 0U, &record));
    assert(record.code == NOVA_ERROR_UNKNOWN);
    assert(!record.has_native_code);

    for (i = 0U; i < NOVA_EVENT_LOG_CAPACITY + 3U; ++i) {
        assert(nova_event_log_append(&log, 20U + i, NOVA_SEVERITY_INFO,
                                     NOVA_ERROR_NONE, "normal event"));
    }
    assert(nova_event_log_count(&log) == NOVA_EVENT_LOG_CAPACITY);
    assert(nova_event_log_dropped(&log) == 7U);
    assert(nova_event_log_get_newest(&log, 0U, &record));
    assert(record.sequence == 23U);

    assert(nova_event_log_export_text(&log, exported, sizeof(exported), &written));
    assert(written > 0U);
    assert(strstr(exported, "NoVaCORE event log v2") != NULL);
    assert(strstr(exported, "nova_code|component|has_native_code|native_code") != NULL);
    assert(!nova_event_log_export_text(&log, exported, 8U, &written));

    nova_event_log_clear(&log);
    assert(nova_event_log_count(&log) == 0U);
    assert(nova_event_log_dropped(&log) == 0U);
    assert(nova_event_log_append(&log, 50U, NOVA_SEVERITY_INFO, NOVA_ERROR_NONE, "after clear"));
    assert(nova_event_log_get_newest(&log, 0U, &record));
    assert(record.sequence == 24U);
}

int main(void)
{
    test_error_catalog();
    test_event_log();
    puts("NoVaCORE diagnostics tests: PASS");
    return 0;
}
