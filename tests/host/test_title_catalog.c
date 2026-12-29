#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "nova/title_catalog.h"

static void test_installed_titles(void)
{
    NovaTitleCatalog catalog;
    NovaTitleEntry entry;
    nova_title_catalog_init(&catalog);
    assert(nova_title_catalog_add_installed(&catalog,
        UINT64_C(0x000400000FF40A00), 1234567U, 7U,
        NOVA_TITLE_KIND_APPLICATION, "CTR-P-ABCD", NULL));
    assert(catalog.count == 1U && catalog.installed_count == 1U);
    assert(nova_title_catalog_find(&catalog, NOVA_TITLE_ORIGIN_INSTALLED_SD,
        UINT64_C(0x000400000FF40A00), &entry));
    assert(entry.version == 7U && entry.installed_size == 1234567U);
    assert(strcmp(entry.label, "CTR-P-ABCD") == 0);
    assert(strcmp(entry.product_code, "CTR-P-ABCD") == 0);

    /* Updating an existing title replaces metadata without duplicating it. */
    assert(nova_title_catalog_add_installed(&catalog,
        UINT64_C(0x000400000FF40A00), 7654321U, 8U,
        NOVA_TITLE_KIND_APPLICATION, "CTR-P-ABCD", NULL));
    assert(catalog.count == 1U && catalog.installed_count == 1U);
    assert(nova_title_catalog_get_origin(&catalog,
        NOVA_TITLE_ORIGIN_INSTALLED_SD, 0U, &entry));
    assert(entry.version == 8U && entry.installed_size == 7654321U);

    assert(nova_title_catalog_add_installed(&catalog,
        UINT64_C(0x0004000201234567), 100U, 1U,
        NOVA_TITLE_KIND_DEMO, NULL, "Title 0004000201234567"));
    assert(catalog.installed_count == 2U);
    assert(!nova_title_catalog_add_installed(&catalog, 0U, 0U, 0U,
        NOVA_TITLE_KIND_OTHER, NULL, "Invalid"));
    assert(!nova_title_catalog_add_installed(&catalog, 9U, 0U, 0U,
        (NovaTitleKind)99, NULL, "Invalid"));
    assert(!nova_title_catalog_add_installed(&catalog, 10U, 0U, 0U,
        NOVA_TITLE_KIND_OTHER, "", ""));
}

static void test_homebrew_paths_and_stable_ids(void)
{
    NovaTitleCatalog catalog;
    NovaTitleEntry first, second;
    nova_title_catalog_init(&catalog);
    assert(nova_title_catalog_add_homebrew(&catalog,
        "sdmc:/3ds/Checkpoint/Checkpoint.3dsx", "Checkpoint"));
    assert(nova_title_catalog_add_homebrew(&catalog,
        "sdmc:/3ds/Checkpoint/Checkpoint.3dsx", "Checkpoint Updated"));
    assert(catalog.count == 1U && catalog.homebrew_count == 1U);
    assert(nova_title_catalog_get_origin(&catalog,
        NOVA_TITLE_ORIGIN_HOMEBREW_3DSX, 0U, &first));
    assert(first.id != 0U && first.path[0] != '\0');
    assert(strcmp(first.label, "Checkpoint Updated") == 0);

    nova_title_catalog_init(&catalog);
    assert(nova_title_catalog_add_homebrew(&catalog,
        "sdmc:/3ds/Checkpoint/Checkpoint.3dsx", "Checkpoint"));
    assert(nova_title_catalog_get_origin(&catalog,
        NOVA_TITLE_ORIGIN_HOMEBREW_3DSX, 0U, &second));
    assert(first.id == second.id); /* Stable across scans. */

    assert(!nova_title_catalog_add_homebrew(&catalog,
        "sdmc:/3ds/../private/App.3dsx", "Unsafe"));
    assert(!nova_title_catalog_add_homebrew(&catalog,
        "sdmc:/3ds/NotAnApp.txt", "Not an app"));
    assert(!nova_title_catalog_add_homebrew(&catalog,
        "sdmc:/3ds/App.3dsx", "Bad\nLabel"));
    assert(!nova_title_catalog_add_homebrew(&catalog,
        "sdmc:/3ds/App.3dsx", ""));
}

static void test_capacity_sort_and_origin_queries(void)
{
    NovaTitleCatalog catalog;
    NovaTitleEntry entry;
    size_t i;
    char path[96];
    char label[32];
    nova_title_catalog_init(&catalog);
    assert(nova_title_catalog_add_homebrew(&catalog,
        "sdmc:/3ds/Zeta/Zeta.3dsx", "Zeta"));
    assert(nova_title_catalog_add_installed(&catalog, 0x100U, 1U, 1U,
        NOVA_TITLE_KIND_APPLICATION, NULL, "Mario"));
    assert(nova_title_catalog_add_homebrew(&catalog,
        "sdmc:/3ds/Alpha/Alpha.3dsx", "Alpha"));
    nova_title_catalog_sort(&catalog);
    assert(nova_title_catalog_get_origin(&catalog,
        NOVA_TITLE_ORIGIN_INSTALLED_SD, 0U, &entry));
    assert(strcmp(entry.label, "Mario") == 0);
    assert(nova_title_catalog_get_origin(&catalog,
        NOVA_TITLE_ORIGIN_HOMEBREW_3DSX, 0U, &entry));
    assert(strcmp(entry.label, "Alpha") == 0);

    for (i = catalog.count; i < NOVA_TITLE_CATALOG_MAX; ++i) {
        (void)snprintf(path, sizeof(path), "sdmc:/3ds/App%02lu/App%02lu.3dsx",
                       (unsigned long)i, (unsigned long)i);
        (void)snprintf(label, sizeof(label), "App%02lu", (unsigned long)i);
        assert(nova_title_catalog_add_homebrew(&catalog, path, label));
    }
    assert(catalog.count == NOVA_TITLE_CATALOG_MAX);
    assert(!nova_title_catalog_add_homebrew(&catalog,
        "sdmc:/3ds/Overflow/Overflow.3dsx", "Overflow"));
    assert(catalog.truncated);
    assert(nova_title_kind_name(NOVA_TITLE_KIND_HOMEBREW) != NULL);
}

int main(void)
{
    test_installed_titles();
    test_homebrew_paths_and_stable_ids();
    test_capacity_sort_and_origin_queries();
    puts("NoVaCORE title catalog tests: PASS");
    return 0;
}
