#!/usr/bin/env bash

xcode_runner_wall_timeout_seconds() {
  local wall="${TRINKET_XCODE_WALL_TIMEOUT_SECONDS:-1200}"
  if [[ "${TRINKET_CI_DEADLINE_EPOCH:-}" =~ ^[0-9]+$ ]]; then
    local available=$((TRINKET_CI_DEADLINE_EPOCH - $(date +%s) - 30))
    (( available > 0 )) || available=1
    if [[ ! "$wall" =~ ^[0-9]+$ ]] || (( wall == 0 || wall > available )); then wall=$available; fi
  fi
  printf '%s' "$wall"
}

xcode_runner_idle_timeout_seconds() {
  printf '%s' "${TRINKET_XCODE_IDLE_TIMEOUT_SECONDS:-45}"
}

xcode_runner_watchdog_enabled() {
  local wall idle
  wall="$(xcode_runner_wall_timeout_seconds)"
  idle="$(xcode_runner_idle_timeout_seconds)"
  [[ "$wall" =~ ^[0-9]+$ ]] || wall=0
  [[ "$idle" =~ ^[0-9]+$ ]] || idle=0
  (( wall > 0 || idle > 0 ))
}

xcode_runner_log_byte_size() {
  local log_file="$1"
  if [[ -f "$log_file" ]]; then
    wc -c <"$log_file" | tr -d '[:space:]'
  else
    printf '0'
  fi
}

xcode_runner_scan_progress_marker_from() {
  local log_file="$1"
  local offset="$2"
  [[ -f "$log_file" ]] || return 1
  # XCTest and Swift Testing summaries precede result-bundle finalization.
  # Only the full xcodebuild action can start the post-completion idle cutoff.
  if (( offset > 256 )); then offset=$((offset - 256)); else offset=0; fi
  tail -c +"$((offset + 1))" "$log_file" 2>/dev/null | awk '
    /^\*\* (TEST|BUILD) (SUCCEEDED|FAILED) \*\*/ { state = "terminal" }
    /◇ Test run started|Test Suite \047(Selected tests|All tests)\047 started/ { state = "active" }
    END { if (state != "") print state; else exit 1 }
  '
}

xcode_runner_infer_exit_from_log() {
  local log_file="$1"
  [[ -f "$log_file" ]] || {
    printf '124'
    return
  }
  if grep -Eq "\\*\\* (TEST|BUILD) FAILED \\*\\*|✘ (Test|Suite) .* (failed|recorded an issue)|Test (Case|Suite) .* failed|error:.*(XCTAssert|Expectation failed)|Restarting after unexpected exit" "$log_file"; then
    printf '65'
    return
  fi
  # Suite and Swift Testing summaries can precede unfinished later test runs.
  # Only xcodebuild's full-action marker proves success after killing it.
  if grep -Eq "\\*\\* (TEST|BUILD) SUCCEEDED \\*\\*" "$log_file"; then
    printf '0'
    return
  fi
  printf '124'
}

xcode_runner_kill_tree_impl() {
  local pid="$1"
  local signal="$2"
  local child
  [[ -n "$pid" ]] || return 0
  for child in $(pgrep -P "$pid" 2>/dev/null || true); do
    xcode_runner_kill_tree_impl "$child" "$signal"
  done
  kill "-$signal" "$pid" 2>/dev/null || true
}

xcode_runner_kill_tree() {
  xcode_runner_kill_tree_impl "$1" TERM
}

xcode_runner_force_kill_tree() {
  xcode_runner_kill_tree_impl "$1" KILL
}

xcode_runner_execute_verbose() (
  local log_file="$1" working_directory="$2"
  shift 2
  [[ -z "$working_directory" ]] || cd "$working_directory" || exit 127
  # Preserve the compiler status independently of tee and the formatter.
  set +e
  if command -v xcbeautify >/dev/null 2>&1; then
    "$@" 2>&1 | tee "$log_file" | xcbeautify
    exit "${PIPESTATUS[0]}"
  else
    "$@" 2>&1 | tee "$log_file"
    exit "${PIPESTATUS[0]}"
  fi
)

xcode_runner_execute_watched() {
  local log_file="$1"
  local working_directory="${2:-}"
  shift 2
  local wall idle
  local cmd_pid=0
  local started_at last_growth last_size size
  local saw_terminal=false
  local ui_stall="${TRINKET_DEPLOY_UI_STALL_SECONDS:-180}"
  local kill_reason=""
  local wait_status=0
  local inferred=124
  local progress_marker=""

  XCODE_RUNNER_COMPLETION_SOURCE="process-exit"
  export XCODE_RUNNER_COMPLETION_SOURCE

  wall="$(xcode_runner_wall_timeout_seconds)"
  idle="$(xcode_runner_idle_timeout_seconds)"
  [[ "$wall" =~ ^[0-9]+$ ]] || wall=0
  [[ "$idle" =~ ^[0-9]+$ ]] || idle=0

  mkdir -p "$(dirname "$log_file")"
  : >"$log_file"

  if [[ "${XCODE_RUNNER_STREAM_OUTPUT:-false}" == true ]]; then
    xcode_runner_execute_verbose "$log_file" "$working_directory" "$@" &
    cmd_pid=$!
  elif [[ -n "$working_directory" ]]; then
    (
      cd "$working_directory" || exit 127
      exec "$@"
    ) >>"$log_file" 2>&1 &
    cmd_pid=$!
  else
    "$@" >>"$log_file" 2>&1 &
    cmd_pid=$!
  fi

  started_at=$SECONDS
  last_growth=$SECONDS
  last_size="$(xcode_runner_log_byte_size "$log_file")"
  local scanned_offset=0 last_sample=$started_at

  # Notice short commands promptly, then settle into one check per second.
  local tick=0.1
  while kill -0 "$cmd_pid" 2>/dev/null; do
    sleep "$tick"
    (( SECONDS - started_at < 2 )) || tick=1
    if (( wall > 0 && SECONDS - started_at >= wall )); then
      kill_reason="wall-clock ${wall}s"
      break
    fi
    # Do not fork a pipeline per second just to parse compiler output.
    # Check the wall deadline every tick, and sample only when idle matters.
    if (( idle == 0 || (idle >= 10 && SECONDS - last_sample < 5) )); then continue; fi
    last_sample=$SECONDS
    size="$(xcode_runner_log_byte_size "$log_file")"
    if (( size > last_size )); then
      last_size=$size
      last_growth=$SECONDS
    fi
    if (( size < scanned_offset )); then
      scanned_offset=0
      saw_terminal=false
    fi
    if (( size > scanned_offset )); then
      progress_marker="$(xcode_runner_scan_progress_marker_from "$log_file" "$scanned_offset" || true)"
      case "$progress_marker" in
        terminal) saw_terminal=true ;;
        active) saw_terminal=false ;;
      esac
    fi
    scanned_offset=$size
    # A release XCTest can hang mid-tap, long before the finalization watchdog.
    # Require a frozen XCTest idle wait, never just a quiet compiler or boot.
    if [[ -n "${TRINKET_DEPLOY_EXPECTED_CASES:-}" && "$ui_stall" =~ ^[1-9][0-9]*$ ]] &&
       (( SECONDS - last_growth >= ui_stall )) &&
       tail -n 1 "$log_file" | grep -Eq 'Wait for .* to idle[[:space:]]*$'; then
      kill_reason="release XCTest stuck waiting for idle ${ui_stall}s"
      break
    fi
    if [[ "$saw_terminal" == "true" ]] && (( idle > 0 && SECONDS - last_growth >= idle )); then
      kill_reason="idle log ${idle}s after terminal marker"
      break
    fi
  done

  if [[ -n "$kill_reason" ]]; then
    echo "xcode-runner: killing hung command ($kill_reason); log: $log_file" >&2
    xcode_runner_kill_tree "$cmd_pid"
    sleep 2
    if kill -0 "$cmd_pid" 2>/dev/null; then
      xcode_runner_force_kill_tree "$cmd_pid"
    fi
    wait "$cmd_pid" 2>/dev/null || true
    if [[ "$kill_reason" != "release XCTest stuck"* ]]; then
      inferred="$(xcode_runner_infer_exit_from_log "$log_file")"
    fi
    if [[ "$inferred" -eq 124 ]]; then
      echo "xcode-runner: no TEST/BUILD result in log; treating as timeout (exit 124)." >&2
      XCODE_RUNNER_COMPLETION_SOURCE="watchdog-timeout"
      export XCODE_RUNNER_COMPLETION_SOURCE
    else
      echo "xcode-runner: inferred exit $inferred from log after hang kill." >&2
      XCODE_RUNNER_COMPLETION_SOURCE="watchdog-log-inference"
      export XCODE_RUNNER_COMPLETION_SOURCE
    fi
    return "$inferred"
  fi

  wait_status=0
  wait "$cmd_pid" || wait_status=$?
  return "$wait_status"
}
