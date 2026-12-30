"""Expire disposable outputs and idle run caches; preserve shared and release state."""

from __future__ import annotations

from datetime import datetime, timezone
from contextlib import contextmanager, nullcontext
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

from internal.cli import legacy_runtime_owner, primary_worktree_root, write_json_atomic

OWNER = '.retention-owner.json'
KEEP = '.retention-keep'
LOCAL_RELEASE = '.DerivedData/local-release'
LOCAL_RELEASE_SECONDS = 3 * 86400
RESULT_NAMES = ('TestResults', 'PerformanceResults', 'Logs', 'HandoffResults',
                'DocumentationResults', 'ScriptTestResults', 'TestResults-artifact', 'GateResults-artifact', 'AgentEvaluationResults')
EXPERIMENTS = ('cpu-optimization-compile', 'BalanceSweepRefactor', 'LabyrinthFloorHostTests')


def retention_seconds() -> float:
    hours = float(os.environ.get('TRINKET_OUTPUT_MAX_AGE_HOURS', '24'))
    if not 0 < hours < float('inf'):
        raise ValueError('TRINKET_OUTPUT_MAX_AGE_HOURS must be finite and positive')
    return hours * 3600


def marker(path: Path, name: str) -> Path:
    return path / name if path.is_dir() else path.with_name(path.name + name)


def safe_path(path: Path, boundary: Path) -> bool:
    """Reject symlinks at every level, including a replaced output root."""
    path = Path(os.path.abspath(path))
    boundary = Path(os.path.abspath(boundary))
    resolved_boundary = boundary.resolve()
    if '..' in path.parts or not path.resolve().is_relative_to(resolved_boundary):
        return False
    return not any(parent.is_symlink() for parent in (path, *path.parents)
                   if parent.resolve().is_relative_to(resolved_boundary))


def run_cache_roots(root: Path, *, intermediates_only: bool = False, products: bool = False) -> list[Path]:
    parent = root / '.DerivedData/runs'
    paths = []
    if safe_path(parent, root) and parent.is_dir():
        # A tenant can also contain unique test results and investigation files.
        # Only these compiler-owned directories are disposable by construction.
        paths.extend(base / relative for base in parent.iterdir() if base.is_dir() and not base.is_symlink()
                     for relative in ('Build/Intermediates.noindex', 'Index.noindex', 'ModuleCache.noindex')
                     if safe_path(base / relative, root) and (base / relative).is_dir())
        # Package/host tenants share the agent slot and its allocation lock.
        for base in parent.iterdir():
            if base.is_symlink() or not base.is_dir() or not re.fullmatch(r'agent-[1-9][0-9]*', base.name):
                continue
            for pattern in ('packages/*/Build/Intermediates.noindex', 'host/*/out/Intermediates.noindex'):
                paths.extend(path for path in base.glob(pattern)
                             if safe_path(path, root) and path.is_dir())
            if products:
                for pattern in ('Build/Products', 'packages/*/Build/Products', 'host/*/out/Products'):
                    paths.extend(path for path in base.glob(pattern)
                                 if safe_path(path, root) and path.is_dir())
    # Current native checks use explicit host scratch paths. Legacy SwiftPM
    # outputs remain rebuildable (including BalanceSweepCLI); never expire sources.
    packages = root / 'Packages'
    if not intermediates_only and safe_path(packages, root) and packages.is_dir():
        paths.extend(p for p in packages.glob('*/.build')
                     if safe_path(p, root) and p.is_dir())
    # Unmanaged package checks keep one tenant per package beside the shared build.
    tenants = [path for path in sorted((root / '.DerivedData/packages').glob('*')) if path.is_dir()]
    for path in [root / '.DerivedData/Build/Intermediates.noindex', root / '.DerivedData/Device/Build/Intermediates.noindex',
                 *(tenant / 'Build/Intermediates.noindex' for tenant in tenants)]:
        if safe_path(path, root) and path.is_dir():
            paths.append(path)
    if products:
        for path in [*(root / '.DerivedData' / name for name in ('Build/Products', 'Device/Build/Products', 'LocalizationCI')),
                     *(tenant / 'Build/Products' for tenant in tenants)]:
            if safe_path(path, root) and path.is_dir():
                paths.append(path)
        hosted = root / '.DerivedData/HostedProducts'
        if safe_path(hosted, root) and hosted.is_dir():
            paths.extend(path for path in sorted(hosted.iterdir())
                         if safe_path(path, root) and path.is_dir())
    return paths


def local_release_cache_roots(root: Path) -> list[Path]:
    """Compiler output of the local release checks; results, logs and package sources stay."""
    base = root / LOCAL_RELEASE
    tenants = [base, *sorted((base / 'packages').glob('*'))]
    return [path for tenant in tenants for path in
            (tenant / name for name in ('Build/Intermediates.noindex', 'Build/Products', 'ModuleCache.noindex',
                                        'SDKExplicitPrecompiledModules'))
            if safe_path(path, root) and path.is_dir()]


def shared_build_path(path: Path, root: Path) -> bool:
    """Paths an unmanaged Xcode or package build may use without a lease."""
    derived = root / '.DerivedData'
    return (path in {derived / name / leaf for name in ('Build', 'Device/Build')
                     for leaf in ('Intermediates.noindex', 'Products')}
            or path.is_relative_to(derived / 'packages') or path.is_relative_to(root / LOCAL_RELEASE))


def run_cache_seconds() -> float:
    days = float(os.environ.get('TRINKET_RUN_MAX_AGE_DAYS', '1'))
    if not 0 < days < float('inf'):
        raise ValueError('TRINKET_RUN_MAX_AGE_DAYS must be finite and positive')
    return days * 86400


def output_roots(root: Path) -> list[Path]:
    derived = root / '.DerivedData'
    tenants = [derived, derived / 'Device']
    for parent in (derived / 'runs', derived / 'packages'):
        if safe_path(parent, root) and parent.is_dir():
            tenants.extend(p for p in parent.iterdir() if p.is_dir() and not p.is_symlink())
    roots = [tenant / name for tenant in tenants for name in RESULT_NAMES]
    roots += [root / 'BalanceSweepReports', root / 'PlaythroughReports', derived / 'testflight/commands']
    # Deployment receipts, signed archives, and symbols are operational state.
    # Only plain command logs in each release run are disposable.
    return roots


def managed_path(path: Path, root: Path) -> bool:
    if not safe_path(path, root):
        return False
    path, root = path.resolve(), root.resolve()
    # Keep controls still apply to a whole tenant even though cleanup only
    # retires its known compiler scratch, never the tenant itself.
    if path.parent == root / '.DerivedData/runs' and path.is_dir():
        return True
    if any(path == base for base in [*run_cache_roots(root, products=True), *local_release_cache_roots(root)]):
        return True
    release_log = path.suffix == '.log' and path.parent.parent == root / '.DerivedData/testflight'
    return release_log or any(path == base or path.is_relative_to(base) for base in output_roots(root))


def process_snapshot() -> dict[int, tuple[str, str]]:
    # Only this invocation and its direct owner are inspected. Other owners are
    # protected conservatively by PID liveness, and cache removal checks scoped
    # open files. Never enumerate unrelated host processes.
    # Simulator startup can temporarily stall process inspection on hosted Macs.
    # Retry that transient timeout once; malformed or unavailable inventories still fail closed.
    for timeout in (10, 30):
        try:
            result = subprocess.run(['ps', '-p', f'{os.getpid()},{os.getppid()}', '-o', 'pid=,lstart=,command='], capture_output=True,
                                    text=True, check=True, timeout=timeout)
            break
        except subprocess.TimeoutExpired:
            print(f"Output process inventory attempt {1 if timeout == 10 else 2}/2 timed out after {timeout}s", file=sys.stderr)
            if timeout == 30:
                raise
    processes = {}
    for line in result.stdout.splitlines():
        fields = line.split(None, 6)
        if not line.strip():
            continue
        if len(fields) != 7 or not fields[0].isdigit():
            raise ValueError('incomplete process snapshot; refusing cleanup')
        processes[int(fields[0])] = (' '.join(fields[1:6]), fields[6])
    if not processes:
        raise ValueError('empty process snapshot; refusing cleanup')
    return processes


def process_alive(pid: int) -> bool:
    if type(pid) is not int or pid <= 0:
        return True
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def protection(path: Path, root: Path, processes: dict[int, tuple[str, str]], *, scoped: bool = False) -> str:
    if not safe_path(path, root):
        return 'symlink or escaping path'
    original_path = str(path)
    path, root = path.resolve(), root.resolve()
    ancestors = [path, *[p for p in path.parents if p.is_relative_to(root)]]
    controls = [(marker(p, KEEP), marker(p, OWNER)) for p in ancestors]
    if path.is_dir():
        for base, dirs, files in os.walk(path, followlinks=False):
            if any((Path(base) / name).is_symlink() for name in files
                   if name.endswith((OWNER, KEEP))):
                return 'symlink retention control'
            # rmtree unlinks contained symlinks; neither walking nor deletion
            # follows them into source, caches, or another checkout.
            if any(name.endswith(KEEP) for name in files):
                return 'explicitly kept'
            controls.append((Path(base) / KEEP, Path(base) / OWNER))
            controls.extend((Path(base) / KEEP, Path(base) / name) for name in files if name.endswith(OWNER))
    for keep, owner in controls:
        if keep.is_symlink() or owner.is_symlink():
            return 'symlink retention control'
        if keep.exists():
            return 'explicitly kept'
        if owner.exists():
            try:
                identity = json.loads(owner.read_text())
                pid, started = identity['pid'], identity['started']
                if type(pid) is not int or pid <= 0 or not isinstance(started, str) or not started.strip():
                    return 'unknown owner'
                if ((pid in processes and processes[pid][0] == started)
                        or (pid not in processes and process_alive(pid))):
                    return f'active owner {pid}'
            except (OSError, ValueError, KeyError, TypeError):
                return 'unknown owner'
    # Preserve paths named by a known invoking owner; other processes are checked
    # through exact ownership/lease PIDs and path-scoped open-file queries.
    for pid, (_, command) in processes.items():
        relative = str(path.relative_to(root))
        if pid != os.getpid() and (original_path in command or str(path) in command or relative in command):
            return f'active process {pid}'
    # Existing tenant slots and directory locks remain authoritative; PID reuse
    # conservatively preserves output rather than reclaiming a foreign job.
    derived = root / '.DerivedData'
    runtime_output = (path.is_relative_to(derived)
                      or (path.name == '.build' and path.parent.parent == root / 'Packages')
                      or any(path.is_relative_to(root / name) for name in ('BalanceSweepReports', 'PlaythroughReports')))
    legacy_owner = legacy_runtime_owner(root, ('.active-sim', '.active-ui', '.active-build', '.simulator-cleanup.lock'))
    if legacy_owner is not None and runtime_output:
        return f'active or unknown legacy lease {legacy_owner}'
    slots = []
    lease_root = primary_worktree_root(root)
    lease_state = lease_root / '.DerivedData'
    if (lease_state / '.active-build').is_symlink():
        return 'unknown build lease state'
    for directory in (lease_state / '.active-sim', lease_state / '.active-ui', lease_state / '.active-build'):
        if directory.is_symlink():
            return 'unknown lease state'
        if safe_path(directory, lease_root) and directory.is_dir():
            for entry in directory.glob('*.slot'):
                if entry.is_symlink() or not entry.is_file():
                    return 'unknown lease state'
                slots.append((entry, True))
    for lock in (derived / '.performance.lock', derived / '.generate.lock', derived / 'testflight/.deploy.lock'):
        if lock.exists():
            slots.append((lock / 'pid', False))
    for slot, scope_allowed in slots:
        try:
            pid = int(slot.read_text().split()[0])
        except (OSError, ValueError, IndexError):
            return 'unknown lease or lock owner'
        if pid != os.getpid() and (pid in processes or process_alive(pid)) and runtime_output:
            if scoped and scope_allowed:
                try:
                    if 'scope-v1:' in slot.read_text():
                        from internal.resource_lease import overlaps, scope_for
                        scopes = scope_for(slot, pid, processes, lease_root)
                        if scopes is not None and not overlaps(path, scopes):
                            continue
                except (OSError, ImportError):
                    pass  # Incomplete upgrades and unreadable markers remain global.
            return f'active lease or lock {pid}'
    return ''


def metadata(path: Path) -> tuple[float, int]:
    """Newest data write and allocated bytes; never follow directory symlinks."""
    stat = path.lstat()
    newest, size = stat.st_mtime, stat.st_blocks * 512
    if path.is_dir():
        for base, dirs, files in os.walk(path, followlinks=False):
            for name in [*dirs, *files]:
                if name in {OWNER, KEEP}:
                    continue
                child = Path(base) / name
                try:
                    info = child.lstat()
                except FileNotFoundError:
                    continue
                newest = max(newest, info.st_mtime)
                size += info.st_blocks * 512
    return newest, size


def remove(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)
    for name in (OWNER, KEEP):
        path.with_name(path.name + name).unlink(missing_ok=True)


def unmanaged_build_active() -> bool:
    """Fail closed when an unmanaged Apple build/profile process may use shared paths."""
    for name in ('Xcode', 'xcodebuild', 'xcrun', 'swift', 'swift-frontend', 'xctrace', 'devicectl', 'lldb', 'debugserver'):
        try:
            result = subprocess.run(['/usr/bin/pgrep', '-x', name], capture_output=True, text=True, timeout=5)
        except (OSError, subprocess.SubprocessError):
            return True
        if result.returncode != 1 or result.stdout.strip() or result.stderr.strip():
            return True
    return False


def finish_retired_products(retired: Path) -> None:
    products = retired / 'Products'
    if products.exists() or products.is_symlink():
        remove(products)
    (retired / 'retired.json').unlink()
    retired.rmdir()


def remove_products(path: Path, root: Path) -> None:
    """Detach a build tree before slow deletion so an interruption cannot leave a partial tree."""
    parent = root / '.DerivedData/Retention/retired-products'
    if not safe_path(parent, root):
        raise ValueError('Unsafe retired-products directory')
    parent.mkdir(parents=True, exist_ok=True)
    retired = Path(tempfile.mkdtemp(prefix='product-', dir=parent))
    try:
        write_json_atomic(retired / 'retired.json', {'schema': 1, 'original': str(path.relative_to(root))})
        path.rename(retired / 'Products')
    except BaseException:
        if not (retired / 'Products').exists():
            shutil.rmtree(retired)
        raise
    finish_retired_products(retired)


def retired_product_paths(root: Path) -> list[Path]:
    parent = root / '.DerivedData/Retention/retired-products'
    if not safe_path(parent, root) or not parent.is_dir():
        return []
    paths = []
    for path in parent.glob('product-*'):
        marker = path / 'retired.json'
        try:
            if not safe_path(path, root) or marker.is_symlink():
                continue
            record = json.loads(marker.read_text())
            original = Path(record['original'])
            if (record['schema'] == 1
                    and not original.is_absolute() and '..' not in original.parts
                    and original.parts[:1] == ('.DerivedData',)
                    and original.name in ('Products', 'Intermediates.noindex', 'ModuleCache.noindex',
                                          'SDKExplicitPrecompiledModules')):
                paths.append(path)
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return paths


def timestamp(value: object, fallback: float) -> float:
    try:
        when = datetime.fromisoformat(value) if isinstance(value, str) else None
        return when.timestamp() if when and when.tzinfo else fallback
    except ValueError:
        return fallback


def timing_lines(lines: list[str], modified: float, now: float) -> list[str]:
    retained = []
    cutoff = now - retention_seconds()
    for line in lines:
        try:
            entry = json.loads(line)
            if not isinstance(entry, dict):
                continue
            if 'recorded_at' in entry and not isinstance(entry['recorded_at'], str):
                continue
            recorded = timestamp(entry.get('recorded_at'), modified)
            if recorded <= cutoff:
                continue
            # Date legacy entries once before a newer append refreshes file mtime.
            entry['recorded_at'] = datetime.fromtimestamp(recorded, timezone.utc).isoformat()
            retained.append(json.dumps(entry, separators=(',', ':')))
        except (ValueError, TypeError):
            continue
    return retained


def is_kept(path: Path) -> bool:
    return marker(path, KEEP).exists() or any((parent / KEEP).exists() for parent in path.parents)


def read_timing(path: Path) -> list[str]:
    if not path.exists():
        return []
    with path.open() as stream:
        fcntl.flock(stream, fcntl.LOCK_SH)
        lines = stream.read().splitlines()
        return lines if is_kept(path) else timing_lines(lines, os.fstat(stream.fileno()).st_mtime, time.time())


def update_timing(path: Path, *, entry: dict | None = None, maximum: int | None = None,
                  apply: bool = True, now: float | None = None) -> int:
    now = time.time() if now is None else now
    if not path.exists() and entry is None:
        return 0
    if entry is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a+' if apply else 'r') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX if apply else fcntl.LOCK_SH)
        stream.seek(0)
        previous = stream.read().splitlines()
        kept = previous if is_kept(path) else timing_lines(previous, os.fstat(stream.fileno()).st_mtime, now)
        removed = len(previous) - len(kept)
        if entry is not None:
            kept.append(json.dumps(entry, separators=(',', ':')))
        if maximum is not None:
            kept = kept[-maximum:]
        if apply:
            stream.seek(0)
            stream.truncate()
            stream.write('\n'.join(kept) + ('\n' if kept else ''))
        return removed


def begin(path: Path, root: Path, pid: int) -> None:
    if not managed_path(path, root):
        raise ValueError('owner markers require a known repository output path')
    processes = process_snapshot()
    if pid not in processes:
        raise ValueError('output owner is not running')
    owner = marker(path, OWNER)
    if owner.is_symlink():
        raise ValueError('output already has an unknown owner')
    if owner.exists():
        try:
            identity = json.loads(owner.read_text())
            owner_pid, started = identity['pid'], identity['started']
        except (OSError, ValueError, KeyError, TypeError):
            raise ValueError('output already has an unknown owner') from None
        if type(owner_pid) is not int or owner_pid <= 0 or not isinstance(started, str) or not started.strip():
            raise ValueError('output already has an unknown owner')
        if ((owner_pid in processes and processes[owner_pid][0] == started)
                or (owner_pid not in processes and process_alive(owner_pid))):
            raise ValueError('output already has a live owner')
    write_json_atomic(owner, {'pid': pid, 'started': processes[pid][0]})


def finish(path: Path, root: Path, pid: int, status: int, *, comparison: bool = False) -> None:
    if not managed_path(path, root):
        raise ValueError('finish requires a known repository output path')
    owner = marker(path, OWNER)
    processes = dict(process_snapshot())
    identity = json.loads(owner.read_text())
    if identity != {'pid': pid, 'started': processes.get(pid, ('', ''))[0]}:
        raise ValueError('output belongs to another invocation')
    began = owner.stat().st_mtime
    owner.unlink()
    if path in output_roots(root) and path.name == 'TestResults':
        from internal.diagnostic_retention import seal_completed_results
        seal_completed_results(path, began)
    processes.pop(pid, None)
    if status == 0 and not comparison and path not in output_roots(root) and not protection(path, root, processes):
        remove(path)


@contextmanager
def lifecycle_guard(root: Path, *, apply: bool):
    """Serialize destructive retention with every managed lease acquisition."""
    if not apply:
        yield True
        return
    lease_root = primary_worktree_root(root)
    lock = lease_root / '.DerivedData/.active-sim/.sim-lifecycle.lock'
    if not safe_path(lock, lease_root):
        yield False
        return
    lock.parent.mkdir(parents=True, exist_ok=True)
    try:
        lock.mkdir()
    except FileExistsError:
        yield False
        return
    try:
        (lock / 'pid').write_text(str(os.getpid()) + '\n')
        yield True
    finally:
        (lock / 'pid').unlink(missing_ok=True)
        lock.rmdir()


def expire_run_caches(root: Path, *, apply: bool, now: float, processes: dict,
                      verbose: bool, max_age: float, intermediates_only: bool = False,
                      products: bool = False,
                      decisions: list | None = None) -> tuple[int, int]:
    paths = run_cache_roots(root, intermediates_only=intermediates_only, products=products)
    if products:
        paths.extend(retired_product_paths(root))
    # Release checks resume across days, so their cache gets a longer idle window.
    release = local_release_cache_roots(root) if products else []
    if not paths and not release:
        return 0, 0
    def expire():
        totals = [expire_paths(group, root, apply=apply, now=now, processes=processes, verbose=verbose,
                               max_age=age, check_open=True, decisions=decisions, scoped=True)
                  for group, age in ((paths, max_age), (release, max(max_age, LOCAL_RELEASE_SECONDS)))]
        return sum(count for count, _ in totals), sum(size for _, size in totals)
    with lifecycle_guard(root, apply=apply) as admitted:
        if admitted:
            return expire()
        if verbose:
            print('SKIP run cache expiry: simulator slot allocation is busy')
        return 0, 0


def prepare_cleanup_receipt(path: Path, root: Path) -> None:
    # Validate/create the receipt destination before any cache mutation.
    absolute = Path(os.path.abspath(path))
    if path.is_symlink() or (absolute.is_relative_to(Path(os.path.abspath(root))) and not safe_path(path, root)):
        raise ValueError('Unsafe cleanup receipt destination')
    if is_kept(path):
        raise ValueError('Cleanup receipt is pinned; existing data preserved')
    if path.exists():
        previous = json.loads(path.read_text())
        if not isinstance(previous, dict) or previous.get('schema') != 1 or previous.get('policy') not in {
                'idle-compiler-intermediates-only', 'idle-compiler-and-products',
                'one-verified-release-duplicate', 'all-verified-release-duplicates'}:
            raise ValueError('Unknown cleanup receipt destination; existing data preserved')
    path.parent.mkdir(parents=True, exist_ok=True)


def cleanup(root: Path, *, apply: bool, experiments: bool = False,
            now: float | None = None, receipts_dir: Path | None = None, verbose: bool = True,
            intermediates_only: bool = False, products: bool = False, receipt: Path | None = None) -> tuple[int, int]:
    now = time.time() if now is None else now
    emit = print if verbose else lambda *args: None
    if receipt:
        prepare_cleanup_receipt(receipt, root)
    processes = process_snapshot()
    cache_age = run_cache_seconds()
    decisions = []
    # Shared Xcode/host caches, arbitrary legacy folders and TestFlight are excluded.
    e, f = expire_run_caches(root, apply=apply, now=now, processes=processes,
                             verbose=verbose, max_age=cache_age,
                             intermediates_only=intermediates_only, products=products, decisions=decisions)
    if intermediates_only:
        if receipt:
            write_json_atomic(receipt, {'schema': 1, 'root': str(root), 'dry_run': not apply,
                              'policy': 'idle-compiler-and-products' if products else 'idle-compiler-intermediates-only', 'decisions': decisions,
                              'removed_or_eligible_allocated_bytes': f,
                              'note': 'Reported allocation may share APFS extents; unique evidence preserved.'})
        emit(f'{"Removed" if apply else "Eligible"}: {e} compiler or product roots, {f} allocated bytes.')
        return e, f
    paths = []
    for base in output_roots(root):
        if safe_path(base, root) and base.is_dir():
            paths.extend(disposable_entries(base))
        elif base.is_symlink():
            emit(f'SKIP {base}: symlink')
    releases = root / '.DerivedData/testflight'
    if safe_path(releases, root) and releases.is_dir():
        for run in releases.iterdir():
            if safe_path(run, root) and run.is_dir() and run.name != 'commands':
                paths.extend(run.glob('*.log'))
    lifetime = root / '.DerivedData/.active-sim'
    if safe_path(lifetime, root) and lifetime.is_dir():
        paths.extend(lifetime.glob('*.lifetime.log'))
    if experiments:
        paths.extend(root / '.DerivedData' / name for name in EXPERIMENTS)
    temporary = receipts_dir or Path(tempfile.gettempdir())
    for path in temporary.glob('trinket-agent-*.json'):
        if not safe_path(path, temporary):
            continue
        try:
            if json.loads(path.read_text()).get('root') == str(root.resolve()):
                paths.append(path)
        except (OSError, ValueError, AttributeError):
            continue
    inside = [p for p in paths if p.is_relative_to(root)]
    outside = [p for p in paths if not p.is_relative_to(root)]
    immediate = {root / '.DerivedData' / name for name in EXPERIMENTS} if experiments else set()
    a, b = expire_paths(inside, root, apply=apply, now=now, processes=processes,
                        verbose=verbose, immediate=immediate, scoped=True, guard_each=True)
    c, d = expire_paths(outside, temporary, apply=apply, now=now, processes=processes, verbose=verbose)
    emit(f'{"Removed" if apply else "Eligible"}: {a + c + e} outputs, {b + d + f} allocated bytes ({(b + d + f) / 1024**3:.2f} GiB).')
    return a + c + e, b + d + f


def expire_paths(paths: list[Path], boundary: Path, *, apply: bool, now: float | None = None,
                 processes: dict[int, tuple[str, str]] | None = None, verbose: bool = True,
                 immediate: set[Path] | None = None, max_age: float | None = None,
                 check_open: bool = False, decisions: list | None = None, scoped: bool = False,
                 guard_each: bool = False) -> tuple[int, int]:
    now = time.time() if now is None else now
    processes = process_snapshot() if processes is None else processes
    emit = print if verbose else lambda *args: None
    immediate = immediate or set()
    max_age = retention_seconds() if max_age is None else max_age
    count = total = 0
    for path in sorted(set(paths)):
        if not path.exists() and not path.is_symlink():
            continue
        reason = protection(path, boundary, processes, scoped=scoped)
        if reason:
            emit(f'SKIP {path}: {reason}')
            continue
        if path.name in {'timing-log.jsonl', 'phase-timing.jsonl'}:
            guard = lifecycle_guard(boundary, apply=True) if apply and guard_each else nullcontext(True)
            with guard as admitted:
                if not admitted or (apply and protection(path, boundary, process_snapshot(), scoped=scoped)):
                    emit(f'SKIP {path}: lease changed or lifecycle is busy')
                    continue
                removed = update_timing(path, apply=apply, now=now)
            if removed:
                emit(f'{"PRUNE" if apply else "WOULD PRUNE"} {path}: {removed} expired timing entries')
            continue
        try:
            modified, size = metadata(path)
        except FileNotFoundError:
            continue
        if path not in immediate and modified > now - max_age:
            continue
        shared = shared_build_path(path, boundary)
        if shared and unmanaged_build_active():
            emit(f'SKIP {path}: an unmanaged build or Xcode may be active')
            continue
        # Recheck before mutation: new keep controls or owners invalidate a candidate.
        if apply:
            reason = protection(path, boundary, process_snapshot(), scoped=scoped)
            if reason:
                emit(f'SKIP {path}: {reason}')
                continue
        opened = subprocess.run(['lsof', '-n', '-P', *(['+D', str(path)] if path.is_dir() else ['--', str(path)])],
                                capture_output=True, text=True, timeout=30)
        if opened.returncode != 1 or opened.stdout.strip() or opened.stderr.strip():
            emit(f'SKIP {path}: open files or unavailable open-file inventory')
            continue
        if apply:
            guard = lifecycle_guard(boundary, apply=True) if guard_each else nullcontext(True)
            with guard as admitted:
                if (not admitted or not path.exists()
                        or protection(path, boundary, process_snapshot(), scoped=scoped)
                        or (path not in immediate and metadata(path)[0] > now - max_age)
                        or (shared and unmanaged_build_active())):
                    continue
                reopened = subprocess.run(['lsof', '-n', '-P', '+D', str(path)],
                                          capture_output=True, text=True, timeout=30) if path.is_dir() else subprocess.run(
                                              ['lsof', '-n', '-P', '--', str(path)], capture_output=True, text=True, timeout=30)
                if reopened.returncode != 1 or reopened.stdout.strip() or reopened.stderr.strip():
                    continue
                if shared or (path.name == 'Products' and path.is_relative_to(boundary / '.DerivedData/runs')):
                    remove_products(path, boundary)
                elif path.parent == boundary / '.DerivedData/Retention/retired-products':
                    finish_retired_products(path)
                else:
                    remove(path)
        if decisions is not None:
            if path.parent == boundary / '.DerivedData/HostedProducts':
                purpose = 'Rebuildable hosted CI build products'
            elif path == boundary / '.DerivedData/LocalizationCI':
                purpose = 'Rebuildable localization CI scratch'
            elif path.name == 'Products':
                purpose = 'Rebuildable agent products'
            else:
                purpose = 'Compiler intermediates; products, logs, releases and package sources excluded'
            decisions.append({'path': str(path), 'allocated_bytes': size, 'newest_write': modified,
                              'action': 'removed' if apply else 'eligible',
                              'recovery': 'Regenerate with repository build/test entrypoints and retained Git inputs',
                              'purpose': purpose})
        count += 1
        total += size
        emit(f'{"REMOVE" if apply else "WOULD REMOVE"} {path}: {size} allocated bytes')
    return count, total


def disposable_entries(base: Path) -> list[Path]:
    paths = []
    for path in base.iterdir():
        if path.name.startswith('.') or path.name.endswith((OWNER, KEEP)):
            continue
        if path.name == 'raw' and path.is_dir() and not path.is_symlink():
            paths.extend(path.iterdir())
        else:
            paths.append(path)
    return paths


def expire_results(base: Path) -> tuple[int, int]:
    """Explicit TestResults callers may live outside the checkout (CI/fixtures)."""
    from internal.cli import ROOT
    if base.name != 'TestResults' or not safe_path(base, base) or not base.is_dir():
        raise ValueError('expiry requires an explicit nonsymlink TestResults directory')
    boundary = ROOT if base.is_relative_to(ROOT) else base
    from internal.diagnostic_retention import expire, result_records
    expire(result_records(base), boundary, apply=True)
    decisions = []
    result = expire_paths(disposable_entries(base), boundary, apply=False, decisions=decisions)
    for item in decisions:
        item.update(action='review-only', purpose='Historical diagnostic output',
                    recovery='Not verified restorable; explicit exact-batch approval required')
    write_json_atomic(base / '.retention-review.json', {'schema': 1, 'kind': 'trinket-evidence-review',
                      'permanent_deletion_approved': False, 'candidates': decisions[:64],
                      'more_candidates': len(decisions) > 64, 'reclaimed_bytes': 0})
    return result


def expire_managed_results(root: Path, *, apply: bool = False) -> list[dict]:
    from internal.diagnostic_retention import expire, result_records
    records = []
    for base in output_roots(root):
        if base.name == 'TestResults' and safe_path(base, root) and base.is_dir():
            records.extend(result_records(base))
    return expire(records, root, apply=apply)
