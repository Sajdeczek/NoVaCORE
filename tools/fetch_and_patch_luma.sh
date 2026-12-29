#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO="$ROOT/upstream/Luma3DS"
PIN="78d2a27cc92220bde8365caa48e3291363f2e253"
URL="https://github.com/LumaTeam/Luma3DS.git"

if ! command -v git >/dev/null 2>&1; then
    echo "Git is required to fetch the pinned Luma3DS source." >&2
    exit 2
fi

if [[ ! -d "$REPO/.git" ]]; then
    if [[ -e "$REPO" ]]; then
        echo "Refusing to overwrite $REPO; move or copy the existing directory aside first." >&2
        exit 2
    fi
    mkdir -p "$(dirname "$REPO")"
    git clone --filter=blob:none --no-checkout "$URL" "$REPO"
fi

# If a previous NoVaCORE integration is present, validate it before checkout.
# This prevents accidentally layering a bug-fix patch on an older modified tree.
if [[ -f "$REPO/sysmodules/rosalina/source/novacore.c" ]] ||    grep -q 'NoVaCORE...' "$REPO/sysmodules/rosalina/source/menus.c" 2>/dev/null; then
    python3 "$ROOT/tools/apply_luma_integration.py" --repo "$REPO"
    exit $?
fi

git -C "$REPO" cat-file -e "$PIN^{commit}"
git -C "$REPO" checkout --detach "$PIN"
python3 "$ROOT/tools/apply_luma_integration.py" --repo "$REPO"

echo
echo "NoVaCORE Rosalina page integrated into the pinned Luma3DS source."
echo "Next: make luma-build (requires the official Luma toolchain)."
