#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
# shellcheck source=lib/tools.sh
source Scripts/lib/tools.sh
trinket_prepend_pinned_tools
source Scripts/lib/output-retention.sh

SKIP_DOCS=false
FAST=false
SYNTAX_ONLY=false
requested_paths=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --skip-docs) SKIP_DOCS=true ;;
    --fast) FAST=true; SKIP_DOCS=true ;;
    --syntax-only) SYNTAX_ONLY=true; SKIP_DOCS=true ;;
    --paths)
      shift
      [[ $# -gt 0 ]] || { echo "--paths requires individual files" >&2; exit 2; }
      requested_paths=("$@")
      break ;;
    --help|-h)
      cat <<'USAGE'
Usage: ./Scripts/test-scripts.sh [--skip-docs] [--fast] [--syntax-only] [--paths <file> ...]

Syntax and regression checks for repository scripts. By default also runs
documentation link/inventory checks via check-docs.py; pass --skip-docs when
a caller already ran the docs gate (for example handoff --final).
--fast skips docs, media audio fixtures, and shell regressions for a quick
local loop; CI runs the full suite. Failed logs are retained under RESULTS_DIR
or .DerivedData/ScriptTestResults; terminal excerpts are bounded.
--syntax-only checks script syntax and cache-path alignment without executing
regressions. Ordinary local handoff uses this mode and defers suites to CI.
Python and shell suites share a parallel worker pool
(up to two local workers; CI uses ncpu; TRINKET_SCRIPT_TEST_JOBS overrides)
and report in selection order; every selected suite is attempted, every
failure is reported, and the first one supplies the exit status. Python workers require at least one
successful test or subtest; empty and entirely skipped modules fail.
--paths selects registered leaf-script regression families. Shared/unknown script
paths and unscoped invocations run all suites. Syntax is scoped to --paths;
cache alignment stays full-tree (cheap static guard). CI uses the unscoped
full suite. --paths consumes remaining arguments.
TRINKET_SCRIPT_TEST_SHARD=INDEX/COUNT runs one disjoint part of the selected
suites; hosted CI runs every part on its own runner.
USAGE
      exit 0
      ;;
    *)
      trinket_args_unknown "$1" "Usage: ./Scripts/test-scripts.sh [--skip-docs] [--fast] [--paths <file> ...]" >&2
      exit 1
      ;;
  esac
  shift
done

if (( ${#requested_paths[@]} > 0 )); then
  normalized="$(PYTHONPATH=Scripts python3 -m internal.change_routing --paths "${requested_paths[@]}")"
  requested_paths=()
  while IFS= read -r path; do requested_paths+=("$path"); done <<< "$normalized"
fi

selection_args=()
if [[ "${TRINKET_GATE_PLATFORM:-}" == macos || "${TRINKET_GATE_PLATFORM:-}" == linux ]]; then
  selection_args=(--platform "$TRINKET_GATE_PLATFORM")
  unset TRINKET_GATE_PLATFORM
fi
if (( ${#requested_paths[@]} > 0 )); then
  selection_args=(--paths "${requested_paths[@]}")
fi
if [[ -n "${TRINKET_SCRIPT_TEST_SHARD:-}" ]]; then
  selection_args+=(--shard "$TRINKET_SCRIPT_TEST_SHARD")
  # Runner fixtures inside a suite must not inherit this run's shard.
  unset TRINKET_SCRIPT_TEST_SHARD
fi
selection="$(python3 Scripts/script_test_selection.py ${selection_args[@]+"${selection_args[@]}"})"
python_modules=()
shell_suites=()
while IFS= read -r suite; do
  [[ -n "$suite" ]] || continue
  case "$suite" in
    *.py)
      [[ "$FAST" == true && "$suite" == */test_media_asset_scripts.py ]] && continue
      module="${suite##*/}"
      python_modules+=("${module%.py}") ;;
    *.sh)
      [[ "$FAST" == true ]] || shell_suites+=("$suite") ;;
  esac
done <<< "$selection"
printf 'Script scope: %d Python and %d shell suites.\n' "${#python_modules[@]}" "${#shell_suites[@]}"

TEST_LOG_ROOT="${RESULTS_DIR:-$PWD/.DerivedData/ScriptTestResults}"
mkdir -p "$TEST_LOG_ROOT"
TEST_LOG_DIR="$(mktemp -d "$TEST_LOG_ROOT/script-tests.XXXXXX")"
trinket_output_retention_begin "$TEST_LOG_DIR"
finish_script_logs() {
  local status=$?
  if [[ -f "$TEST_LOG_DIR/.retention-owner.json" ]]; then
    trinket_output_retention_finish "$TEST_LOG_DIR" "$$" false "$status"
  elif [[ "$status" == 0 && "${TRINKET_KEEP_REPORTS:-0}" != 1 ]]; then
    # This invocation created the unique mktemp directory, even in a custom root.
    rm -rf "$TEST_LOG_DIR"
  fi
  if [[ "$status" -ne 0 ]]; then echo "Script test logs retained: $TEST_LOG_DIR" >&2; fi
}
trap finish_script_logs EXIT

describe_failure() {
  local suite="$1" log="$2" status="$3"
  printf 'FAIL: %s (exit %s)\nFull log: %s\n' "$suite" "$status" "$log" >&2
  python3 Scripts/script_diagnostics.py "$log" || true
}

report_failure() {
  describe_failure "$@"
  exit "$3"
}

run_logged() {
  local suite="$1" log="$2"
  shift 2
  # Append: TEST_LOG_DIR is fresh per run, and shared logs (syntax) must keep
  # every failure's context instead of only the last one.
  if "$@" >>"$log" 2>&1; then
    return 0
  else
    report_failure "$suite" "$log" "$?"
  fi
}

echo "=== Script syntax ==="
syntax_started=$SECONDS
syntax_list=()
syntax_skipped=0
if (( ${#requested_paths[@]} > 0 )); then
  for candidate in "${requested_paths[@]}"; do
    case "$candidate" in
      Scripts/*.sh|Scripts/*.env|Scripts/*.py|Scripts/*.mjs|Scripts/*.rb|Scripts/bin/*)
        [[ -f "$candidate" ]] || continue
        syntax_list+=("$candidate") ;;
      *)
        ((syntax_skipped += 1)) ;;
    esac
  done
else
  # Process substitution hides inventory failures from errexit/pipefail.
  if syntax_inventory="$(
    { rg --files Scripts -g '*.sh' -g '*.env' -g '*.py' -g '*.mjs' -g '*.rb' -g 'Scripts/bin/*' | LC_ALL=C sort; } 2>"$TEST_LOG_DIR/syntax.log"
  )"; then
    while IFS= read -r script; do
      syntax_list+=("$script")
    done <<< "$syntax_inventory"
  else
    report_failure "Script syntax inventory" "$TEST_LOG_DIR/syntax.log" "$?"
  fi
fi
if (( syntax_skipped > 0 )); then
  printf 'Script syntax skipped %d path(s) outside its file patterns.\n' "$syntax_skipped" >&2
fi
python_syntax=()
for script in "${syntax_list[@]+"${syntax_list[@]}"}"; do
  case "$script" in
    *.py) python_syntax+=("$script") ;;
    *.rb) run_logged "Syntax: $script" "$TEST_LOG_DIR/syntax.log" ruby -c "$script" ;;
    *.mjs) run_logged "Syntax: $script" "$TEST_LOG_DIR/syntax.log" node --check "$script" ;;
    Scripts/bin/*) run_logged "Syntax: $script" "$TEST_LOG_DIR/syntax.log" sh -n "$script" ;;
    *) run_logged "Syntax: $script" "$TEST_LOG_DIR/syntax.log" bash -n "$script" ;;
  esac
done
# Compile without importing fixtures or writing bytecode; one interpreter for all files.
if (( ${#python_syntax[@]} > 0 )); then
  run_logged "Python syntax" "$TEST_LOG_DIR/syntax.log" python3 -c '
import pathlib, sys
for name in sys.argv[1:]:
    compile(pathlib.Path(name).read_bytes(), name, "exec")
' "${python_syntax[@]}"
fi
printf 'Script syntax passed (%ds).\n' "$((SECONDS - syntax_started))"

echo "=== Script regressions ==="
regressions_started=$SECONDS
# Start shell watchdog cases alongside Python modules instead of adding their
# real timeout waits to the end of the Python phase. All fixtures are isolated.
# macOS Bash treats an empty array as unset under nounset.
suites=("${shell_suites[@]+"${shell_suites[@]}"}" "${python_modules[@]+"${python_modules[@]}"}")
if [[ "$SYNTAX_ONLY" == true ]]; then
  echo 'Script regressions deferred to hosted CI.'
elif (( ${#suites[@]} == 0 )); then
  echo "(no regressions selected)"
else
  cpu_count="$(sysctl -n hw.ncpu 2>/dev/null || nproc 2>/dev/null || echo 4)"
  default_jobs=2
  [[ "$cpu_count" != 1 ]] || default_jobs=1
  [[ "${GITHUB_ACTIONS:-}" == true ]] && default_jobs="$cpu_count"
  suite_jobs="${TRINKET_SCRIPT_TEST_JOBS:-$default_jobs}"
  [[ "$suite_jobs" =~ ^[0-9]+$ ]] && (( suite_jobs >= 1 )) || suite_jobs=1
  if [[ "$suite_jobs" -gt ${#suites[@]} ]]; then suite_jobs=${#suites[@]}; fi
  # Start large suites first so a long one cannot begin last and extend the run.
  suite_schedule="$(for suite in "${suites[@]}"; do
    suite_file="$suite"
    [[ "$suite" == *.sh ]] || suite_file="Scripts/Tests/$suite.py"
    printf '%s\t%s\n' "$(wc -c <"$suite_file")" "$suite"
  done | sort -rn | cut -f2)"
  printf '%s\n' "$suite_schedule" | TRINKET_TEST_LOG_DIR="$TEST_LOG_DIR" xargs -P "$suite_jobs" -I{} bash -c '
    suite="$1"
    log="$TRINKET_TEST_LOG_DIR/${suite##*/}.log"
    started=$SECONDS
    case "$suite" in
      *.sh) command=(bash "$suite") ;;
      *) command=(python3 Scripts/script_test_execution.py "$suite") ;;
    esac
    status=0
    PYTHONPATH=Scripts/Tests "${command[@]}" >"$log" 2>&1 || status=$?
    printf "%s\n" "$status" >"$log.exit"
    printf "%s passed (%ds).\n" "${suite##*/}" "$((SECONDS - started))" >"$log.status"
  ' _ {} || true
  # Report every failed suite in selection order, including a worker that died
  # without recording its exit. The first failure owns the exit status.
  first_failure=0
  for suite in "${python_modules[@]+"${python_modules[@]}"}" "${shell_suites[@]+"${shell_suites[@]}"}"; do
    suite_log="$TEST_LOG_DIR/${suite##*/}.log"
    status=1
    if [[ -f "$suite_log.exit" ]]; then status="$(cat "$suite_log.exit")"; fi
    if [[ "$status" != 0 ]]; then
      describe_failure "Script regressions: $suite" "$suite_log" "$status"
      (( first_failure != 0 )) || first_failure="$status"
      continue
    fi
    cat "$suite_log.status"
  done
  (( first_failure == 0 )) || exit "$first_failure"
  printf 'Script regressions passed (%ds).\n' "$((SECONDS - regressions_started))"
fi

echo "=== Build input / cache-key path alignment ==="
run_logged "Build input / cache-key path alignment" "$TEST_LOG_DIR/cache-paths.log" ./Scripts/check-build-cache-paths.sh

if [[ "$SKIP_DOCS" != true ]]; then
  echo "=== Documentation links and inventory ==="
  run_logged "Documentation links and inventory" "$TEST_LOG_DIR/docs.log" python3 ./Scripts/check-docs.py
fi

echo "=== Script checks passed ==="
