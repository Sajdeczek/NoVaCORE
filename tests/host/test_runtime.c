#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "nova/game_profile.h"
#include "nova/resource_budget.h"
#include "nova/runtime_policy.h"
#include "nova/ui_theme.h"
#include "../../firmware/overlay/overlay_model.h"

static void test_budget(void)
{
    NovaResourceBudget budget;
    assert(nova_budget_init(&budget, 1024U));
    assert(nova_budget_available(&budget) == 1024U);
    assert(nova_budget_acquire(&budget, 400U));
    assert(nova_budget_acquire(&budget, 500U));
    assert(!nova_budget_acquire(&budget, 125U));
    assert(budget.used_bytes == 900U);
    assert(budget.peak_bytes == 900U);
    assert(nova_budget_available(&budget) == 124U);
    assert(nova_budget_release(&budget, 400U));
    assert(!nova_budget_release(&budget, 600U));
    assert(nova_budget_release(&budget, 500U));
    assert(budget.used_bytes == 0U);
    assert(!nova_budget_init(&budget, 0U));
}

static void test_runtime_policy(void)
{
    NovaGameProfile profile;
    NovaRuntimePolicy policy;

    assert(nova_profile_make_default(0x000400000FF40A00ULL, &profile));
    assert(nova_runtime_policy_resolve(&profile, &policy));
    /* Conservative unknown-title profile suppresses NoVaCORE optional modules. */
    assert(!policy.overlay_available);
    assert(!policy.background_diagnostics);
    assert(!policy.event_log);
    assert(!policy.overlay_auto_open);
    assert(!policy.keep_theme_assets_resident_when_closed);

    assert(nova_profile_make_preset(0x000400000FF40A01ULL,
                                    NOVA_GAME_CLASS_LIGHT, &profile));
    assert(nova_runtime_policy_resolve(&profile, &policy));
    assert(policy.overlay_available);
    assert(!policy.overlay_auto_open);
    assert(policy.load_theme_assets_on_open);
    assert(!policy.keep_theme_assets_resident_when_closed);
}

static void test_overlay_lifecycle(void)
{
    NovaGameProfile profile;
    NovaRuntimePolicy policy;
    NovaOverlayModel overlay;
    NovaTheme theme;

    assert(nova_profile_make_preset(0x000400000FF40A02ULL,
                                    NOVA_GAME_CLASS_LIGHT, &profile));
    assert(nova_runtime_policy_resolve(&profile, &policy));
    assert(nova_overlay_model_init(&overlay, &policy));
    assert(!overlay.open);
    assert(!overlay.theme_resident);
    assert(!nova_overlay_model_next_page(&overlay));

    nova_theme_default_minimal(&theme);
    assert(nova_overlay_model_open(&overlay, &theme));
    assert(overlay.open);
    assert(overlay.theme_resident);
    assert(overlay.page == NOVA_OVERLAY_PAGE_OVERVIEW);
    assert(nova_overlay_model_next_page(&overlay));
    assert(overlay.page == NOVA_OVERLAY_PAGE_PERFORMANCE);
    assert(nova_overlay_model_previous_page(&overlay));
    assert(overlay.page == NOVA_OVERLAY_PAGE_OVERVIEW);
    nova_overlay_model_close(&overlay);
    assert(!overlay.open);
    assert(!overlay.theme_resident);
    assert(overlay.theme.name[0] == '\0');

    /* Unknown-title safe profile keeps the NoVaCORE overlay unavailable. */
    assert(nova_profile_make_default(0x000400000FF40A03ULL, &profile));
    assert(nova_runtime_policy_resolve(&profile, &policy));
    assert(nova_overlay_model_init(&overlay, &policy));
    assert(!nova_overlay_model_open(&overlay, &theme));
}

static void test_theme_roundtrip(void)
{
    NovaTheme original;
    NovaTheme parsed;
    char buffer[NOVA_THEME_TEXT_CAPACITY];
    size_t written = 0U;

    nova_theme_default_minimal(&original);
    assert(nova_theme_validate(&original));
    assert(nova_theme_serialize(&original, buffer, sizeof(buffer), &written));
    assert(written > 0U);
    assert(nova_theme_parse(buffer, written, &parsed));
    assert(strcmp(parsed.name, "minimal") == 0);
    assert(parsed.palette.background == original.palette.background);
    assert(parsed.palette.accent == original.palette.accent);
    assert(parsed.palette.border == original.palette.border);

    buffer[written / 2U] = '\0';
    assert(!nova_theme_parse(buffer, written / 2U, &parsed));
}

int main(void)
{
    test_budget();
    test_runtime_policy();
    test_theme_roundtrip();
    test_overlay_lifecycle();
    puts("NoVaCORE overlay/runtime tests: PASS");
    return 0;
}
