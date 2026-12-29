#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "nova/input_remapper.h"

int main(void)
{
    NovaInputRemapProfile p, parsed;
    char text[NOVA_REMAP_PROFILE_TEXT_CAPACITY];
    size_t written = 0U;
    uint32_t mask;
    nova_remap_profile_init(0x0004000001234500ULL, &p);
    assert(nova_remap_profile_validate(&p));
    mask = (1UL << NOVA_REMAP_A) | (1UL << NOVA_REMAP_B);
    assert(nova_remap_apply_mask(&p, mask) == mask); /* disabled by default */
    p.enabled = true;
    assert(nova_remap_set(&p, NOVA_REMAP_A, NOVA_REMAP_B));
    assert(nova_remap_set(&p, NOVA_REMAP_B, NOVA_REMAP_A));
    assert(nova_remap_set(&p, NOVA_REMAP_X, NOVA_REMAP_NONE));
    mask = (1UL << NOVA_REMAP_A) | (1UL << NOVA_REMAP_B) | (1UL << NOVA_REMAP_X);
    assert(nova_remap_apply_mask(&p, mask) == ((1UL << NOVA_REMAP_A) | (1UL << NOVA_REMAP_B)));
    assert(nova_remap_serialize(&p, text, sizeof(text), &written));
    assert(written > 0U && nova_remap_parse(text, written, &parsed));
    assert(parsed.title_id == p.title_id && parsed.enabled);
    assert(parsed.destination[NOVA_REMAP_A] == NOVA_REMAP_B);
    assert(parsed.destination[NOVA_REMAP_B] == NOVA_REMAP_A);
    assert(parsed.destination[NOVA_REMAP_X] == NOVA_REMAP_NONE);
    { const char *bad = "format_version=1\ntitle_id=0\nenabled=1\nmapping=0";
      assert(!nova_remap_parse(bad, strlen(bad), &parsed)); }
    assert(!nova_remap_set(&p, NOVA_REMAP_A, 99U));
    assert(strcmp(nova_remap_button_name(NOVA_REMAP_ZL), "ZL") == 0);
    puts("input remapper tests passed");
    return 0;
}
