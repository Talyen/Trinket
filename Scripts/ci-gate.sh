#!/usr/bin/env bash
# Full local gate matching CI's generate, style, script, and cheap-slice jobs (no unit/smoke).
set -euo pipefail

cd "$(dirname "$0")/.."
# shellcheck source=lib/tools.sh
source Scripts/lib/tools.sh
# shellcheck source=run-env.sh
source Scripts/run-env.sh
# shellcheck source=build-freshness.sh
source Scripts/build-freshness.sh
# shellcheck source=lib/gate.sh
source Scripts/lib/gate.sh

FAST=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    --fast) FAST=true ;;
    --help|-h)
      cat <<'USAGE'
Usage: ./Scripts/ci-gate.sh [--fast]

The full gate checks generation, committed outputs, style and script regressions,
then runs the remaining checks in Scripts/config/cheap-slices.txt.
--fast runs only the ordered checks in that registry.
USAGE
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 1
      ;;
  esac
  shift
done

if [[ "$FAST" == true ]]; then
  trinket_log_section "Cheap slices"
  python3 Scripts/internal/cheap_slices.py
  trinket_log_section "Fast gate checks passed"
  exit 0
fi

source Scripts/lib/verification-policy.sh
trinket_require_heavy_verification "Full generation/CI gate" || exit $?

# Full order lives in trinket_run_full_gate (lib/gate.sh); the cheap-slice
# registry (config/cheap-slices.txt) owns the slice sequence within it.
trinket_run_full_gate
