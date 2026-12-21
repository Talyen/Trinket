#!/usr/bin/env bash

trinket_slot_owner_token() {
  # Assign in the owning shell: command substitution changes BASHPID on Bash 4+.
  printf -v "$1" '%s' "${BASHPID:-$$}:${BASH_SUBSHELL:-0}"
}

# trinket_lock_claim_file lives in lib/lock.sh next to the other file-lock
# primitives; run-env.sh sources lock.sh before this file.

trinket_slot_reap_dir() {
  local active_dir="$1"
  [[ -d "$active_dir" ]] || return 0
  local slot
  for slot in "$active_dir"/*.slot; do
    [[ -e "$slot" ]] || continue
    trinket_lock_reclaim_stale "$slot" || true
  done
}

trinket_sim_slot_reap() {
  trinket_slot_reap_dir "${TRINKET_SIM_ACTIVE_DIR:-$(trinket_run_env_simulator_state_root)/.active-sim}"
}

trinket_ui_slot_reap() {
  trinket_slot_reap_dir "${TRINKET_UI_ACTIVE_DIR:-$(trinket_run_env_simulator_state_root)/.active-ui}"
}

trinket_ui_slot_count() {
  local active_dir="${TRINKET_UI_ACTIVE_DIR:-$(trinket_run_env_simulator_state_root)/.active-ui}"
  local count=0
  local slot
  [[ -d "$active_dir" ]] || { printf '0'; return; }
  for slot in "$active_dir"/*.slot; do
    [[ -e "$slot" ]] || continue
    count=$((count + 1))
  done
  printf '%s' "$count"
}

trinket_release_owned_slot() {
  local path="$1"
  local owner="$2"
  local current_owner
  trinket_slot_owner_token current_owner
  if [[ -n "$path" && "$owner" == "$current_owner" && -e "$path" ]]; then
    local recorded_owner=""
    read -r recorded_owner _ < "$path" || return 1
    [[ "$recorded_owner" != "${owner%%:*}" ]] || rm -f "$path"
  fi
}

trinket_sim_slot_release() {
  trinket_release_owned_slot "${TRINKET_SIM_SLOT_PATH:-}" "${TRINKET_SIM_SLOT_OWNER_PID:-}"
  TRINKET_SIM_SLOT_PATH=""
  TRINKET_SIM_SLOT_OWNER_PID=""
}

trinket_ui_slot_release() {
  trinket_release_owned_slot "${TRINKET_UI_SLOT_PATH:-}" "${TRINKET_UI_SLOT_OWNER_PID:-}"
  TRINKET_UI_SLOT_PATH=""
  TRINKET_UI_SLOT_OWNER_PID=""
}

trinket_shared_sim_lease_release() {
  local current_owner
  trinket_slot_owner_token current_owner
  if [[ -n "${TRINKET_SHARED_SIM_SLOT_PATH:-}" && -e "${TRINKET_SHARED_SIM_SLOT_PATH}" \
    && "${TRINKET_SHARED_SIM_SLOT_OWNER_PID:-}" == "$current_owner" ]]; then
    local pid=""
    read -r pid _ < "${TRINKET_SHARED_SIM_SLOT_PATH}" 2>/dev/null || true
    if [[ "$pid" == "${BASHPID:-$$}" ]]; then
      rm -f "${TRINKET_SHARED_SIM_SLOT_PATH}"
    fi
  fi
  TRINKET_SHARED_SIM_SLOT_PATH=""
  TRINKET_SHARED_SIM_SLOT_OWNER_PID=""
}

trinket_bind_agent_slot() {
  local n="$1"
  local shared
  shared="$(trinket_run_env_shared_root)"
  TRINKET_AGENT_SLOT="$n"
  if [[ -z "${TRINKET_SIMULATOR_NAME:-}" ]]; then
    TRINKET_SIMULATOR_NAME="Trinket Agent $n"
  fi
  if [[ -z "${DERIVED_DATA_PATH:-}" ]]; then
    DERIVED_DATA_PATH="$shared/runs/agent-$n"
  fi
}

trinket_resource_scope() {
  local owner="$1" root="${TRINKET_REPO_ROOT:-}"
  [[ -n "$root" && -f "$root/Scripts/resource-lease.py" ]] || return 1
  python3 "$root/Scripts/resource-lease.py" "$owner" "$root" \
    "${DERIVED_DATA_PATH:-}" "${RESULTS_DIR:-}" "${TRINKET_PACKAGE_OUTPUT_ROOT:-}" "${TMPDIR:-}"
}

# Shared build consumers publish a lease under the same lifecycle lock used by
# retention. Nested shells get their own marker; no live owner is reclaimed.
trinket_build_lease_acquire() {
  local owner lock_owner token state lock path cleanup scope
  lock_owner="${BASHPID:-}"
  [[ -n "$lock_owner" ]] || lock_owner="$(exec /bin/sh -c 'echo "$PPID"')"
  trinket_slot_owner_token token
  owner="${token%%:*}"
  if [[ "${TRINKET_BUILD_LEASE_OWNER:-}" == "$token" && -f "${TRINKET_BUILD_LEASE_PATH:-}" ]]; then
    return 0
  fi
  state="${TRINKET_SIM_STATE_ROOT:?}/.active-build"
  lock="${TRINKET_SIM_STATE_ROOT:?}/.active-sim/.sim-lifecycle.lock"
  if [[ -L "$state" || -L "${TRINKET_SIM_STATE_ROOT:?}/.active-sim" ]]; then
    echo "Unsafe shared build lease path; preserving existing state." >&2
    return 1
  fi
  trinket_dir_lock_acquire "$lock" 10 || return 1
  if [[ -L "$state" ]]; then
    trinket_dir_lock_release "$lock" "$lock_owner"
    return 1
  fi
  mkdir -p "$state"
  path="$state/$owner-${RANDOM:-0}.slot"
  scope="$(trinket_resource_scope "$owner" 2>/dev/null || true)"
  if ! trinket_lock_claim_file "$path" "$owner build $scope"; then
    trinket_dir_lock_release "$lock" "$lock_owner"
    return 1
  fi
  trinket_dir_lock_release "$lock" "$lock_owner"
  TRINKET_BUILD_LEASE_PATH="$path"
  TRINKET_BUILD_LEASE_OWNER="$token"
  export TRINKET_BUILD_LEASE_PATH TRINKET_BUILD_LEASE_OWNER
  printf -v cleanup 'trinket_release_owned_slot %q %q' "$path" "$token"
  trinket_dir_lock_chain_trap "$cleanup"
}

trinket_single_simulator() {
  [[ "${GITHUB_ACTIONS:-}" != true && "${CI:-}" != true ]] &&
    [[ "$(git -C "$(trinket_run_env_repo_root)" config --local --bool trinket.singleSimulator 2>/dev/null)" == true ]]
}

trinket_sim_slot_acquire() {
  local active_dir="${TRINKET_SIM_ACTIVE_DIR:-$(trinket_run_env_simulator_state_root)/.active-sim}"
  local lock="$active_dir/.sim-lifecycle.lock" result=0 owner_pid="${BASHPID:-}"
  [[ -n "$owner_pid" ]] || owner_pid="$(exec /bin/sh -c 'echo "$PPID"')"
  mkdir -p "$active_dir"
  local single=false deadline=$((SECONDS + 120)) announced=false
  if trinket_single_simulator; then
    single=true
    TRINKET_MAX_AGENT_SIMS=1
  fi
  # Release the lifecycle lock while waiting so the current owner can finish
  # and the lifetime watcher can either retire the device or yield it to us.
  while true; do
    trinket_dir_lock_acquire "$lock" 10 || return 1
    result=0
    trinket_sim_slot_acquire_locked "$single" || result=$?
    trinket_dir_lock_release "$lock" "$owner_pid"
    if [[ "$result" != 75 ]]; then return "$result"; fi
    if (( SECONDS >= deadline )); then
      echo "Simulator still in use after 120 seconds. Retry after its owner finishes." >&2
      return 75
    fi
    if [[ "$announced" == false ]]; then
      echo "Waiting for the current Trinket simulator owner to finish..." >&2
      announced=true
    fi
    sleep 2
  done
}

trinket_sim_slot_acquire_locked() {
  local max="${TRINKET_MAX_AGENT_SIMS:-1}"
  local active_dir="${TRINKET_SIM_ACTIVE_DIR:-$(trinket_run_env_simulator_state_root)/.active-sim}"
  local n slot_path owner_pid owner_token scope
  owner_pid="${BASHPID:-$$}"
  trinket_slot_owner_token owner_token
  scope="$(trinket_resource_scope "$owner_pid" 2>/dev/null || true)"
  mkdir -p "$active_dir"
  trinket_sim_slot_reap

  if [[ -n "${TRINKET_AGENT_SLOT:-}" && -n "${TRINKET_SIM_SLOT_PATH:-}" && -e "${TRINKET_SIM_SLOT_PATH}" ]]; then
    trinket_bind_agent_slot "$TRINKET_AGENT_SLOT"
    return 0
  fi

  if [[ "${1:-}" == true ]]; then
    for slot_path in "$active_dir"/*.slot; do
      [[ ! -e "$slot_path" ]] || return 75
    done
  fi
  for (( n = 1; n <= max; n++ )); do
    slot_path="$active_dir/$n.slot"
    if [[ -e "$slot_path" ]]; then
      continue
    fi
    if trinket_lock_claim_file "$slot_path" "$owner_pid ${TRINKET_RUN_ID:-shared} $(date -u +%Y-%m-%dT%H:%M:%SZ) $scope"; then
      TRINKET_SIM_SLOT_PATH="$slot_path"
      TRINKET_SIM_SLOT_OWNER_PID="$owner_token"
      export TRINKET_SIM_SLOT_PATH
      export TRINKET_SIM_SLOT_OWNER_PID
      trinket_bind_agent_slot "$n"
      trinket_run_env_install_release_trap
      return 0
    fi
  done

  echo "Agent simulator slot pool full (0/$max free; TRINKET_MAX_AGENT_SIMS=$max)." >&2
  echo "Another agent or local isolated run is using a Trinket Agent simulator." >&2
  echo "Do not kill foreign xcodebuild/simctl processes." >&2
  echo "Options: retry after the active run finishes, or raise TRINKET_MAX_AGENT_SIMS only with measured headroom. Linked worktrees share this pool." >&2
  return 1
}

trinket_sim_slot_ensure() {
  [[ "${TRINKET_ISOLATE:-}" == "1" ]] || return 0
  if [[ -n "${TRINKET_AGENT_SLOT:-}" ]]; then
    trinket_bind_agent_slot "$TRINKET_AGENT_SLOT"
    return 0
  fi
  if [[ -n "${TRINKET_SIMULATOR_NAME:-}" && -n "${DERIVED_DATA_PATH:-}" ]]; then
    return 0
  fi
  trinket_sim_slot_acquire
}

trinket_shared_sim_lease_acquire() {
  local state="${TRINKET_SIM_STATE_ROOT:-$(trinket_run_env_simulator_state_root)}"
  local lock="$state/.active-sim/.sim-lifecycle.lock" owner="${BASHPID:-}" result=0
  [[ -n "$owner" ]] || owner="$(exec /bin/sh -c 'echo "$PPID"')"
  [[ ! -L "$state" && ! -L "$state/.active-sim" ]] || return 1
  trinket_dir_lock_acquire "$lock" 10 || return 1
  trinket_shared_sim_lease_acquire_locked || result=$?
  trinket_dir_lock_release "$lock" "$owner"
  return "$result"
}

trinket_shared_sim_lease_acquire_locked() {
  local active_dir="${TRINKET_SIM_ACTIVE_DIR:-$(trinket_run_env_simulator_state_root)/.active-sim}"
  local path="$active_dir/run.slot"
  local scope
  scope="$(trinket_resource_scope "${BASHPID:-$$}" 2>/dev/null || true)"
  mkdir -p "$active_dir"
  trinket_sim_slot_reap
  if trinket_single_simulator; then
    local agent_path
    for agent_path in "$active_dir"/[0-9]*.slot; do
      if [[ -e "$agent_path" ]]; then
        echo "Trinket Agent is using the simulator. Retry after the current session finishes." >&2
        return 1
      fi
    done
  fi
  if [[ -e "$path" ]]; then
    echo "Trinket Run is busy: shared simulator lease held by another run." >&2
    echo "Options: wait for the active run to finish, or use --isolate for an agent-slot run. Linked worktrees share this lease." >&2
    return 1
  fi
  if ! trinket_lock_claim_file "$path" "${BASHPID:-$$} ${TRINKET_RUN_ID:-shared} $(date -u +%Y-%m-%dT%H:%M:%SZ) $scope"; then
    echo "Trinket Run is busy: another run claimed the shared simulator lease." >&2
    echo "Options: wait for the active run to finish, or use --isolate for an agent-slot run. Linked worktrees share this lease." >&2
    return 1
  fi
  TRINKET_SHARED_SIM_SLOT_PATH="$path"
  trinket_slot_owner_token TRINKET_SHARED_SIM_SLOT_OWNER_PID
  export TRINKET_SHARED_SIM_SLOT_PATH TRINKET_SHARED_SIM_SLOT_OWNER_PID
  trinket_run_env_install_release_trap
}

trinket_ui_slot_acquire() {
  local state="${TRINKET_SIM_STATE_ROOT:-$(trinket_run_env_simulator_state_root)}"
  local lock="$state/.active-sim/.sim-lifecycle.lock" owner="${BASHPID:-}" result=0
  [[ -n "$owner" ]] || owner="$(exec /bin/sh -c 'echo "$PPID"')"
  [[ ! -L "$state" && ! -L "$state/.active-sim" ]] || return 1
  trinket_dir_lock_acquire "$lock" 10 || return 1
  trinket_ui_slot_acquire_locked || result=$?
  trinket_dir_lock_release "$lock" "$owner"
  return "$result"
}

trinket_ui_slot_acquire_locked() {
  local max="${TRINKET_MAX_CONCURRENT_UI:-2}"
  local active_dir="${TRINKET_UI_ACTIVE_DIR:-$(trinket_run_env_simulator_state_root)/.active-ui}"
  local slot_name count lock_path owner_pid owner_token scope
  owner_pid="${BASHPID:-$$}"
  trinket_slot_owner_token owner_token
  scope="$(trinket_resource_scope "$owner_pid" 2>/dev/null || true)"
  mkdir -p "$active_dir"
  trinket_ui_slot_reap

  lock_path="$active_dir/.acquire.lock"
  trinket_lock_reclaim_stale "$lock_path" || true
  if ! trinket_lock_claim_file "$lock_path" "$owner_pid ${TRINKET_RUN_ID:-shared}"; then
    echo "UI/smoke concurrency reservation is busy; retry after the peer finishes." >&2
    return 1
  fi

  count="$(trinket_ui_slot_count)"
  if (( count >= max )); then
    rm -f "$lock_path"
    echo "UI/smoke concurrency cap reached ($count/$max active)." >&2
    echo "Another agent or local run is using the simulator lane." >&2
    echo "Do not kill foreign xcodebuild/simctl processes." >&2
    echo "Options: retry after the active run finishes, or raise TRINKET_MAX_CONCURRENT_UI only with measured headroom. Linked worktrees share this cap." >&2
    return 1
  fi

  slot_name="${TRINKET_RUN_ID:-shared}-$owner_pid-${RANDOM:-0}-$(date -u +%Y%m%dT%H%M%SZ).slot"
  TRINKET_UI_SLOT_PATH="$active_dir/$slot_name"
  if ! printf '%s %s %s %s\n' "$owner_pid" "${TRINKET_RUN_ID:-shared}" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$scope" > "$TRINKET_UI_SLOT_PATH"; then
    rm -f "$lock_path"
    return 1
  fi
  export TRINKET_UI_SLOT_PATH
  TRINKET_UI_SLOT_OWNER_PID="$owner_token"
  export TRINKET_UI_SLOT_OWNER_PID
  rm -f "$lock_path"
  trinket_run_env_install_release_trap
}
