# NoVaCORE v0.20.0-dev build and test report

## Changes

- Default language of the companion NovaLauncher is now English; Polish remains selectable with Y.
- Added `app/source/core/input_remapper.c` and `app/include/nova/input_remapper.h`.
- Added per-title input mapping profiles keyed by the exact 64-bit title ID.
- Supports swapping/redirecting/disabling A/B/X/Y, L/R, ZL/ZR, START/SELECT and all four D-pad directions.
- Added strict profile validation and text serialization/parsing.
- Updated the Game Profiles page and added `docs/INPUT_REMAPPER.md` with the profile format and current implementation boundary.

## Verification

- 19/19 host test executables passed, including the new input remapper test.
- 15/15 integration scripts passed. The aggregate `make test` invocation reached the title-scanner integration test before exceeding the execution time limit; the title-scanner test and the three remaining integration scripts were then run separately and passed.
- The new remapper test passed under AddressSanitizer and UndefinedBehaviorSanitizer.
- Host compilation uses C99, `-Wall -Wextra -Werror -pedantic`.

## Important limitations

The remapping engine is implemented and tested, but the firmware does not yet apply remapped controls to games. The interactive per-game editor, SD profile-store adapter, title-launch activation and low-level HID hook are still pending. The Game Profiles page explicitly says so. This release does not claim that controls are already remapped in-game.

NovaPulse is disabled by default and has no connected network client/server in this release. The updater has no production network transport or SD staging writer. This release makes no network requests.

This remains a Luma3DS hybrid source project. No `boot.firm` was produced and no physical Old 3DS/New 3DS hardware test was performed. No FPS or battery gains are claimed.
