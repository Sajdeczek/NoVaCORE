#!/usr/bin/env python3
"""Apply the NoVaCORE presentation layer to Luma's early SELECT config menu.

This keeps the upstream ARM9 configuration data model and boot/recovery flow.
Only the presentation labels/highlight and an optional next-boot BAX animation
file toggle are added. BAX itself remains a separately supplied first-stage FIRM.
"""
from __future__ import annotations

from pathlib import Path

SENTINEL = "NoVaCORE BOOT MENU"

HELPER_SOURCE = r"""#define NOVA_BOOT_MENU_ACCENT 0x07D7u
#define NOVA_BOOT_MENU_MUTED  0x9CF3u
#define NOVA_BAX_ANIMATION_PATH "sdmc:/bax/novacore_intro.bax"
#define NOVA_BAX_DISABLED_PATH "sdmc:/bax/novacore_intro.bax.disabled"
#define NOVA_BAX_SECOND_STAGE_PATH "sdmc:/bax/boot.firm"
#define NOVA_BAX_CHAIN_MARKER_PATH "sdmc:/bax/novacore_bax_chain.enabled"
#define NOVA_AUTOSTART_DISABLED_PATH "sdmc:/novacore_autostart.disabled"

/* BAX is an optional first-stage FIRM supplied separately by the user. This
 * toggle only moves its animation file, so the choice takes effect next boot.
 * NovaHome autostart defaults ON; a marker file opts out. These controls never
 * change SD:/boot.firm or the NoVaCORE/Luma recovery chain. */
static bool novaToggleBaxAnimation(void)
{
    u32 activeSize = getFileSize(NOVA_BAX_ANIMATION_PATH);
    u32 disabledSize = getFileSize(NOVA_BAX_DISABLED_PATH);
    u8 copyBuffer[0x1000];

    if (getFileSize(NOVA_BAX_CHAIN_MARKER_PATH) == 0 ||
        getFileSize(NOVA_BAX_SECOND_STAGE_PATH) == 0 ||
        (activeSize == 0 && disabledSize == 0) ||
        (activeSize != 0 && disabledSize != 0))
        return false;

    if (activeSize != 0)
    {
        if (!fileCopy(NOVA_BAX_ANIMATION_PATH, NOVA_BAX_DISABLED_PATH,
                      false, copyBuffer, sizeof(copyBuffer)) ||
            getFileSize(NOVA_BAX_DISABLED_PATH) != activeSize)
        {
            /* A failed/short copy must not leave a second, ambiguous file. */
            (void)fileDelete(NOVA_BAX_DISABLED_PATH);
            return false;
        }
        if (!fileDelete(NOVA_BAX_ANIMATION_PATH))
        {
            (void)fileDelete(NOVA_BAX_DISABLED_PATH);
            return false;
        }
    }
    else
    {
        if (!fileCopy(NOVA_BAX_DISABLED_PATH, NOVA_BAX_ANIMATION_PATH,
                      false, copyBuffer, sizeof(copyBuffer)) ||
            getFileSize(NOVA_BAX_ANIMATION_PATH) != disabledSize)
        {
            (void)fileDelete(NOVA_BAX_ANIMATION_PATH);
            return false;
        }
        if (!fileDelete(NOVA_BAX_DISABLED_PATH))
        {
            (void)fileDelete(NOVA_BAX_ANIMATION_PATH);
            return false;
        }
    }
    return true;
}

static bool novaToggleHomeAutostart(void)
{
    static const u8 disabledMarker = 1;
    if (getFileSize(NOVA_AUTOSTART_DISABLED_PATH) != 0)
        return fileDelete(NOVA_AUTOSTART_DISABLED_PATH);
    return fileWrite(&disabledMarker, NOVA_AUTOSTART_DISABLED_PATH, sizeof(disabledMarker));
}

static void novaDrawBaxBootStatus(const char *notice)
{
    u32 hasChainMarker = getFileSize(NOVA_BAX_CHAIN_MARKER_PATH);
    u32 hasSecondStage = getFileSize(NOVA_BAX_SECOND_STAGE_PATH);
    u32 activeSize = getFileSize(NOVA_BAX_ANIMATION_PATH);
    u32 disabledSize = getFileSize(NOVA_BAX_DISABLED_PATH);
    bool novaHomeAutostart = getFileSize(NOVA_AUTOSTART_DISABLED_PATH) == 0;
    char baxStatus[64];
    char status[112];

    if (hasChainMarker == 0 || hasSecondStage == 0)
        snprintf(baxStatus, sizeof(baxStatus), "BAX: not installed");
    else if (activeSize != 0 && disabledSize == 0)
        snprintf(baxStatus, sizeof(baxStatus), "BAX: ON (X)");
    else if (disabledSize != 0 && activeSize == 0)
        snprintf(baxStatus, sizeof(baxStatus), "BAX: OFF (X)");
    else
        snprintf(baxStatus, sizeof(baxStatus), "BAX: file missing/inconsistent");

    snprintf(status, sizeof(status), "NovaHome auto: %s (Y) | %s",
             novaHomeAutostart ? "ON" : "OFF", baxStatus);
    if (notice != NULL && notice[0] != '\0')
    {
        size_t used = strlen(status);
        if (used < sizeof(status) - 1)
            snprintf(status + used, sizeof(status) - used, " | %s", notice);
    }
    drawString(true, 10, 10 + 2 * SPACING_Y, NOVA_BOOT_MENU_MUTED, status);
}

"""


def patch_nova_boot_menu(repo: Path) -> None:
    config_path = repo / "arm9/source/config.c"
    if not config_path.is_file():
        raise FileNotFoundError("Pinned Luma ARM9 config source is missing: arm9/source/config.c")
    source = config_path.read_text(encoding="utf-8")

    if SENTINEL in source:
        required = (
            "#include <stdio.h>",
            "novaToggleBaxAnimation",
            "novaDrawBaxBootStatus",
            "Save and continue boot",
            "NovaHome auto: %s (Y) | %s",
            "MENU_BUTTONS | BUTTON_X | BUTTON_Y",
        )
        missing = [item for item in required if item not in source]
        if missing:
            raise RuntimeError("Partial NoVa boot menu integration; missing: " + ", ".join(missing))
        return

    # The added status renderer uses snprintf; include the declaration
    # explicitly instead of depending on incidental transitive headers.
    if "#include <stdio.h>" not in source:
        stdio_anchor = "#include <strings.h>"
        if source.count(stdio_anchor) != 1:
            raise RuntimeError("Pinned Luma config.c standard-header block changed")
        source = source.replace(stdio_anchor, stdio_anchor + "\n#include <stdio.h>", 1)

    marker = "void configMenu(bool oldPinStatus, u32 oldPinMode)"
    if source.count(marker) != 1:
        raise RuntimeError("Unexpected pinned Luma configMenu() signature; refusing boot-menu patch")
    source = source.replace(marker, HELPER_SOURCE + marker, 1)
    start = source.index(marker)
    body = source[start:]

    replacements = {
        'drawString(true, 10, 10, COLOR_TITLE, CONFIG_TITLE);':
            'drawString(true, 10, 10, NOVA_BOOT_MENU_ACCENT, "NoVaCORE BOOT MENU");',
        'drawString(true, 10, 10 + SPACING_Y, COLOR_TITLE, "Use the DPAD and A to change settings");':
            'drawString(true, 10, 10 + SPACING_Y, NOVA_BOOT_MENU_ACCENT, "D-pad: nav  A: select  X: BAX  Y: NovaHome auto");',
        '"\\nBoot chainloader",': '"\\nLuma compatibility payloads",',
        '"Save and exit"': '"Save and continue boot"',
        '"Boot to the Luma3DS chainloader menu."':
            '"Select a compatible FIRM payload from the preserved Luma chainloader."',
    }
    for old, new in replacements.items():
        if body.count(old) != 1:
            raise RuntimeError(f"Pinned Luma config menu anchor changed or is ambiguous: {old}")
        body = body.replace(old, new, 1)

    # Replace the red selected-row color only inside this boot config menu.
    body = body.replace("COLOR_RED", "NOVA_BOOT_MENU_ACCENT")

    booted_line = ('drawFormattedString(false, 10, SCREEN_HEIGHT - 2 * SPACING_Y, COLOR_YELLOW, '
                   '"Booted from %s via %s", isSdMode ? "SD" : "CTRNAND", bootTypes[(u32)bootType]);')
    if body.count(booted_line) != 1:
        raise RuntimeError("Pinned Luma boot-origin status line changed; refusing boot-menu patch")
    body = body.replace(booted_line, booted_line + "\n    novaDrawBaxBootStatus(NULL);", 1)

    input_anchor = "pressed = waitInput(true) & MENU_BUTTONS;"
    if body.count(input_anchor) != 1:
        raise RuntimeError("Pinned Luma config-menu input mask changed; refusing BAX toggle insertion")
    body = body.replace(input_anchor, "pressed = waitInput(true) & (MENU_BUTTONS | BUTTON_X | BUTTON_Y);", 1)

    wait_anchor = '''        while(!pressed);
        // Force the selection of "save and exit" and trigger it.'''
    wait_replacement = '''        while(!pressed);

        /* Toggle only an already-installed BAX animation file. BAX itself is
         * a separate first-stage FIRM and is never installed from this menu. */
        if (pressed & BUTTON_X)
        {
            bool changed = novaToggleBaxAnimation();
            novaDrawBaxBootStatus(changed ? "changed for next boot" : "not installed or SD write failed");
            continue;
        }

        if (pressed & BUTTON_Y)
        {
            bool changed = novaToggleHomeAutostart();
            novaDrawBaxBootStatus(changed ? "autostart setting saved" : "SD write failed");
            continue;
        }

        // Force the selection of "save and continue boot" and trigger it.'''
    if body.count(wait_anchor) != 1:
        raise RuntimeError("Pinned Luma config-menu input loop changed; refusing BAX toggle insertion")
    body = body.replace(wait_anchor, wait_replacement, 1)

    source = source[:start] + body
    config_path.write_text(source, encoding="utf-8")
