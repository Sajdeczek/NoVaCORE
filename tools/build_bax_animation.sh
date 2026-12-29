#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MAKEBAX="${MAKEBAX:-makebax}"
command -v "$MAKEBAX" >/dev/null 2>&1 || {
  echo "makebax not found. Install the BAX makebax utility or set MAKEBAX=/path/to/makebax." >&2
  exit 2
}
"$MAKEBAX" "$ROOT/assets/boot/novacore_intro.ivf" \
  "$ROOT/assets/boot/novacore_intro.bax" \
  -s 48 -c 6 -a "NoVaCORE" -i "N expands into Nova"
echo "Created $ROOT/assets/boot/novacore_intro.bax"
