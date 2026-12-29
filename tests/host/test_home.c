#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "nova/home_model.h"

int main(void)
{
    NovaHomeModel model;
    NovaHomeTile tile;
    NovaHomeActivation activation;

    nova_home_init(&model);
    assert(model.open && model.count == 13U && model.selection == 0U);
    assert(nova_home_visible_count(&model) == 6U);
    assert(nova_home_get_selected(&model, &tile));
    assert(tile.type == NOVA_HOME_TILE_GAMES && strcmp(tile.label, "Games") == 0);

    /* Alternate list view uses one-dimensional movement. */
    nova_home_toggle_view_mode(&model);
    assert(model.view_mode == NOVA_HOME_VIEW_LIST);
    assert(!nova_home_move(&model, 1, 0));
    assert(nova_home_move(&model, 0, 1) && model.selection == 1U);
    nova_home_toggle_view_mode(&model);
    assert(model.view_mode == NOVA_HOME_VIEW_GRID);
    assert(model.selection == 1U);

    /* Alphabetical sorting is a display mode and never mutates saved tile order. */
    nova_home_toggle_sort_mode(&model);
    assert(model.sort_mode == NOVA_HOME_SORT_ALPHABETICAL);
    assert(nova_home_get_visible(&model, 0U, &tile));
    assert(tile.id == 4U && strcmp(tile.label, "Community") == 0);
    assert(!nova_home_reorder_selected(&model, 1));
    nova_home_toggle_sort_mode(&model);
    assert(model.sort_mode == NOVA_HOME_SORT_CUSTOM);
    assert(nova_home_get_visible(&model, 0U, &tile));
    assert(tile.id == 1U);

    /* The three-column grid moves only to existing tiles. */
    assert(nova_home_move(&model, 1, 0));
    assert(model.selection == 1U);
    assert(nova_home_move(&model, 0, 1));
    assert(model.selection == 4U);
    assert(nova_home_move(&model, 1, 0));
    assert(model.selection == 5U);
    assert(!nova_home_move(&model, 1, 0));
    assert(!nova_home_move(&model, 2, 0));
    assert(!nova_home_move(&model, 1, 1));

    /* Selecting the Tools tile opens its real child collection. */
    assert(nova_home_get_visible(&model, 2U, &tile));
    assert(tile.type == NOVA_HOME_TILE_FOLDER && tile.id == 3U);
    model.selection = 2U;
    activation = nova_home_activate_selected(&model, &tile);
    assert(activation == NOVA_HOME_ACTIVATION_FOLDER_OPENED);
    assert(model.folder_open && model.active_folder_id == 3U);
    assert(nova_home_visible_count(&model) == 7U);
    assert(nova_home_get_selected(&model, &tile));
    assert(strcmp(tile.label, "System Info") == 0);
    assert(nova_home_get_visible(&model, 4U, &tile));
    assert(tile.id == NOVA_HOME_ID_RESOURCE_MONITOR && strcmp(tile.label, "Resource Monitor") == 0);
    assert(nova_home_get_visible(&model, 5U, &tile));
    assert(tile.id == NOVA_HOME_ID_INPUT_TESTER && strcmp(tile.label, "Input Tester") == 0);
    assert(nova_home_get_visible(&model, 6U, &tile));
    assert(tile.id == NOVA_HOME_ID_QUICK_PANEL && strcmp(tile.label, "Quick Panel") == 0);
    assert(!nova_home_move(&model, 0, -1));

    /* Tile order can be changed only in an unfiltered sibling view. */
    assert(nova_home_back(&model)); /* Return to root before reordering root tiles. */
    model.selection = 0U;
    assert(!nova_home_reorder_selected(&model, -1));
    assert(nova_home_reorder_selected(&model, 1));
    assert(nova_home_get_selected(&model, &tile));
    assert(tile.id == 1U);
    assert(nova_home_get_visible(&model, 0U, &tile));
    assert(tile.id == 2U);
    assert(nova_home_reorder_selected(&model, -1));
    assert(nova_home_get_visible(&model, 0U, &tile));
    assert(tile.id == 1U);

    /* Return to Tools so the following favorite checks use folder children. */
    assert(nova_home_open_folder(&model, 3U));

    /* Favorites can filter the current view and are reversible. */
    assert(nova_home_toggle_favorite(&model, 102U));
    assert(nova_home_get_visible(&model, 1U, &tile));
    assert(tile.id == 102U && nova_home_is_favorite(&tile));
    nova_home_set_favorites_only(&model, true);
    assert(!nova_home_reorder_selected(&model, 1));
    assert(nova_home_visible_count(&model) == 1U);
    assert(nova_home_get_selected(&model, &tile));
    assert(tile.id == 102U && nova_home_is_favorite(&tile));
    assert(nova_home_back(&model));
    assert(!model.favorites_only && model.folder_open);
    assert(nova_home_back(&model));
    assert(!model.folder_open && model.active_folder_id == 0U);

    /* Search is bounded, case-insensitive, and does not expose folder children. */
    assert(nova_home_set_search(&model, "home"));
    assert(nova_home_visible_count(&model) == 1U);
    assert(nova_home_get_selected(&model, &tile));
    assert(tile.id == 2U);
    assert(!nova_home_set_search(&model, "invalid|query"));
    assert(!nova_home_set_search(&model, "this query is deliberately longer than buffer"));
    assert(nova_home_back(&model));
    assert(model.search[0] == '\0');

    /* Reject duplicates, invalid parents, invalid labels and invalid tile types. */
    assert(!nova_home_add_tile(&model, NOVA_HOME_TILE_WIDGET, 1U, "Duplicate"));
    assert(!nova_home_add_tile_to_folder(&model, NOVA_HOME_TILE_WIDGET, 150U, 999U, "Orphan"));
    assert(!nova_home_add_tile(&model, (NovaHomeTileType)99, 150U, "Invalid"));
    assert(!nova_home_add_tile(&model, NOVA_HOME_TILE_WIDGET, 150U, "Bad|Label"));
    assert(!nova_home_add_tile(&model, NOVA_HOME_TILE_WIDGET, 151U, "Bad\tLabel"));
    assert(!nova_home_set_search(&model, "bad\tquery"));
    assert(nova_home_add_tile(&model, NOVA_HOME_TILE_WIDGET, 150U, "Clock"));
    assert(nova_home_toggle_favorite(&model, 150U));
    assert(nova_home_remove_tile(&model, 150U));
    assert(!nova_home_remove_tile(&model, 999U));

    /* Folder cannot be removed while it still owns child tiles. */
    assert(!nova_home_remove_tile(&model, 3U));
    assert(nova_home_remove_tile(&model, 103U));
    assert(nova_home_remove_tile(&model, 104U));
    assert(nova_home_remove_tile(&model, NOVA_HOME_ID_RESOURCE_MONITOR));
    assert(nova_home_remove_tile(&model, NOVA_HOME_ID_INPUT_TESTER));
    assert(nova_home_remove_tile(&model, NOVA_HOME_ID_QUICK_PANEL));
    assert(nova_home_remove_tile(&model, 101U));
    assert(nova_home_remove_tile(&model, 102U));
    assert(nova_home_remove_tile(&model, 3U));

    nova_home_close(&model);
    assert(!model.open && nova_home_visible_count(&model) == 0U);
    assert(!nova_home_add_tile(&model, NOVA_HOME_TILE_WIDGET, 200U, "Closed"));

    puts("NoVaCORE NovaHome model tests: PASS");
    return 0;
}
