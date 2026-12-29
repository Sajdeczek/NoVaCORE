#include <stdio.h>
#include <string.h>

#include "nova/game_profile.h"
#include "nova/profile_fs.h"
#include "nova/profile_store.h"

static bool parse_class_name(const char *text, NovaGameClass *out)
{
    if (strcmp(text, "unknown") == 0) *out = NOVA_GAME_CLASS_UNKNOWN;
    else if (strcmp(text, "light") == 0) *out = NOVA_GAME_CLASS_LIGHT;
    else if (strcmp(text, "standard") == 0) *out = NOVA_GAME_CLASS_STANDARD;
    else if (strcmp(text, "demanding") == 0) *out = NOVA_GAME_CLASS_DEMANDING;
    else return false;
    return true;
}

static const char *class_name(NovaGameClass game_class)
{
    switch (game_class) {
        case NOVA_GAME_CLASS_LIGHT: return "light";
        case NOVA_GAME_CLASS_STANDARD: return "standard";
        case NOVA_GAME_CLASS_DEMANDING: return "demanding";
        case NOVA_GAME_CLASS_UNKNOWN:
        default: return "unknown";
    }
}

static const char *mode_name(NovaProfileMode mode)
{
    switch (mode) {
        case NOVA_PROFILE_MODE_LOW_OVERHEAD: return "low_overhead";
        case NOVA_PROFILE_MODE_DIAGNOSTIC: return "diagnostic";
        case NOVA_PROFILE_MODE_NO_CHANGE:
        default: return "no_change";
    }
}

static void print_profile(const NovaGameProfile *profile)
{
    char title_id[NOVA_TITLE_ID_HEX_LENGTH + 1U];
    NovaEffectivePolicy policy;

    nova_title_id_format(profile->title_id, title_id);
    (void)nova_profile_resolve_policy(profile, &policy);

    printf("Title ID: %s\n", title_id);
    printf("Class: %s\n", class_name(profile->game_class));
    printf("Enabled: %s\n", profile->enabled ? "yes" : "no");
    printf("Mode: %s\n", mode_name(profile->mode));
    printf("NoVaCORE overlay: %s\n", policy.allow_nova_overlay ? "allowed" : "disabled");
    printf("NoVaCORE background diagnostics: %s\n",
           policy.allow_background_diagnostics ? "allowed" : "disabled");
    printf("NoVaCORE event log: %s\n", policy.allow_event_log ? "allowed" : "disabled");
    printf("Log policy: %u\n", (unsigned int)profile->log_policy);
    printf("Auto-created: %s\n", profile->auto_created ? "yes" : "no");
}

static void print_usage(const char *program)
{
    fprintf(stderr,
        "Usage:\n"
        "  %s <profile-directory> <TITLE_ID> [unknown|light|standard|demanding]\n\n"
        "Without a class, loads an existing profile or creates the safe default.\n"
        "With a class, creates a new preset profile and never overwrites an existing one.\n"
        "Example: %s ./profiles 000400000FF40A00 demanding\n",
        program, program);
}

int main(int argc, char **argv)
{
    NovaProfileFsStore fs;
    NovaProfileStore store;
    NovaGameProfile profile;
    uint64_t title_id;
    NovaProfileResolveStatus status;

    if (argc != 3 && argc != 4) {
        print_usage(argv[0]);
        return 2;
    }
    if (!nova_title_id_parse(argv[2], &title_id)) {
        fprintf(stderr, "Invalid Title ID: expected 16 hexadecimal digits.\n");
        return 2;
    }
    if (!nova_profile_fs_init(&fs, argv[1]) || !nova_profile_fs_prepare(&fs)) {
        fprintf(stderr, "Could not prepare profile directory: %s\n", argv[1]);
        return 1;
    }

    store = nova_profile_fs_interface(&fs);
    if (argc == 4) {
        NovaGameClass game_class;
        char serialized[NOVA_PROFILE_TEXT_CAPACITY];
        size_t length = 0U;
        NovaStoreResult write_result;

        if (!parse_class_name(argv[3], &game_class) ||
            !nova_profile_make_preset(title_id, game_class, &profile) ||
            !nova_profile_serialize(&profile, serialized, sizeof(serialized), &length)) {
            fprintf(stderr, "Invalid profile class or profile data.\n");
            return 2;
        }
        write_result = store.write_new(store.context, title_id, serialized, length);
        if (write_result == NOVA_STORE_ALREADY_EXISTS) {
            fprintf(stderr, "Profile already exists; refusing to overwrite it.\n");
            return 3;
        }
        if (write_result != NOVA_STORE_OK) {
            fprintf(stderr, "Could not write profile.\n");
            return 1;
        }
        puts("Created profile:");
        print_profile(&profile);
        return 0;
    }

    status = nova_profile_resolve_title_launch(title_id, &store, &profile);
    if (status == NOVA_PROFILE_RESOLVE_INVALID_ARGUMENT ||
        status == NOVA_PROFILE_RESOLVE_CORRUPT_FALLBACK) {
        fprintf(stderr, "Profile could not be loaded cleanly (status %u).\n",
                (unsigned int)status);
        if (status == NOVA_PROFILE_RESOLVE_CORRUPT_FALLBACK) {
            fprintf(stderr, "Existing file was left untouched.\n");
        }
        return 1;
    }

    printf("Profile status: %u\n", (unsigned int)status);
    print_profile(&profile);
    return 0;
}
