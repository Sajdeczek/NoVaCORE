#!/usr/bin/env sh
set -eu
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
echo "The old submodule workflow is retired. NoVaCORE now fetches a pinned Luma commit."
exec "$ROOT/tools/fetch_and_patch_luma.sh"
