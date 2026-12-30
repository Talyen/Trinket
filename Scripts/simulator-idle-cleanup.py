#!/usr/bin/env python3
"""Opt-in, conservative idle shutdown for human simulator play and its device UI."""

import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import plistlib
import re
import subprocess
import time

from internal.cli import ROOT, legacy_runtime_owner, primary_worktree_root, write_json_atomic
from internal.output_retention import safe_path

LABEL = 'com.trinket.simulator-idle'
UI_EXECUTABLE = re.compile(r'^(.+/(DeviceHub|Simulator)\.app/Contents/MacOS/\2)(?:\s|$)')
UI_IDS = ('com.apple.dt.Devices', 'com.apple.iphonesimulator')
FRONT_IDS = (*UI_IDS, 'com.apple.dt.Xcode')
STATE = Path.home() / '.local/state/trinket-simulator-idle'
# Work on a device itself. Compiling is not use: another project's build says nothing about a simulator left on.
DEVICE_USE = re.compile(r'(?:^|/)(?:xctest|simctl|devicectl|lldb|debugserver|XCPreviewAgent|[^/\s]*Tests-Runner)(?:\s|$)')
BUSY = re.compile(r'(?:^|/)(?:xcodebuild|xctest|simctl|devicectl|swift-frontend|[^/\s]*Tests-Runner)(?:\s|$)')


def command(*args):
    return subprocess.check_output(list(args), text=True, timeout=45).strip()


def foreground():
    value = command('/usr/bin/osascript', '-l', 'JavaScript', '-e',
                    'ObjC.import("AppKit"); ObjC.unwrap($.NSWorkspace.sharedWorkspace.frontmostApplication.bundleIdentifier)')
    if not value or value == 'undefined':
        raise ValueError('Foreground application unavailable; preserve play')
    return value


def input_idle():
    output = command('/usr/sbin/ioreg', '-c', 'IOHIDSystem', '-r', '-d', '1')
    match = re.search(r'"HIDIdleTime"\s*=\s*(\d+)', output)
    if not match:
        raise ValueError('Input activity unavailable; preserve play')
    return int(match[1]) / 1_000_000_000


def ui_processes(processes):
    return {pid: identity for pid, identity in processes.items()
            if UI_EXECUTABLE.match(identity[1])}


def process_snapshot():
    # Retention only checks its caller. Idle detection needs guest and tooling
    # lifetimes, but never needs unrelated process arguments.
    output = command('/usr/bin/env', 'LC_ALL=C', '/bin/ps', '-axo', 'pid=,lstart=,comm=')
    result = {}
    for line in output.splitlines():
        fields = line.split(None, 6)
        if len(fields) != 7 or not fields[0].isdigit():
            raise ValueError('Unknown process identity; preserve simulators')
        executable = fields[6]
        if (UI_EXECUTABLE.match(executable) or BUSY.search(executable) or 'XCPreviewAgent' in executable
                or Path(executable).name in ('launchd_sim', 'lldb', 'debugserver')):
            result[int(fields[0])] = (' '.join(fields[1:6]), executable)
    if not output:
        raise ValueError('Process inventory unavailable')
    return result


def observe(root, ignored_slot=None, *, agent_slot=None):
    processes = process_snapshot()
    ui = ui_processes(processes)
    guests = {pid: identity for pid, identity in processes.items() if Path(identity[1]).name == 'launchd_sim'}
    session = [[pid, value[0]] for pid, value in sorted({**ui, **guests}.items())]
    reason = ''
    if any(BUSY.search(value[1]) or 'XCPreviewAgent' in value[1]
           or Path(value[1]).name in ('lldb', 'debugserver') for value in processes.values()):
        reason = 'build, test, or device command active'
    if legacy_runtime_owner(root, ('.active-sim', '.active-ui', '.simulator-cleanup.lock')) is not None:
        reason = 'legacy simulator ownership preserved'
    if (root / '.DerivedData/.simulator-cleanup.lock').exists():
        reason = 'simulator hygiene in progress'
    for directory in (root / '.DerivedData/.active-sim', root / '.DerivedData/.active-ui'):
        for path in [*directory.glob('*.slot'), *directory.glob('*.lifetime.json')]:
            if agent_slot and directory.name == '.active-ui' and str(path) == os.environ.get('TRINKET_UI_SLOT_PATH'):
                continue
            if path not in (ignored_slot, agent_slot):
                reason = 'simulator or inspection reservation preserved'
    front = foreground() in FRONT_IDS
    if front:
        reason = 'device UI or Xcode in foreground'
    used = front or any(DEVICE_USE.search(value[1]) for value in processes.values())
    return {'session': session, 'ui': ui, 'guests': guests, 'reason': reason, 'used': used, 'input_idle': input_idle()}


def last_used(previous, current, now):
    """When a simulator was last in front, driven by a tool or newly opened. Typing in other apps does not count."""
    recorded = previous.get('last_active', now)
    if current['used'] or not isinstance(recorded, (int, float)) or not 0 <= recorded <= now:
        return now
    known = previous.get('session') or []
    return recorded if all(item in known for item in current['session']) else now


def unused_seconds(snapshot):
    """Use the once-a-minute record when it is live. Without one, only an idle Mac shows that nobody is playing."""
    try:
        record = json.loads((STATE / 'status.json').read_text())
        if 0 <= time.time() - record['checked_at'] <= 180:
            now = time.time()
            return now - last_used(record, snapshot, now)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return snapshot['input_idle']


def devices():
    value = json.loads(command('/usr/bin/xcrun', 'simctl', 'list', 'devices', '-j'))
    if not isinstance(value.get('devices'), dict):
        raise ValueError('Simulator inventory unavailable')
    if not all(isinstance(group, list) for group in value['devices'].values()):
        raise ValueError('Invalid simulator inventory')
    result = [device for group in value['devices'].values() for device in group]
    for device in result:
        if not isinstance(device, dict) or not all(isinstance(device.get(key), str) and device[key] for key in ('name', 'udid', 'state')):
            raise ValueError('Incomplete simulator identity; preserve devices')
    return result


@contextmanager
def reserve(root):
    """Exclude both agent allocation and the independently claimed human run slot."""
    directory = root / '.DerivedData/.active-sim'
    if not safe_path(directory, root):
        raise ValueError('Unsafe simulator reservation directory')
    directory.mkdir(parents=True, exist_ok=True)
    lock = directory / '.sim-lifecycle.lock'
    slot = directory / 'run.slot'
    owned_lock = owned_slot = False
    marker = f'{os.getpid()} idle-cleanup\n'
    try:
        try:
            lock.mkdir()
            owned_lock = True
            (lock / 'pid').write_text(str(os.getpid()) + '\n')
            with slot.open('x') as handle:
                handle.write(marker)
            owned_slot = True
        except FileExistsError:
            yield None
            return
        yield slot
    finally:
        if owned_slot and slot.read_text() == marker:
            slot.unlink()
        if owned_lock:
            (lock / 'pid').unlink()
            lock.rmdir()


def shutdown(root, udid):
    # Reuse graceful guest-service teardown and require an observed Shutdown state.
    subprocess.run(['/bin/bash', '-c', 'source Scripts/run-env.sh; trinket_sim_shutdown_wait "$1"', '_', udid],
                   cwd=root, check=True, timeout=60)
    if not any(device['udid'] == udid and device['state'] == 'Shutdown' for device in devices()):
        raise ValueError('Simulator shutdown not confirmed; retain device UI')


def idle_for_handoff(snapshot, seconds):
    if snapshot['reason'] or not snapshot['guests'] or unused_seconds(snapshot) < seconds:
        return False
    # A recently booted guest can be running unattended work on an idle Mac.
    return all(time.time() - time.mktime(time.strptime(start, '%a %b %d %H:%M:%S %Y')) >= seconds
               for start, _ in snapshot['guests'].values())


def reclaimable(root, device):
    """Preserve custom project simulators, test clones, paired watches, devices in transition and reservations."""
    model = device.get('deviceTypeIdentifier', '').rsplit('.', 1)[-1]
    stock_phone_or_tablet = (
        model.startswith(('iPhone-', 'iPad-'))
        and re.sub('[^a-z0-9]', '', model.lower()) == re.sub('[^a-z0-9]', '', device['name'].lower())
    )
    if device['state'] != 'Booted' or not (stock_phone_or_tablet or device['name'] == 'Trinket Run'):
        return False
    # Device Hub and Xcode bridges can stay open without an interaction session.
    # Preserve an actual reservation for this device, even from another checkout.
    if not re.fullmatch(r'[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}', device['udid']):
        return False
    return not (root / '.DerivedData/InspectionSessions' / (device['udid'] + '.json')).exists()


def agent_handoff(root, slot, target, idle_seconds):
    inventory = devices()
    if sum(device['name'] == target for device in inventory) > 1:
        raise ValueError('Ambiguous agent device name')
    others = [device for device in inventory if device['state'] != 'Shutdown' and device['name'] != target]
    if not inventory:
        raise ValueError('Missing simulator inventory')
    if not others:
        return True
    if not all(reclaimable(root, device) for device in others):
        return False
    # Close one at a time, each after a fresh look at every device.
    other = others[0]
    current = observe(root, agent_slot=slot)
    if not idle_for_handoff(current, idle_seconds):
        return False
    with reserve(root) as reserved:
        if not reserved or not slot.is_file():
            return False
        if [d for d in devices() if d['state'] != 'Shutdown' and d['name'] != target] != others:
            return False
        latest = observe(root, reserved, agent_slot=slot)
        if not reclaimable(root, other) or current['session'] != latest['session'] or not idle_for_handoff(latest, idle_seconds):
            return False
        print(f"Requesting graceful shutdown of idle {other['name']} ({other['udid']}).", flush=True)
        command('/usr/bin/xcrun', 'simctl', 'shutdown', other['udid'])
    # Require a fresh inventory before permitting a new boot.
    return False


def waiting_reason(root, target, idle_seconds):
    """Say what holds the simulator, so an agent can tell a live session from one left on."""
    others = [device for device in devices() if device['state'] != 'Shutdown' and device['name'] != target]
    names = ', '.join(device['name'] for device in others) or 'Another simulator'
    kept = [device['name'] for device in others if not reclaimable(root, device)]
    current = observe(root, agent_slot=root / '.DerivedData/.active-sim' / (target.rsplit(' ', 1)[-1] + '.slot'))
    if kept:
        detail = f"{', '.join(kept)} belongs to another project or session and is never closed automatically."
    elif current['reason']:
        detail = f"In use: {current['reason']}. Retry when that ends."
    else:
        left = max(1, round((idle_seconds - unused_seconds(current)) / 60))
        detail = f'Nobody is using it. A retry in about {left} min can close it.'
    return f'Simulator still open: {names}. {detail}'


def wait_for_agent(root, target, idle_seconds):
    match = re.fullmatch(r'Trinket Agent ([1-9][0-9]*)', target)
    if not match:
        raise ValueError('Expected a leased agent simulator')
    slot = root / '.DerivedData/.active-sim' / (match[1] + '.slot')
    if str(slot) != os.environ.get('TRINKET_SIM_SLOT_PATH') or not safe_path(slot, root):
        raise ValueError('Missing managed agent lease')
    owner = os.environ.get('TRINKET_SIM_SLOT_OWNER_PID', '').split(':')[0]
    deadline = time.monotonic() + 120
    announced = False
    while True:
        if not owner.isdigit() or int(owner) <= 0 or not slot.read_text().startswith(owner + ' '):
            raise ValueError('Agent lease changed')
        os.kill(int(owner), 0)
        if agent_handoff(root, slot, target, idle_seconds):
            return
        if not announced:
            print('Waiting for the other simulator to finish. Active or uncertain sessions are preserved.', flush=True)
            announced = True
        if time.monotonic() >= deadline:
            raise SystemExit(waiting_reason(root, target, idle_seconds))
        time.sleep(5)


def quit_ui(pid, executable):
    app = str(Path(UI_EXECUTABLE.match(executable)[1]).parents[2])
    # NSRunningApplication.terminate is a normal quit request, never a force quit.
    script = '''function run(argv) {
ObjC.import('AppKit');
const front = ObjC.unwrap($.NSWorkspace.sharedWorkspace.frontmostApplication.bundleIdentifier);
if (!front || ['com.apple.dt.Devices', 'com.apple.iphonesimulator', 'com.apple.dt.Xcode'].includes(front)) return 'preserved';
const app = $.NSRunningApplication.runningApplicationWithProcessIdentifier(Number(argv[0]));
if (!app || !['com.apple.dt.Devices', 'com.apple.iphonesimulator'].includes(ObjC.unwrap(app.bundleIdentifier)) || ObjC.unwrap(app.bundleURL.path) !== argv[1]) return 'preserved';
return app.terminate ? 'requested' : 'declined';
}'''
    return command('/usr/bin/osascript', '-l', 'JavaScript', '-e', script, str(pid), app)


def cleanup(root, previous, *, idle_seconds, apply):
    now = time.time()
    current = observe(root)
    last_active = last_used(previous, current, now)
    report = {'checked_at': now, 'session': current['session'], 'last_active': last_active,
              'idle_seconds': idle_seconds, 'state': current['reason'] or 'waiting for idle timeout', 'actions': []}
    if not current['session']:
        report['state'] = 'no simulator or device UI running'
        return report
    if current['reason'] or now - last_active < idle_seconds:
        return report
    report['state'] = 'eligible' if not apply else 'idle cleanup'
    if not apply:
        return report
    with reserve(root) as slot:
        if slot is None:
            report['state'] = 'simulator allocation busy'
            report['last_active'] = now
            return report
        latest = observe(root, slot)
        if latest['reason'] or latest['session'] != current['session']:
            report['state'] = latest['reason'] or 'activity changed; preserved'
            report['last_active'] = now
            return report
        inventory = devices()
        human = [device for device in inventory if device['name'] == 'Trinket Run']
        if len(human) > 1:
            raise ValueError('Ambiguous human simulator identity; preserve devices')
        for device in human:
            if device['state'] == 'Booted':
                # Inventory itself may be slow: refresh activity immediately before shutdown.
                latest = observe(root, slot)
                if latest['reason'] or latest['session'] != current['session']:
                    report['state'] = latest['reason'] or 'activity changed; preserved'
                    report['last_active'] = now
                    return report
                shutdown(root, device['udid'])
                report['actions'].append({'shutdown': device['udid'], 'name': device['name']})
        # Other projects' devices, agent devices and transitions keep the shared UI alive.
        if any(device['state'] != 'Shutdown' for device in devices()):
            report['state'] = 'other simulator running; device UI preserved'
            return report
        latest = observe(root, slot)
        if latest['guests']:
            report['state'] = 'simulator guest processes remain; device UI preserved'
            return report
        if latest['reason']:
            report['state'] = latest['reason']
            report['last_active'] = now
            return report
        for pid, identity in current['ui'].items():
            if latest['ui'].get(pid) == identity:
                outcome = quit_ui(pid, identity[1])
                report['actions'].append({'quit_pid': pid, 'result': outcome})
        report['last_active'] = now
    return report


def install(root, idle_seconds, uninstall=False):
    service = f'gui/{os.getuid()}/{LABEL}'
    path = Path.home() / 'Library/LaunchAgents' / f'{LABEL}.plist'
    subprocess.run(['/bin/launchctl', 'bootout', service], capture_output=True, check=False)
    if uninstall:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    value = {'Label': LABEL, 'ProgramArguments': ['/usr/bin/python3', str(root / 'Scripts/simulator-idle-cleanup.py'),
             '--apply', '--idle-seconds', str(idle_seconds)], 'StartInterval': 60, 'RunAtLoad': True,
             'ProcessType': 'Background', 'Nice': 10, 'LowPriorityIO': True,
             'StandardOutPath': '/dev/null', 'StandardErrorPath': '/dev/null'}
    path.write_bytes(plistlib.dumps(value))
    path.chmod(0o600)
    subprocess.run(['/bin/launchctl', 'enable', service], check=True)
    subprocess.run(['/bin/launchctl', 'bootstrap', f'gui/{os.getuid()}', str(path)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--before-agent', metavar='NAME', help='wait for a single-simulator handoff on this Mac')
    mode.add_argument('--check', action='store_true', help='read-only current eligibility')
    mode.add_argument('--apply', action='store_true', help='record activity and perform eligible cleanup')
    mode.add_argument('--install', action='store_true', help='enable once-per-minute cleanup at login')
    mode.add_argument('--uninstall', action='store_true', help='disable cleanup without changing any device')
    mode.add_argument('--status', action='store_true', help='show the most recent bounded status record')
    parser.add_argument('--idle-seconds', type=int, default=600)
    args = parser.parse_args()
    if not 1 <= args.idle_seconds <= 86400:
        parser.error('idle-seconds must be between 1 and 86400')
    root = primary_worktree_root(ROOT)
    if args.before_agent:
        if command('git', 'config', '--local', '--bool', 'trinket.singleSimulator') != 'true':
            raise SystemExit('Single-simulator handoff is not enabled for this clone.')
        wait_for_agent(root, args.before_agent, args.idle_seconds)
        return
    if args.install or args.uninstall:
        install(root, args.idle_seconds, args.uninstall)
        print('Idle cleanup disabled.' if args.uninstall else f'Idle cleanup enabled after {args.idle_seconds} seconds.')
        return
    path = STATE / 'status.json'
    if args.status:
        print(path.read_text() if path.exists() else '{}')
        return
    STATE.mkdir(parents=True, exist_ok=True)
    with (STATE / 'run.lock').open('a+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        previous = {}
        try:
            previous = json.loads(path.read_text()) if path.exists() else {}
            if not isinstance(previous, dict):
                previous = {}
                raise ValueError('Invalid idle history; restart the idle interval')
            report = cleanup(root, previous, idle_seconds=args.idle_seconds, apply=args.apply)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            # A slow host fails checks often. One missed look must not restart the wait.
            report = {'checked_at': time.time(), 'last_active': previous.get('last_active', time.time()),
                      'session': previous.get('session', []), 'state': f'preserved: {error}', 'actions': []}
        if args.apply:
            write_json_atomic(path, report)
        print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
