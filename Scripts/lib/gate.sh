#!/usr/bin/env bash

# Full hosted gate. ci-gate.sh supplies tool, build and logging helpers.
trinket_run_full_gate() {
  trinket_gate_ensure_tools

  trinket_log_section "Generating Xcode project / catalogs"
  ./Scripts/generate.sh

  # Share the result tenant with the generated-output checks and later wrappers.
  trinket_run_env_init

  trinket_log_section "Assert generated output is committed"
  if ! ./Scripts/assert-generated-output.sh; then
    if [[ -n "${GITHUB_ACTIONS:-}" ]]; then
      echo "::error::Generated output drifted. Run ./Scripts/generate.sh and commit Trinket.xcodeproj + Generated catalogs."
    fi
    return 1
  fi

  trinket_log_section "Check generation idempotence"
  ./Scripts/assert-generated-output.sh --idempotent

  trinket_log_section "Style check"
  ./Scripts/test.sh style

  trinket_log_section "Script checks"
  if [[ "${TRINKET_SCRIPT_REGRESSIONS:-true}" == false ]]; then
    ./Scripts/test-scripts.sh --syntax-only
  else
    ./Scripts/test-scripts.sh
  fi

  trinket_log_section "Cheap slices"
  python3 Scripts/internal/cheap_slices.py --style-checked --platform "${TRINKET_GATE_PLATFORM:-all}"

  trinket_log_section "Gate checks passed"
}
