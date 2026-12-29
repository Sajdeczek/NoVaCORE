#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "launcher_model.h"
#include "nova/home_model.h"

static void move_to(NovaLauncherModel *model, const NovaEventLog *logs, size_t index)
{
    size_t current;
    assert(nova_launcher_is_open(model));
    current = model->selection;
    while (current < index) {
        assert(nova_launcher_move_selection(model, 1, logs));
        ++current;
    }
}

static void test_navigation_and_locales(void)
{
    NovaLauncherModel model;
    NovaLauncherItem item;
    const NovaErrorInfo *error;
    const NovaErrorText *text;
    NovaEventLog logs;

    nova_event_log_init(&logs, true);
    nova_launcher_init(&model);
    assert(!nova_launcher_is_open(&model));
    assert(nova_launcher_open(&model));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_HOME);
    assert(nova_launcher_item_count(&model, &logs) == 8U);

    /* The final Home item is an explicit Close entry; selecting it returns to the game. */
    assert(nova_launcher_get_item(&model, &logs, 7U, NOVA_LOCALE_EN, &item));
    assert(item.action == NOVA_LAUNCHER_ACTION_CLOSE);
    assert(strcmp(item.label, "Close NovaLauncher") == 0);
    move_to(&model, &logs, 7U);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(!nova_launcher_is_open(&model));
    assert(nova_launcher_open(&model));

    /* NovaHome is the first dashboard entry; Quick Start remains under Information. */
    assert(nova_launcher_get_item(&model, &logs, 0U, NOVA_LOCALE_EN, &item));
    assert(strcmp(item.label, "NovaHome") == 0);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_NOVAHOME);
    assert(nova_launcher_back(&model));
    assert(nova_launcher_get_item(&model, &logs, 6U, NOVA_LOCALE_EN, &item));
    assert(item.action == NOVA_LAUNCHER_ACTION_OPEN_LEGACY_MENU);

    move_to(&model, &logs, 5U);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_INFORMATION);
    move_to(&model, &logs, 2U);
    assert(nova_launcher_get_item(&model, &logs, 1U, NOVA_LOCALE_PL, &item));
    assert(strcmp(item.label, "Szybki start") == 0);
    assert(nova_launcher_get_item(&model, &logs, 2U, NOVA_LOCALE_PL, &item));
    assert(strcmp(item.label, "Przewodnik po bledach") == 0);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_PL));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_ERROR_GUIDE);
    assert(nova_launcher_item_count(&model, &logs) == nova_error_catalog_count() + 2U);

    assert(nova_launcher_get_item(&model, &logs, 0U, NOVA_LOCALE_PL, &item));
    assert(item.kind == NOVA_LAUNCHER_ITEM_INFORMATION);
    assert(strstr(item.label, "Bledy obslugiwane przez NoVa") != NULL);
    assert(nova_launcher_move_selection(&model, 1, &logs));
    assert(nova_launcher_get_item(&model, &logs, 1U, NOVA_LOCALE_PL, &item));
    assert(item.kind == NOVA_LAUNCHER_ITEM_ERROR);
    assert(strstr(item.label, "PLAN") != NULL);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_PL));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_ERROR_DETAIL);
    error = nova_launcher_selected_error(&model);
    assert(error != NULL);
    text = nova_error_text(error, NOVA_LOCALE_PL);
    assert(text != NULL && strstr(text->title, "SD") != NULL);
    assert(nova_launcher_back(&model));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_ERROR_GUIDE);

    /* Home-level B/Back closes the launcher instead of trapping the user. */
    while (model.history_depth > 0U) assert(nova_launcher_back(&model));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_HOME);
    assert(nova_launcher_back(&model));
    assert(!nova_launcher_is_open(&model));

    /* Beginner mode exposes explanations, never hardware-control toggles. */
    assert(nova_launcher_open(&model));
    nova_launcher_set_hardware(&model, true, false);
    move_to(&model, &logs, 3U);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_PERFORMANCE);
    assert(nova_launcher_get_item(&model, &logs, 2U, NOVA_LOCALE_EN, &item));
    assert(strstr(item.label, "300 MHz") != NULL);
    assert(item.action == NOVA_LAUNCHER_ACTION_NONE);

    /* Settings -> toggle Advanced; the Old 3DS still gets no overclock action. */
    assert(nova_launcher_back(&model));
    assert(nova_launcher_back(&model));
    assert(nova_launcher_open(&model));
    move_to(&model, &logs, 1U);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_SETTINGS);
    assert(nova_launcher_get_item(&model, &logs, 0U, NOVA_LOCALE_EN, &item));
    assert(item.action == NOVA_LAUNCHER_ACTION_TOGGLE_ADVANCED_MODE);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_advanced_mode(&model));
    assert(nova_launcher_back(&model));
    move_to(&model, &logs, 3U);
    assert(nova_launcher_get_item(&model, &logs, 3U, NOVA_LOCALE_EN, &item));
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_PERFORMANCE);
    assert(nova_launcher_get_item(&model, &logs, 0U, NOVA_LOCALE_EN, &item));
    assert(item.action == NOVA_LAUNCHER_ACTION_NONE);
    assert(strstr(item.label, "268 MHz") != NULL);
    assert(nova_launcher_back(&model));
    assert(nova_launcher_back(&model));
}

static void test_home_tile_routes_and_informational_offline_pages(void)
{
    NovaLauncherModel model;
    NovaEventLog logs;
    NovaLauncherItem item;
    nova_event_log_init(&logs, true);
    nova_launcher_init(&model);
    assert(nova_launcher_open(&model));

    assert(nova_launcher_navigate_home_tile(&model, NOVA_HOME_ID_GAMES));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_TITLE_LIBRARY);
    assert(nova_launcher_back(&model));
    assert(nova_launcher_navigate_home_tile(&model, NOVA_HOME_ID_HOMEBREW));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_HOMEBREW_LIBRARY);
    assert(nova_launcher_back(&model));
    assert(nova_launcher_navigate_home_tile(&model, NOVA_HOME_ID_COMMUNITY));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_COMMUNITY);
    assert(nova_launcher_get_item(&model, &logs, 0U, NOVA_LOCALE_PL, &item));
    assert(item.kind == NOVA_LAUNCHER_ITEM_INFORMATION);
    assert(item.error_code == NOVA_ERROR_NONE);
    assert(strstr(item.label, "domyslnie wylaczone") != NULL);
    assert(!nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_PL));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_COMMUNITY);
    assert(nova_launcher_selected_error(&model) == NULL);
    assert(nova_launcher_get_item(&model, &logs, 1U, NOVA_LOCALE_PL, &item));
    assert(item.kind == NOVA_LAUNCHER_ITEM_INFORMATION);
    assert(strstr(item.label, "Backend: niepodlaczony") != NULL);
    assert(nova_launcher_back(&model));

    assert(nova_launcher_navigate_home_tile(&model, NOVA_HOME_ID_SETTINGS));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_SETTINGS);
    assert(nova_launcher_back(&model));
    assert(nova_launcher_navigate_home_tile(&model, NOVA_HOME_ID_HELP));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_INFORMATION);
    assert(nova_launcher_back(&model));
    assert(nova_launcher_navigate_home_tile(&model, NOVA_HOME_ID_SYSTEM_INFO));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_SYSTEM_INFO);
    assert(nova_launcher_back(&model));
    assert(nova_launcher_navigate_home_tile(&model, NOVA_HOME_ID_ERROR_GUIDE));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_ERROR_GUIDE);
    assert(nova_launcher_back(&model));
    assert(nova_launcher_navigate_home_tile(&model, NOVA_HOME_ID_EVENT_LOGS));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_LOGS);
    assert(nova_launcher_back(&model));
    assert(nova_launcher_navigate_home_tile(&model, NOVA_HOME_ID_APPEARANCE));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_APPEARANCE);
    assert(nova_launcher_navigate_home_tile(&model, NOVA_HOME_ID_RESOURCE_MONITOR));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_RESOURCE_MONITOR);
    assert(nova_launcher_back(&model));
    assert(nova_launcher_navigate_home_tile(&model, NOVA_HOME_ID_INPUT_TESTER));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_INPUT_TESTER);
    assert(nova_launcher_back(&model));
    assert(nova_launcher_navigate_home_tile(&model, NOVA_HOME_ID_QUICK_PANEL));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_QUICK_PANEL);
    assert(nova_launcher_item_count(&model, &logs) == 7U);
    assert(nova_launcher_get_item(&model, &logs, 4U, NOVA_LOCALE_EN, &item));
    assert(item.action == NOVA_LAUNCHER_ACTION_TOGGLE_ADVANCED_MODE);
    for (size_t quick_i = 0U; quick_i < 4U; ++quick_i)
        assert(nova_launcher_move_selection(&model, 1, &logs));
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_advanced_mode(&model));
    assert(nova_launcher_get_item(&model, &logs, 5U, NOVA_LOCALE_EN, &item));
    assert(item.action == NOVA_LAUNCHER_ACTION_TOGGLE_EVENT_LOGGING);
    assert(nova_launcher_back(&model));
    assert(!nova_launcher_navigate_home_tile(&model, NOVA_HOME_ID_TOOLS));
    assert(!nova_launcher_navigate_home_tile(&model, 0xDEADBEEFU));

    assert(nova_launcher_navigate_to(&model, NOVA_LAUNCHER_UPDATE_CENTER));
    assert(nova_launcher_get_item(&model, &logs, 0U, NOVA_LOCALE_EN, &item));
    assert(item.kind == NOVA_LAUNCHER_ITEM_INFORMATION);
    assert(item.error_code == NOVA_ERROR_NONE);
    assert(strstr(item.label, "network client is not connected") != NULL);
    assert(!nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_UPDATE_CENTER);

    assert(!nova_launcher_navigate_to(&(NovaLauncherModel){0}, NOVA_LAUNCHER_HOME));
}

static void test_logs_and_bounded_navigation(void)
{
    NovaLauncherModel model;
    NovaLauncherItem item;
    NovaEventLog logs;
    NovaEventRecord selected;

    nova_event_log_init(&logs, true);
    nova_launcher_init(&model);
    assert(nova_launcher_open(&model));

    /* Home -> Settings -> Diagnostics -> Event logs. */
    move_to(&model, &logs, 1U);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_SETTINGS);
    move_to(&model, &logs, 3U);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_DIAGNOSTICS);
    move_to(&model, &logs, 2U);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_LOGS);
    assert(nova_launcher_item_count(&model, &logs) == 2U);
    assert(nova_launcher_get_item(&model, &logs, 0U, NOVA_LOCALE_EN, &item));
    assert(item.kind == NOVA_LAUNCHER_ITEM_INFORMATION);
    assert(strstr(item.label, "No events") != NULL);

    assert(nova_event_log_append(&logs, 101U, NOVA_SEVERITY_ERROR,
                                 NOVA_ERROR_SD_UNAVAILABLE, "SD read timed out"));
    assert(nova_launcher_item_count(&model, &logs) == 2U);
    assert(nova_launcher_get_item(&model, &logs, 0U, NOVA_LOCALE_EN, &item));
    assert(item.kind == NOVA_LAUNCHER_ITEM_LOG);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_LOG_DETAIL);
    assert(nova_launcher_selected_log(&model, &selected));
    assert(selected.code == NOVA_ERROR_SD_UNAVAILABLE);
    assert(strcmp(selected.detail, "SD read timed out") == 0);

    nova_launcher_close(&model);
    assert(!nova_launcher_is_open(&model));
    assert(!nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
}


static void test_new3ds_advanced_performance_controls(void)
{
    NovaLauncherModel model;
    NovaLauncherItem item;
    NovaEventLog logs;

    nova_event_log_init(&logs, true);
    nova_launcher_init(&model);
    nova_launcher_set_hardware(&model, true, true);
    assert(nova_launcher_open(&model));

    /* Settings -> toggle Advanced -> Performance. */
    move_to(&model, &logs, 1U);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_get_item(&model, &logs, 0U, NOVA_LOCALE_EN, &item));
    assert(item.action == NOVA_LAUNCHER_ACTION_TOGGLE_ADVANCED_MODE);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_advanced_mode(&model));
    assert(nova_launcher_back(&model));
    move_to(&model, &logs, 3U);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_PERFORMANCE);
    assert(nova_launcher_get_item(&model, &logs, 0U, NOVA_LOCALE_EN, &item));
    assert(item.action == NOVA_LAUNCHER_ACTION_TOGGLE_CPU_CLOCK);
    assert(nova_launcher_get_item(&model, &logs, 1U, NOVA_LOCALE_EN, &item));
    assert(item.action == NOVA_LAUNCHER_ACTION_TOGGLE_L2_CACHE);
}


static void test_new3ds_beginner_performance_description(void)
{
    NovaLauncherModel model;
    NovaLauncherItem item;
    NovaEventLog logs;

    nova_event_log_init(&logs, true);
    nova_launcher_init(&model);
    nova_launcher_set_hardware(&model, true, true);
    assert(nova_launcher_open(&model));
    move_to(&model, &logs, 3U);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_PERFORMANCE);
    assert(nova_launcher_get_item(&model, &logs, 1U, NOVA_LOCALE_EN, &item));
    assert(strstr(item.label, "New 3DS") != NULL);
    assert(strstr(item.label, "804 MHz") != NULL);
    assert(item.action == NOVA_LAUNCHER_ACTION_NONE);
}


static void test_new_information_pages(void)
{
    NovaLauncherModel model;
    NovaEventLog logs;
    NovaLauncherItem item;
    nova_event_log_init(&logs, true);
    nova_launcher_init(&model);
    assert(nova_launcher_open(&model));
    move_to(&model, &logs, 5U);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_INFORMATION);

    move_to(&model, &logs, 4U);
    assert(nova_launcher_get_item(&model, &logs, 4U, NOVA_LOCALE_EN, &item));
    assert(strcmp(item.label, "Compatibility status") == 0);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_COMPATIBILITY);
    assert(nova_launcher_item_count(&model, &logs) == 7U);
    assert(nova_launcher_get_item(&model, &logs, 4U, NOVA_LOCALE_EN, &item));
    assert(strstr(item.label, "anti-cheat") != NULL);
    assert(nova_launcher_back(&model));

    move_to(&model, &logs, 5U);
    assert(nova_launcher_get_item(&model, &logs, 5U, NOVA_LOCALE_EN, &item));
    assert(strcmp(item.label, "NovaHome preview") == 0);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_NOVAHOME);
    assert(nova_launcher_back(&model));

    move_to(&model, &logs, 6U);
    assert(nova_launcher_get_item(&model, &logs, 6U, NOVA_LOCALE_EN, &item));
    assert(strcmp(item.label, "NovaPulse community") == 0);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_COMMUNITY);
    assert(nova_launcher_get_item(&model, &logs, 0U, NOVA_LOCALE_EN, &item));
    assert(item.kind == NOVA_LAUNCHER_ITEM_INFORMATION);
    assert(item.error_code == NOVA_ERROR_NONE);
    assert(strstr(item.label, "disabled by default") != NULL);
    assert(!nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_COMMUNITY);
    assert(nova_launcher_selected_error(&model) == NULL);
    assert(nova_launcher_get_item(&model, &logs, 1U, NOVA_LOCALE_EN, &item));
    assert(strstr(item.label, "not connected") != NULL);

    /* Disabled NovaPulse is informational; one Back returns to Information. */
    assert(nova_launcher_back(&model));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_INFORMATION);
    assert(nova_launcher_back(&model));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_HOME);

    /* Settings -> Update Center reports offline status without an error dialog. */
    move_to(&model, &logs, 1U);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_SETTINGS);
    move_to(&model, &logs, 4U);
    assert(nova_launcher_get_item(&model, &logs, 4U, NOVA_LOCALE_EN, &item));
    assert(strcmp(item.label, "Update Center") == 0);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_UPDATE_CENTER);
    assert(nova_launcher_get_item(&model, &logs, 0U, NOVA_LOCALE_EN, &item));
    assert(item.kind == NOVA_LAUNCHER_ITEM_INFORMATION);
    assert(item.error_code == NOVA_ERROR_NONE);
    assert(strstr(item.label, "network client is not connected") != NULL);
    assert(!nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_UPDATE_CENTER);
    assert(nova_launcher_back(&model));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_SETTINGS);
    move_to(&model, &logs, 5U);
    assert(nova_launcher_get_item(&model, &logs, 5U, NOVA_LOCALE_EN, &item));
    assert(strcmp(item.label, "Recovery & Backups") == 0);
    assert(nova_launcher_activate_selected(&model, &logs, NOVA_LOCALE_EN));
    assert(nova_launcher_current_page(&model) == NOVA_LAUNCHER_RECOVERY_CENTER);
}

int main(void)
{
    test_navigation_and_locales();
    test_home_tile_routes_and_informational_offline_pages();
    test_logs_and_bounded_navigation();
    test_new3ds_advanced_performance_controls();
    test_new3ds_beginner_performance_description();
    test_new_information_pages();
    puts("NoVaCORE NovaLauncher model tests: PASS");
    return 0;
}
