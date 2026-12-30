from __future__ import annotations

import fcntl
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

from script_test_support import ROOT, ScriptRegressionTestCase, load_script, run_captured, write_executable


class AgentIntegrationTests(ScriptRegressionTestCase):
    def test_keep_reason_requires_explicit_retention(self):
        result = run_captured(['node', str(ROOT / 'Scripts/agent-worktree.mjs'),
                               'integrate', '--keep-reason', 'waiting for review'], timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('--keep-reason requires --keep-worktree', result.stderr)

    def test_checkout_intent_records_retained_or_pending_without_removal(self):
        module = load_script('agent_checkout_state_test', 'agent-integrate.py')
        evidence = self.root / '.git/trinket-evidence/codex/example'
        evidence.mkdir(parents=True)
        with mock.patch.object(module, 'evidence_directory', return_value=evidence):
            module.record_checkout_state(self.root, 'codex/example', 'abc', 'retained', 'ongoing work requested')
            record = json.loads((evidence / 'checkout-state.json').read_text())
            self.assertEqual((record['state'], record['head'], record['checkout']), ('retained', 'abc', str(self.root)))
            module.record_checkout_state(self.root, 'codex/example', 'def', 'cleanup-pending', 'final integration')
            self.assertEqual(json.loads((evidence / 'checkout-state.json').read_text())['state'], 'cleanup-pending')

    def test_legacy_routine_expiry_requires_integrated_provenance_and_keeps_other_evidence(self):
        module = load_script('legacy_evidence_expiry_test', 'agent-integrate.py')
        head = self.git(self.root, 'rev-parse', 'HEAD')
        snapshot = self.root / '.git/trinket-evidence/codex/legacy' / (head[:12] + '-fixture')
        reports = snapshot / 'files/.DerivedData/Deliverables/Verification'
        reports.mkdir(parents=True)
        names = ['static-' + c * 32 + '.json' for c in 'abcd']
        relative = ['.DerivedData/Deliverables/Verification/' + name for name in names]
        success = {'version': 2, 'route': 'static', 'exit_status': 0, 'local_state': 'checks passed',
                   'checks': [{'id': 'docs-final', 'outcome': 'passed'}]}
        for name, value in zip(names, [success, {**success, 'exit_status': 1}, {**success, 'route': 'visual'}, success]):
            (reports / name).write_text(json.dumps(value))
        (reports / (names[3] + '.retention-keep')).touch()
        task_report = reports.parent / 'task-report.json'
        task_report.write_text(json.dumps({'branch': 'codex/legacy', 'static_verified_commit': head,
            'completion_state': 'locally integrated; hosted verification pending', 'verification_reports': relative}))
        manifest = snapshot / 'evidence.json'
        manifest.write_text(json.dumps({'branch': 'codex/legacy', 'preserved_at_commit': head,
                                        'files': relative + ['.DerivedData/Deliverables/task-report.json']}))
        now = time.time()
        for path in [snapshot, manifest, task_report, *reports.iterdir()]:
            os.utime(path, (now - 8 * 86400,) * 2)
        unknown = self.root / '.git/trinket-evidence/codex/unknown' / ('0' * 12 + '-fixture')
        unknown_report = unknown / 'files' / relative[0]
        unknown_report.parent.mkdir(parents=True)
        unknown_report.write_text(json.dumps(success))
        unknown_task = unknown / 'files/.DerivedData/Deliverables/task-report.json'
        unknown_task.write_text(json.dumps({'branch': 'codex/unknown', 'static_verified_commit': '0' * 40,
            'completion_state': 'locally integrated; hosted verification pending', 'verification_reports': relative}))
        unknown_manifest = unknown / 'evidence.json'
        unknown_manifest.write_text(json.dumps({'branch': 'codex/unknown', 'preserved_at_commit': '0' * 40,
                                                'files': relative + ['.DerivedData/Deliverables/task-report.json']}))
        for path in (unknown, unknown_report, unknown_task, unknown_manifest):
            os.utime(path, (now - 8 * 86400,) * 2)
        real_run = subprocess.run
        def run(command, *args, **kwargs):
            if command[0] == 'lsof':
                return subprocess.CompletedProcess(command, 1, '', '')
            return real_run(command, *args, **kwargs)
        with mock.patch.object(module.subprocess, 'run', side_effect=run):
            self.assertEqual(module.expire_legacy_routine_evidence(self.root, now=now), 1)
        self.assertFalse((reports / names[0]).exists())
        self.assertTrue(all((reports / name).exists() for name in names[1:]))
        self.assertTrue(unknown_report.exists())
        self.assertTrue((snapshot.parent / 'routine-expiry.jsonl').exists())

    def test_routine_expiry_preserves_changed_kept_and_unclassified_reports(self):
        module = load_script('agent_integrate_expiry_protection_test', 'agent-integrate.py')
        evidence = self.root / '.git/trinket-evidence/codex/completed'
        head = self.git(self.root, 'rev-parse', 'HEAD')
        snapshot = evidence / (head[:12] + '-fixture')
        reports = snapshot / 'files/.DerivedData/Deliverables/Verification'
        reports.mkdir(parents=True)
        contents = json.dumps({'version': 2, 'route': 'static', 'exit_status': 0, 'local_state': 'checks passed',
                               'checks': [{'id': 'docs-final', 'outcome': 'passed'}]})
        kept = reports / ('static-' + 'a' * 32 + '.json')
        changed = reports / ('static-' + 'b' * 32 + '.json')
        unknown = reports / ('static-' + 'c' * 32 + '.json')
        for report in (kept, changed, unknown):
            report.write_text(contents)
        kept.with_name(kept.name + '.retention-keep').touch()
        digest = hashlib.sha256(contents.encode()).hexdigest()
        (snapshot / 'evidence.json').write_text(json.dumps({'branch': 'codex/completed', 'preserved_at_commit': head,
            'routine_reports': {str(path.relative_to(snapshot / 'files')): digest for path in (kept, changed)}}))
        changed.write_text('changed investigation evidence')
        now = time.time()
        completion = evidence / 'routine-completion.json'
        completion.write_text(json.dumps({'schema': 1, 'branch': 'codex/completed', 'head': head,
            'completed_at': datetime.fromtimestamp(now - 8 * 86400, timezone.utc).isoformat()}))
        os.utime(completion, (now - 8 * 86400,) * 2)
        for report in (kept, changed, unknown):
            os.utime(report, (now - 8 * 86400,) * 2)
        self.assertEqual(module.expire_routine_evidence(self.root), 0)
        self.assertTrue(all(report.exists() for report in (kept, changed, unknown)))

    def test_routine_reports_expire_only_after_completed_task_and_grace_period(self):
        module = load_script('agent_integrate_expiry_test', 'agent-integrate.py')
        task = self.task('expiry')
        reports = task / '.DerivedData/Deliverables/Verification'
        reports.mkdir(parents=True)
        successful = {'version': 2, 'route': 'static', 'exit_status': 0, 'local_state': 'checks passed',
                      'checks': [{'id': 'docs-final', 'outcome': 'passed'}]}
        name = 'static-' + 'a' * 32 + '.json'
        (reports / name).write_text(json.dumps(successful))
        (reports / ('static-' + 'b' * 32 + '.json')).write_text(json.dumps({**successful, 'exit_status': 1}))
        (reports / ('static-' + 'c' * 32 + '.json')).write_text(json.dumps({**successful, 'route': 'visual'}))
        self.assertEqual(self.helper(task, 'evidence', str((reports / name).relative_to(task))).returncode, 0)
        self.assertEqual(self.helper(task, 'integrate', '--keep-worktree').returncode, 0)
        evidence = self.root / '.git/trinket-evidence/codex/expiry'
        now = time.time()
        real_run = subprocess.run
        def run(command, *args, **kwargs):
            if command[0] == 'lsof':
                return subprocess.CompletedProcess(command, 1, '', '')
            return real_run(command, *args, **kwargs)
        with mock.patch.object(module.subprocess, 'run', side_effect=run):
            self.assertEqual(module.expire_routine_evidence(self.root, now=now + 8 * 86400), 0)
            self.assertEqual(self.helper(task, 'cleanup').returncode, 0)
            self.assertEqual(module.expire_routine_evidence(self.root, now=now + 6 * 86400), 0)
            completion = evidence / 'routine-completion.json'
            marker = json.loads(completion.read_text())
            marker['completed_at'] = datetime.fromtimestamp(now - 8 * 86400, timezone.utc).isoformat()
            completion.write_text(json.dumps(marker))
            os.utime(completion, (now - 8 * 86400,) * 2)
            for report in evidence.glob('*/files/.DerivedData/Deliverables/Verification/' + name):
                os.utime(report, (now - 8 * 86400,) * 2)
            self.create('next-task')
        # The explicit request, failures and visual reports remain intact.
        self.assertEqual(len(list(evidence.glob('*/files/.DerivedData/Deliverables/Verification/' + name))), 1)
        self.assertTrue(list(evidence.glob('*/files/.DerivedData/Deliverables/Verification/static-' + 'b' * 32 + '.json')))
        self.assertTrue(list(evidence.glob('*/files/.DerivedData/Deliverables/Verification/static-' + 'c' * 32 + '.json')))
        self.assertTrue((evidence / 'routine-expiry.jsonl').is_file())

    def test_stale_evidence_expires_superseded_and_old_removed_snapshots(self):
        module = load_script('agent_integrate_stale_expiry_test', 'agent-integrate.py')
        now = time.time()
        head = self.git(self.root, 'rev-parse', 'HEAD')
        earlier = '0' * 40
        removed_branch = self.root / '.git/trinket-evidence/codex/removed-task'
        superseded = removed_branch / (earlier[:12] + '-old00001')
        latest = removed_branch / (head[:12] + '-new00002')
        kept_branch = self.root / '.git/trinket-evidence/codex/kept-task'
        kept_snap = kept_branch / (head[:12] + '-keep0001')
        retained_branch = self.root / '.git/trinket-evidence/codex/retained-task'
        retained_snap = retained_branch / (head[:12] + '-ret00001')
        for snap, branch_name, commit, age in (
            (superseded, 'codex/removed-task', earlier, 2 * 86400),
            (latest, 'codex/removed-task', head, 2 * 86400),
            (kept_snap, 'codex/kept-task', head, 20 * 86400),
            (retained_snap, 'codex/retained-task', head, 20 * 86400),
        ):
            payload = snap / 'files/.DerivedData/Deliverables/custom/capture.bin'
            payload.parent.mkdir(parents=True)
            payload.write_bytes(b'data')
            manifest = snap / 'evidence.json'
            manifest.write_text(json.dumps({'branch': branch_name, 'preserved_at_commit': commit, 'files': []}))
            ts = now - age
            for p in (payload, payload.parent, snap / 'files/.DerivedData/Deliverables', snap / 'files/.DerivedData', snap / 'files', manifest, snap):
                os.utime(p, (ts, ts))
        (kept_branch / '.retention-keep').touch()
        for bdir, bname, state_name, age in (
            (removed_branch, 'codex/removed-task', 'removed', 2 * 86400),
            (kept_branch, 'codex/kept-task', 'removed', 20 * 86400),
            (retained_branch, 'codex/retained-task', 'retained', 20 * 86400),
        ):
            st = bdir / 'checkout-state.json'
            st.write_text(json.dumps({
                'schema': 1, 'branch': bname, 'head': head, 'state': state_name,
                'recorded_at': datetime.fromtimestamp(now - age, timezone.utc).isoformat(),
            }))
            os.utime(st, (now - age, now - age))
        real_run = subprocess.run
        def run(command, *args, **kwargs):
            if command[0] == 'lsof':
                return subprocess.CompletedProcess(command, 1, '', '')
            return real_run(command, *args, **kwargs)
        with mock.patch.object(module.subprocess, 'run', side_effect=run):
            # Pass 1 (at 2d): superseded earlier snapshot expires; latest, kept, and retained survive.
            self.assertEqual(module.expire_stale_evidence(self.root, now=now, max_age_days=14), 1)
            self.assertFalse(superseded.exists())
            self.assertTrue(latest.exists())
            self.assertTrue(kept_snap.exists())
            self.assertTrue(retained_snap.exists())
            # Pass 2 (at 20d): latest snapshot on removed branch now expires; kept and retained still survive.
            self.assertEqual(module.expire_stale_evidence(self.root, now=now + 18 * 86400, max_age_days=14), 1)
            self.assertFalse(latest.exists())
            self.assertTrue((removed_branch / 'checkout-state.json').is_file())
            self.assertTrue((removed_branch / 'stale-expiry.jsonl').is_file())
            self.assertTrue(kept_snap.exists())
            self.assertTrue(retained_snap.exists())

    def test_evidence_copy_fallback_keeps_independent_bytes(self):
        module = load_script('agent_integrate_copy_test', 'agent-integrate.py')
        source, target = self.root / 'source', self.root / 'copy'
        source.write_bytes(b'original')
        with mock.patch.object(module.sys, 'platform', 'other'):
            module.copy_evidence(source, target)
        source.write_bytes(b'changed')
        self.assertEqual(target.read_bytes(), b'original')

    def test_repeated_preservation_reuses_verified_bytes_and_records_each_event(self):
        task = self.task('reuse-evidence')
        captures = task / '.DerivedData/Deliverables'
        captures.mkdir(parents=True)
        image = captures / 'screen.png'
        image.write_bytes(b'original')
        for _ in range(2):
            self.assertEqual(self.helper(task, 'evidence', '.DerivedData/Deliverables').returncode, 0)
        evidence = self.root / '.git/trinket-evidence/codex/reuse-evidence'
        self.assertEqual(len(list(evidence.glob('*/files/.DerivedData/Deliverables/screen.png'))), 1)
        self.assertEqual(len((evidence / 'preservations.jsonl').read_text().splitlines()), 2)
        image.write_bytes(b'changed')
        self.assertEqual(self.helper(task, 'evidence', '.DerivedData/Deliverables').returncode, 0)
        self.assertEqual({p.read_bytes() for p in evidence.glob('*/files/.DerivedData/Deliverables/screen.png')},
                         {b'original', b'changed'})

    def test_changed_snapshot_reuses_verified_unchanged_file_independently(self):
        module = load_script('agent_integrate_incremental_test', 'agent-integrate.py')
        task = self.task('incremental')
        directory = task / '.DerivedData/Deliverables'
        directory.mkdir(parents=True)
        image = directory / 'image.png'
        image.write_bytes(b'original pixels')
        first = module.preserve_evidence(task, ['.DerivedData/Deliverables'])
        self.assertTrue((first / '.retention-keep').is_file())
        (directory / 'report.txt').write_text('new report')
        with mock.patch.object(module, 'copy_evidence', wraps=module.copy_evidence) as copied:
            second = module.preserve_evidence(task, ['.DerivedData/Deliverables'])
        old_image = first / 'files/.DerivedData/Deliverables/image.png'
        new_image = second / 'files/.DerivedData/Deliverables/image.png'
        if module.sys.platform == 'darwin':
            self.assertTrue(any(call.args[0] == old_image for call in copied.call_args_list))
        manifest = json.loads((second / 'evidence.json').read_text())
        self.assertEqual(manifest['file_hashes']['.DerivedData/Deliverables/image.png'],
                         hashlib.sha256(b'original pixels').hexdigest())
        new_image.write_bytes(b'changed later')
        self.assertEqual(old_image.read_bytes(), b'original pixels')
        self.assertEqual(image.read_bytes(), b'original pixels')

    """Protect shared main and unfinished task work across real linked checkouts."""

    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name).resolve()
        self.env = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
        self.archive = self.root.parent / (self.root.name + '-archives')
        self.addCleanup(lambda: shutil.rmtree(self.archive, ignore_errors=True))
        self.env['CODEX_WORKTREE_ARCHIVE_ROOT'] = str(self.archive)
        self.env.update(GIT_AUTHOR_NAME='Fixture', GIT_AUTHOR_EMAIL='fixture@example.invalid',
                        GIT_COMMITTER_NAME='Fixture', GIT_COMMITTER_EMAIL='fixture@example.invalid')
        self.git(self.root, 'init', '-q', '-b', 'main')
        self.git(self.root, 'config', 'core.hooksPath', '/dev/null')
        scripts = self.root / 'Scripts'
        scripts.mkdir()
        for name in ('agent-worktree.mjs', 'agent-integrate.py'):
            shutil.copy2(ROOT / 'Scripts' / name, scripts / name)
        (scripts / 'lib').mkdir()
        shutil.copy2(ROOT / 'Scripts/lib/worktree-storage.mjs', scripts / 'lib/worktree-storage.mjs')
        (scripts / 'internal').mkdir()
        shutil.copy2(ROOT / 'Scripts/internal/cli.py', scripts / 'internal/cli.py')
        for name in ('diagnostic_retention.py', 'output_retention.py'):
            shutil.copy2(ROOT / 'Scripts/internal' / name, scripts / 'internal' / name)
        shutil.copy2(ROOT / 'Scripts/internal/verification_evidence.py', scripts / 'internal/verification_evidence.py')
        (scripts / 'internal/change_routing.py').write_text(
            'def classify(*args, **kwargs): return None\n'
            'def automatic_plan(*args, **kwargs): return []\n')
        write_executable(scripts / 'handoff.sh', '#!/bin/sh\nexit 0\n')
        (self.root / '.gitignore').write_text('.worktrees/\nignored\n__pycache__/\n.DerivedData/\n.tools/\n')
        (self.root / 'shared').write_text('baseline\n')
        self.commit(self.root)

    def git(self, root: Path, *args: str) -> str:
        return subprocess.check_output(['/usr/bin/git', '-C', str(root), *args],
                                       env=self.env, text=True, stderr=subprocess.PIPE).strip()

    def commit(self, root: Path) -> None:
        self.git(root, 'add', '.')
        self.git(root, 'commit', '-qm', 'fixture')

    def helper(self, root: Path, *args: str) -> subprocess.CompletedProcess[str]:
        return run_captured(['node', str(root / 'Scripts/agent-worktree.mjs'), *args], env=self.env, timeout=30)

    def create(self, name: str, root: Path | None = None) -> Path:
        result = self.helper(root or self.root, 'create', '--task', name)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return self.root / '.worktrees' / name

    def task(self, name: str) -> Path:
        task = self.create(name)
        (task / name).write_text('task work\n')
        self.commit(task)
        return task

    def assert_stopped(self, task: Path, main: str) -> subprocess.CompletedProcess[str]:
        result = self.helper(task, 'integrate', '--keep-worktree')
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.git(self.root, 'rev-parse', 'HEAD'), main)
        return result

    def test_independent_tasks_land_without_losing_either_change(self) -> None:
        first = self.task('first')
        # Creating from a linked worktree must still use the primary worktree root.
        second = self.create('second', first)
        (second / 'second').write_text('second task\n')
        self.commit(second)
        for task in (first, second):
            result = self.helper(task, 'integrate', '--keep-worktree')
            if task == second:
                self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
                self.assertIn('Review incoming changes:', result.stderr)
                self.assertTrue(task.exists())
                self.assertEqual((self.root / 'first').read_text(), 'task work\n')
                self.assertFalse((self.root / 'second').exists())
                result = self.helper(task, 'integrate', '--keep-worktree')
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue(task.exists())
            self.assertEqual(self.helper(task, 'cleanup').returncode, 0)
            self.assertFalse(task.exists())
            self.assertEqual(self.git(self.root, 'rev-parse', 'HEAD'), self.git(self.root, 'rev-parse', 'codex/' + task.name))
        self.assertEqual((self.root / 'first').read_text(), 'task work\n')
        self.assertEqual((self.root / 'second').read_text(), 'second task\n')
        self.assertEqual(self.git(self.root, 'status', '--porcelain'), '')

    def test_explicit_plan_retention_keeps_closure_and_metadata_guards(self) -> None:
        task = self.create('plan-maintenance')
        shutil.copy2(ROOT / 'Scripts/check-plans.py', task / 'Scripts/check-plans.py')
        plans = task / 'Docs/Plans'
        plans.mkdir(parents=True)
        plan = plans / 'Campaign.md'
        plan.write_text('---\ntype: execution-plan\nstatus: active\n'
                        'created: 2026-10-01\nupdated: 2026-10-23\nexpires: 2099-01-01\n'
                        '---\n# Campaign\nHosted verification remains outstanding.\n')
        write_executable(task / 'Scripts/handoff.sh', """#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from internal.cli import load_sibling
checker = load_sibling('plan_checker', 'check-plans.py')
files = list(Path('Docs/Plans').resolve().glob('*.md'))
failures = checker.plan_failures(files, final='--final' in sys.argv,
                                keep_plan='--keep-plan' in sys.argv)
print('\\n'.join(failures))
sys.exit(bool(failures))
""")
        self.commit(task)
        main = self.git(self.root, 'rev-parse', 'HEAD')
        result = self.assert_stopped(task, main)
        self.assertIn('active plan remains at final handoff', result.stdout)
        for arguments in (('--keep-plan', '--keep-plan'), ('--keep-plan', '--unknown')):
            self.assertNotEqual(self.helper(task, 'integrate', *arguments).returncode, 0)
            self.assertEqual(self.git(self.root, 'rev-parse', 'HEAD'), main)
        result = self.helper(task, 'integrate', '--keep-plan', '--keep-worktree')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('status: active', (self.root / 'Docs/Plans/Campaign.md').read_text())

        plan.write_text(plan.read_text().replace('updated: 2026-10-23\n', ''))
        self.commit(task)
        main = self.git(self.root, 'rev-parse', 'HEAD')
        result = self.helper(task, 'integrate', '--keep-plan', '--keep-worktree')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('missing updated', result.stdout)
        self.assertEqual(self.git(self.root, 'rev-parse', 'HEAD'), main)
        self.assertTrue(task.exists())

    def test_main_advances_require_review_before_checks_or_landing(self) -> None:
        task = self.task('task')
        write_executable(task / 'Scripts/handoff.sh', '#!/bin/sh\necho checked >> "$(git rev-parse --git-common-dir)/checks"\n')
        self.commit(task)
        for name in ('first', 'second'):
            (self.root / name).write_text('incoming\n')
            self.commit(self.root)
            main = self.git(self.root, 'rev-parse', 'HEAD')
            result = self.helper(task, 'integrate', '--keep-worktree')
            self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
            self.assertEqual(self.git(self.root, 'rev-parse', 'HEAD'), main)
            self.assertFalse((self.root / '.git/checks').exists())
            self.assertEqual(self.git(task, 'merge-base', 'HEAD', 'main'), main)
        result = self.helper(task, 'integrate', '--keep-worktree')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual((self.root / '.git/checks').read_text(), 'checked\n')

    def test_reviewed_main_skips_redundant_checkpoint_but_rejects_a_later_advance(self) -> None:
        task = self.task('task')
        (self.root / 'incoming').write_text('reviewed main work')
        self.commit(self.root)
        reviewed = self.git(self.root, 'rev-parse', 'HEAD')
        for arguments in (('--reviewed-main', 'main'), ('--cleanup',), ('--keep-worktree', '--keep-worktree')):
            self.assertNotEqual(self.helper(task, 'integrate', *arguments).returncode, 0)
            self.assertTrue(task.exists())
            self.assertEqual(self.git(self.root, 'rev-parse', 'HEAD'), reviewed)
        result = self.helper(task, 'integrate', '--reviewed-main', reviewed, '--keep-worktree')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(task.exists())
        self.assertEqual((self.root / 'task').read_text(), 'task work\n')
        other = self.task('other')
        (self.root / 'later').write_text('unreviewed main work')
        self.commit(self.root)
        main = self.git(self.root, 'rev-parse', 'HEAD')
        previous = self.git(other, 'rev-parse', 'HEAD')
        result = self.helper(other, 'integrate', '--reviewed-main', reviewed)
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertEqual(self.git(self.root, 'rev-parse', 'HEAD'), main)
        self.assertEqual(self.git(other, 'rev-parse', 'HEAD'), previous)

    def test_landing_runs_static_handoff_without_requiring_compiled_evidence(self) -> None:
        task = self.task('ci-owned')
        # Any attempt to identify Xcode or consult the retired compiled gate fails.
        (task / 'Scripts/internal/verification_evidence.py').write_text('raise RuntimeError("must not require compilation")\n')
        tools = self.root / '.tools'
        tools.mkdir()
        write_executable(tools / 'xcodebuild', '#!/bin/sh\ntouch "' + str(task / 'compiled') + '"\nexit 99\n')
        self.env['PATH'] = str(tools) + os.pathsep + self.env['PATH']
        write_executable(task / 'Scripts/handoff.sh', '#!/bin/sh\nprintf "%s\\n" "$@" > handoff-arguments\n')
        with (task / '.gitignore').open('a') as stream:
            stream.write('handoff-arguments\n')
        self.commit(task)
        result = self.helper(task, 'integrate', '--keep-worktree')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((task / 'compiled').exists())
        arguments = (task / 'handoff-arguments').read_text().splitlines()
        self.assertEqual(arguments[:4], ['--route', 'static', '--quiet', '--final'])
        report = json.loads((task / '.DerivedData/Deliverables/task-report.json').read_text())
        self.assertEqual(report['completion_state'], 'locally integrated; hosted verification pending')

    def test_busy_lock_and_dirty_checkouts_preserve_main_and_task(self) -> None:
        task = self.task('task')
        main = self.git(self.root, 'rev-parse', 'HEAD')
        with (self.root / '.git/trinket-integration.lock').open('a+') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertIn('busy', self.assert_stopped(task, main).stderr)
        for dirty in (self.root, task):
            with self.subTest(checkout=dirty):
                evidence = dirty / 'unfinished'
                evidence.write_text('preserve me')
                self.assert_stopped(task, main)
                self.assertEqual(evidence.read_text(), 'preserve me')
                evidence.unlink()
        result = self.helper(task, 'integrate', '--keep-worktree')
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_failed_or_mutating_verification_cannot_land(self) -> None:
        task = self.task('task')
        main = self.git(self.root, 'rev-parse', 'HEAD')
        for body in ('exit 1', 'echo unexpected > unfinished'):
            with self.subTest(handoff=body):
                (task / 'Scripts/handoff.sh').write_text(f'#!/bin/sh\n{body}\n')
                self.commit(task)
                self.assert_stopped(task, main)
                if (task / 'unfinished').exists():
                    self.assertEqual((task / 'unfinished').read_text().strip(), 'unexpected')
                    (task / 'unfinished').unlink()

    def test_rebase_conflict_leaves_main_unchanged_and_task_recoverable(self) -> None:
        task = self.create('task')
        (task / 'shared').write_text('task version\n')
        self.commit(task)
        (self.root / 'shared').write_text('main version\n')
        self.commit(self.root)
        main = self.git(self.root, 'rev-parse', 'HEAD')
        self.assert_stopped(task, main)
        self.assertEqual((self.root / 'shared').read_text(), 'main version\n')
        self.assertIn('task version', (task / 'shared').read_text())
        self.assertIn('UU shared', self.git(task, 'status', '--porcelain'))
        self.git(self.root, 'show-ref', '--verify', 'refs/heads/codex/task')

    def test_final_landing_automatically_cleans_only_its_worktree(self) -> None:
        task = self.task('automatic')
        peer = self.task('peer')
        if sys.platform == 'darwin':
            self.git(task, 'config', 'core.fsmonitor', 'true')
            self.git(task, 'fsmonitor--daemon', 'start')
        deliverables = task / '.DerivedData/Deliverables'
        deliverables.mkdir(parents=True)
        (deliverables / 'screen.png').write_bytes(b'visible evidence')
        (peer / 'unfinished').write_text('peer work')
        result = self.helper(task, 'integrate')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse(task.exists())
        self.assertEqual((peer / 'unfinished').read_text(), 'peer work')
        self.git(self.root, 'show-ref', '--verify', 'refs/heads/codex/automatic')
        evidence = self.root / '.git/trinket-evidence/codex/automatic'
        self.assertEqual(next(evidence.glob('*/files/.DerivedData/Deliverables/screen.png')).read_bytes(),
                         b'visible evidence')
        self.assertTrue((evidence / 'routine-completion.json').is_file())
        self.assertEqual(json.loads((evidence / 'checkout-state.json').read_text())['state'], 'removed')

    def test_cleanup_stops_a_foreground_monitor_started_with_options(self) -> None:
        if sys.platform != 'darwin':
            self.skipTest('Git fsmonitor daemon is not available on this platform')
        module = load_script('agent_integrate_foreground_monitor_test', 'agent-integrate.py')
        task = self.task('foreground')
        monitor = subprocess.Popen(['/usr/bin/git', '-c', 'core.hooksPath=/dev/null', '-c', 'core.askPass=',
                                    'fsmonitor--daemon', 'run'], cwd=task, env=self.env, start_new_session=True,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(monitor.wait)
        self.addCleanup(monitor.kill)
        for _ in range(100):
            if subprocess.run(['/usr/bin/git', '-C', str(task), 'fsmonitor--daemon', 'status'],
                              env=self.env, capture_output=True).returncode == 0:
                break
            time.sleep(0.1)
        self.assertTrue(module.stop_checkout_fsmonitor(task, monitor.pid))
        monitor.wait(timeout=10)
        for command in ('/usr/bin/vim fsmonitor--daemon run', '/usr/bin/git fsmonitor--daemon status',
                        '/bin/sh -c /usr/bin/git fsmonitor--daemon run'):
            self.assertIsNone(module.FSMONITOR_COMMAND.fullmatch(command))

    def test_cleanup_ignores_only_a_verified_private_monitor(self) -> None:
        if sys.platform != 'darwin':
            self.skipTest('Git fsmonitor daemon is not available on this platform')
        module = load_script('agent_integrate_private_monitor_test', 'agent-integrate.py')
        task = self.task('private')
        private = self.root / '.DerivedData/private.git'
        self.git(self.root, 'init', '-q', '--bare', str(private))
        monitor = subprocess.Popen(['/usr/bin/git', f'--git-dir={private}', f'--work-tree={task}', '-c', 'core.bare=false',
                                    'fsmonitor--daemon', 'run'], cwd=task, env=self.env, start_new_session=True,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(monitor.wait)
        self.addCleanup(monitor.kill)
        for _ in range(100):
            if module.is_file_monitor(monitor.pid):
                break
            time.sleep(0.1)
        self.assertIn(monitor.pid, module.foreign_checkout_users(task))
        module.ensure_checkout_inactive(task, wait_seconds=5)
        self.assertIsNone(monitor.poll())
        with mock.patch.object(module, 'process_command', return_value='/usr/bin/vim notes'):
            with self.assertRaisesRegex(RuntimeError, 'active processes'):
                module.ensure_checkout_inactive(task, wait_seconds=0)

    def test_clean_checkout_check_does_not_start_git_fsmonitor(self) -> None:
        if sys.platform != 'darwin':
            self.skipTest('Git fsmonitor daemon is not available on this platform')
        module = load_script('agent_integrate_fsmonitor_test', 'agent-integrate.py')
        self.git(self.root, 'config', 'core.fsmonitor', 'true')
        subprocess.run(['/usr/bin/git', '-C', str(self.root), 'fsmonitor--daemon', 'stop'],
                       env=self.env, capture_output=True)
        module.clean(self.root)
        status = subprocess.run(['/usr/bin/git', '-C', str(self.root), 'fsmonitor--daemon', 'status'],
                                env=self.env, capture_output=True, text=True)
        self.assertNotEqual(status.returncode, 0)
        self.assertIn('not watching', status.stdout + status.stderr)

    def test_cleanup_rejects_foreign_or_unknown_open_file_inventory(self) -> None:
        module = load_script('agent_integrate_open_files_test', 'agent-integrate.py')
        own = os.getpid()
        parent = os.getppid()
        group = os.getpgid(0)
        processes = subprocess.CompletedProcess(
            [], 0, f'{own} {parent} {group}\n{parent} 0 {group}\n777777 1 {group}\n999999 1 {group + 1}\n', '')
        for opened in (subprocess.CompletedProcess([], 0, 'p999999\n', ''),
                       subprocess.CompletedProcess([], 2, '', 'inspection denied'),
                       subprocess.CompletedProcess([], 1, 'p999999\n', '')):
            with mock.patch.object(module.subprocess, 'run', side_effect=[processes, opened]), \
                 mock.patch.object(module, 'stop_checkout_fsmonitor', return_value=False), \
                 mock.patch.object(module, 'process_command', return_value='/usr/bin/vim notes'):
                with self.assertRaises(RuntimeError):
                    module.ensure_checkout_inactive(self.root)
        with mock.patch.object(module.subprocess, 'run', side_effect=[
                processes, subprocess.TimeoutExpired('lsof', 30)]):
            with self.assertRaisesRegex(RuntimeError, 'Open-file inventory unavailable'):
                module.ensure_checkout_inactive(self.root)
        with mock.patch.object(module.subprocess, 'run', side_effect=[
                processes, subprocess.CompletedProcess([], 0, f'p{own}\np{parent}\n', '')]):
            module.ensure_checkout_inactive(self.root)
        # A pipeline sibling such as `integrate | tail` shares this command's process group.
        with mock.patch.object(module.subprocess, 'run', side_effect=[
                processes, subprocess.CompletedProcess([], 0, f'p{own}\np777777\n', '')]):
            module.ensure_checkout_inactive(self.root)

    def test_cleanup_waits_for_git_maintenance_and_stops_every_checkout_monitor(self) -> None:
        module = load_script('agent_integrate_background_git_test', 'agent-integrate.py')
        stopped = []
        def stop(_source, pid):
            stopped.append(pid)
            return pid in (11, 12)
        with mock.patch.object(module, 'foreign_checkout_users', side_effect=[{11, 12, 13}, {13}, {13}, set()]), \
             mock.patch.object(module, 'stop_checkout_fsmonitor', side_effect=stop), \
             mock.patch.object(module, 'process_command', return_value='/usr/bin/git repack -d -l --geometric=2'), \
             mock.patch.object(module.time, 'sleep') as sleep:
            module.ensure_checkout_inactive(self.root)
        self.assertEqual(stopped[:3], [11, 12, 13])
        self.assertEqual(sleep.call_count, 2)
        with mock.patch.object(module, 'foreign_checkout_users', return_value={13}), \
             mock.patch.object(module, 'stop_checkout_fsmonitor', return_value=False), \
             mock.patch.object(module, 'process_command', return_value='/usr/bin/git maintenance run --auto'), \
             mock.patch.object(module.time, 'sleep'):
            with self.assertRaisesRegex(RuntimeError, 'active processes'):
                module.ensure_checkout_inactive(self.root, wait_seconds=0)

    def test_git_background_work_is_disabled_without_dropping_existing_config(self) -> None:
        module = load_script('agent_integrate_git_config_test', 'agent-integrate.py')
        with mock.patch.dict(os.environ, {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'user.name',
                                          'GIT_CONFIG_VALUE_0': 'Fixture'}):
            module.disable_git_background_work()
            self.assertEqual(os.environ['GIT_CONFIG_COUNT'], '4')
            self.assertEqual(os.environ['GIT_CONFIG_KEY_0'], 'user.name')
            settings = {os.environ[f'GIT_CONFIG_KEY_{i}']: os.environ[f'GIT_CONFIG_VALUE_{i}'] for i in range(1, 4)}
        self.assertEqual(settings, {'core.fsmonitor': 'false', 'maintenance.auto': 'false', 'gc.auto': '0'})

    def test_primary_remove_preserves_deliverables_then_removes_finished_task(self) -> None:
        task = self.task('remove-evidence')
        result = self.helper(task, 'integrate', '--keep-worktree')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        (task / '.DerivedData/Deliverables').mkdir(parents=True, exist_ok=True)
        (task / '.DerivedData/Deliverables/report.json').write_text('{"ok": true}')
        result = self.helper(self.root, 'remove', '--task', 'remove-evidence')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse(task.exists())
        evidence = self.root / '.git/trinket-evidence/codex/remove-evidence'
        self.assertEqual(next(evidence.glob('*/files/.DerivedData/Deliverables/report.json')).read_text(),
                         '{"ok": true}')
        self.git(self.root, 'show-ref', '--verify', 'refs/heads/codex/remove-evidence')

    def test_primary_remove_keeps_unclassified_ignored_work(self) -> None:
        task = self.task('remove-unfinished')
        result = self.helper(task, 'integrate', '--keep-worktree')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        (task / 'ignored').write_text('unique unfinished work')
        result = self.helper(self.root, 'remove', '--task', 'remove-unfinished')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Unclassified ignored file retained', result.stdout + result.stderr)
        self.assertEqual((task / 'ignored').read_text(), 'unique unfinished work')

    @unittest.skipUnless(sys.platform == 'darwin', 'Extended attributes and ACL listing use macOS tools')
    def test_automatic_cleanup_accepts_only_verified_tool_duplicates(self) -> None:
        module = load_script('agent_integrate_tool_guard_test', 'agent-integrate.py')
        task = self.create('tool-guard')
        for root in (self.root, task):
            (root / '.tools').mkdir(exist_ok=True)
            (root / '.tools/tool').write_bytes(b'known executable')
        module.automatic_cleanup_guard(task, self.root)
        (task / '.tools/tool').write_bytes(b'unique local content')
        with self.assertRaisesRegex(RuntimeError, 'Unclassified ignored file retained'):
            module.automatic_cleanup_guard(task, self.root)
        self.assertEqual((task / '.tools/tool').read_bytes(), b'unique local content')

    def test_automatic_cleanup_accepts_checksum_verified_pinned_tools(self) -> None:
        module = load_script('agent_integrate_pinned_tool_test', 'agent-integrate.py')
        task = self.create('pinned-tools')
        (task / 'Scripts/tool-versions.env').write_text('XCODEGEN_VERSION=2.46.0\n')
        checker = task / 'Scripts/ensure-ci-tools.sh'
        for name in ('.tools/rg', '.tools/.rg.sha256', '.tools/xcodegen', '.tools/xcodegen-2.46.0/bin/xcodegen'):
            (task / name).parent.mkdir(parents=True, exist_ok=True)
            (task / name).write_text(f'{task} differs from the primary checkout')
        write_executable(checker, '#!/bin/sh\nexit 1\n')
        with self.assertRaisesRegex(RuntimeError, 'Unclassified ignored file retained'):
            module.automatic_cleanup_guard(task, self.root)
        write_executable(checker, '#!/bin/sh\nexit 0\n')
        module.automatic_cleanup_guard(task, self.root)
        (task / '.tools/notes').write_text('unique unfinished work')
        with self.assertRaisesRegex(RuntimeError, 'Unclassified ignored file retained'):
            module.automatic_cleanup_guard(task, self.root)

    def test_automatic_cleanup_accepts_script_owned_build_outputs(self) -> None:
        module = load_script('agent_integrate_build_guard_test', 'agent-integrate.py')
        task = self.create('build-guard')
        with (task / '.gitignore').open('a') as stream:
            stream.write('.build/\n')
        for name in ('.DerivedData/AbilityInventory.stamp', '.DerivedData/runs/agent-1/Build/app.o',
                     'Packages/TrinketContent/.build/debug.yaml'):
            (task / name).parent.mkdir(parents=True, exist_ok=True)
            (task / name).write_text('regenerable')
        module.automatic_cleanup_guard(task, self.root)
        (task / 'Packages/TrinketContent/ignored').write_text('unique unfinished work')
        with self.assertRaisesRegex(RuntimeError, 'Unclassified ignored file retained'):
            module.automatic_cleanup_guard(task, self.root)

    def test_automatic_cleanup_preserves_unclassified_ignored_work(self) -> None:
        task = self.task('ignored-work')
        (task / 'ignored').write_text('unique unfinished work')
        result = self.helper(task, 'integrate')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Unclassified ignored file retained', result.stderr)
        self.assertEqual((task / 'ignored').read_text(), 'unique unfinished work')
        self.assertEqual(self.git(self.root, 'rev-parse', 'main'), self.git(task, 'rev-parse', 'HEAD'))

    def test_automatic_cleanup_failure_reports_landed_state_and_allows_retry(self) -> None:
        task = self.task('locked')
        self.git(self.root, 'worktree', 'lock', str(task))
        result = self.helper(task, 'integrate')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Landing succeeded, but cleanup failed', result.stderr)
        self.assertTrue(task.exists())
        self.assertEqual(self.git(self.root, 'rev-parse', 'main'), self.git(task, 'rev-parse', 'HEAD'))
        record = self.root / '.git/trinket-evidence/codex/locked/checkout-state.json'
        self.assertEqual(json.loads(record.read_text())['state'], 'cleanup-pending')
        self.git(self.root, 'worktree', 'unlock', str(task))
        self.assertEqual(self.helper(task, 'cleanup').returncode, 0)
        self.assertFalse(task.exists())

    def test_next_task_retries_only_unchanged_pending_checkouts(self) -> None:
        names = ('finished', 'resumed', 'kept')
        tasks = {name: self.task(name) for name in names}
        for name, task in tasks.items():
            self.git(self.root, 'worktree', 'lock', str(task))
            head = self.git(self.root, 'rev-parse', 'main')
            flags = ['--reviewed-main', head]
            self.helper(task, 'integrate', *flags, *(['--keep-worktree'] if name == 'kept' else []))
            self.git(self.root, 'worktree', 'unlock', str(task))
            record = self.root / f'.git/trinket-evidence/codex/{name}/checkout-state.json'
            self.assertEqual(json.loads(record.read_text())['state'], 'retained' if name == 'kept' else 'cleanup-pending')
        self.git(tasks['resumed'], 'commit', '--allow-empty', '-m', 'more work')
        result = self.helper(self.root, 'create', '--task', 'next')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse(tasks['finished'].exists(), result.stdout)
        self.assertTrue(tasks['resumed'].exists() and tasks['kept'].exists())

    def test_cleanup_preserves_unmerged_dirty_and_ignored_work(self) -> None:
        task = self.task('task')
        self.assertNotEqual(self.helper(self.root, 'remove', '--task', 'task').returncode, 0)
        result = self.helper(task, 'integrate', '--keep-worktree')
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in ('unfinished', 'ignored'):
            evidence = task / name
            evidence.write_text('preserve me')
            self.assertNotEqual(self.helper(self.root, 'remove', '--task', 'task').returncode, 0)
            self.assertEqual(evidence.read_text(), 'preserve me')
            evidence.unlink()
        result = self.helper(task, 'cleanup')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(task.exists())
        self.git(self.root, 'show-ref', '--verify', 'refs/heads/codex/task')

    def test_ignored_files_cannot_be_overwritten_by_rebase_or_landing(self) -> None:
        task = self.task('task')
        # Main acquires a tracked file that already holds ignored local work in task.
        (self.root / 'ignored').write_text('main version')
        self.git(self.root, 'add', '-f', 'ignored')
        self.commit(self.root)
        (task / 'ignored').write_text('task evidence')
        main = self.git(self.root, 'rev-parse', 'HEAD')
        self.assert_stopped(task, main)
        self.assertEqual((task / 'ignored').read_text(), 'task evidence')

        # Task acquires a tracked file that would overwrite ignored local work on main.
        other = self.task('other')
        (other / 'local-only').write_text('task version')
        ignore = other / '.gitignore'
        ignore.write_text(ignore.read_text() + 'local-only\n')
        self.git(other, 'add', '-f', 'local-only')
        self.commit(other)
        (self.root / '.git/info/exclude').write_text('local-only\n')
        (self.root / 'local-only').write_text('main evidence')
        result = self.assert_stopped(other, main)
        self.assertIn('Ignored file would be overwritten', result.stderr)
        self.assertIn('local-only', result.stderr)
        self.assertEqual((self.root / 'local-only').read_text(), 'main evidence')
        report = json.loads((other / '.DerivedData/Deliverables/task-report.json').read_text())
        self.assertEqual(report['completion_state'], 'local checks passed; landing pending')

    def test_explicit_cleanup_deletes_local_outputs_and_preserves_peer(self) -> None:
        task = self.task('task')
        peer = self.task('peer')
        (task / 'ignored').mkdir()
        (task / 'ignored/build-output').write_text('rebuildable')
        (task / 'ignored/peer').symlink_to(peer, target_is_directory=True)
        (peer / 'unfinished').write_text('peer work')
        result = self.helper(task, 'integrate', '--keep-worktree')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(task.exists())
        self.assertEqual((task / 'ignored/build-output').read_text(), 'rebuildable')
        self.assertEqual(self.helper(task, 'cleanup').returncode, 0)
        self.assertFalse(task.exists())
        self.assertEqual(list(self.archive.iterdir()), [])
        self.assertNotIn(str(task), self.git(self.root, 'worktree', 'list', '--porcelain'))
        self.assertEqual((peer / 'unfinished').read_text(), 'peer work')
        self.git(self.root, 'show-ref', '--verify', 'refs/heads/codex/task')

    def test_landing_reports_local_state_and_preserves_deliverables_before_explicit_cleanup(self) -> None:
        task = self.task('task')
        captures = task / '.DerivedData/Deliverables'
        captures.mkdir(parents=True)
        (captures / 'screen.png').write_bytes(b'fixture capture')
        (task / 'ignored').write_text('other task evidence')
        explicit = self.helper(task, 'evidence', 'ignored')
        self.assertEqual(explicit.returncode, 0, explicit.stderr)
        write_executable(task / 'Scripts/handoff.sh', '#!/bin/sh\necho checked >> "$(git rev-parse --git-common-dir)/checks"\n')
        self.commit(task)
        head = self.git(task, 'rev-parse', 'HEAD')
        result = self.helper(task, 'integrate', '--keep-worktree', '--keep-reason', 'awaiting visual review')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(task.exists())
        self.assertEqual((self.root / '.git/checks').read_text(), 'checked\n')
        evidence = self.root / '.git/trinket-evidence/codex/task'
        record = json.loads((evidence / 'checkout-state.json').read_text())
        self.assertEqual((record['state'], record['reason']), ('retained', 'awaiting visual review'))
        saved = list(evidence.glob('*/files/.DerivedData/Deliverables/screen.png'))
        self.assertTrue(saved)
        self.assertTrue(all(path.read_bytes() == b'fixture capture' for path in saved))
        manifest = json.loads(next(evidence.glob(head[:12] + '-*/evidence.json')).read_text())
        self.assertEqual(manifest['preserved_at_commit'], head)
        self.assertEqual(next(evidence.glob('*/files/ignored')).read_text(), 'other task evidence')
        reports = [json.loads(path.read_text()) for path in evidence.glob('*/files/.DerivedData/Deliverables/task-report.json')]
        report = next(item for item in reports if item['completion_state'] == 'locally integrated; hosted verification pending')
        for snapshot in evidence.glob(head[:12] + '-*'):
            manifest = json.loads((snapshot / 'evidence.json').read_text())
            for name, digest in manifest['file_hashes'].items():
                self.assertEqual(hashlib.sha256((snapshot / 'files' / name).read_bytes()).hexdigest(), digest)
        self.assertEqual(report['static_verified_commit'], head)
        self.assertIn('task', report['changed_paths'])
        self.assertEqual(report['completion_state'], 'locally integrated; hosted verification pending')
        self.assertEqual(self.helper(task, 'cleanup').returncode, 0)
        self.assertFalse(task.exists())

    def test_invalid_evidence_preserves_main_and_never_follows_peer_symlinks(self) -> None:
        task = self.task('task')
        main = self.git(self.root, 'rev-parse', 'HEAD')
        captures = task / '.DerivedData/Deliverables'
        captures.mkdir(parents=True)
        (captures / 'foreign').symlink_to(self.root / 'shared')
        self.assert_stopped(task, main)
        self.assertTrue(task.exists())
        self.assertNotEqual(self.helper(task, 'evidence', '../outside').returncode, 0)

    def test_locked_worktree_cleanup_is_blocked_after_landing(self) -> None:
        task = self.task('task')
        self.git(self.root, 'worktree', 'lock', str(task))
        result = self.helper(task, 'integrate', '--keep-worktree')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotEqual(self.helper(task, 'cleanup').returncode, 0)
        self.assertTrue(task.exists())
        self.assertEqual(self.git(self.root, 'rev-parse', 'HEAD'), self.git(task, 'rev-parse', 'HEAD'))
        # Retry cleanup alone after unlocking and advancing main. A dirty primary
        # checkout is safe here because cleanup never writes its files or ref.
        self.git(self.root, 'worktree', 'unlock', str(task))
        (self.root / 'later').write_text('later work')
        self.commit(self.root)
        main = self.git(self.root, 'rev-parse', 'HEAD')
        (self.root / 'unfinished').write_text('preserve main work')
        result = self.helper(task, 'cleanup')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse(task.exists())
        self.assertEqual(self.git(self.root, 'rev-parse', 'HEAD'), main)
        self.assertEqual((self.root / 'unfinished').read_text(), 'preserve main work')

    def test_cleanup_cannot_remove_unmerged_or_dirty_task_work(self) -> None:
        task = self.task('task')
        self.assertNotEqual(self.helper(task, 'cleanup').returncode, 0)
        self.assertTrue(task.exists())
        self.assertEqual(self.helper(task, 'integrate', '--keep-worktree').returncode, 0)
        (task / 'unfinished').write_text('preserve task work')
        self.assertNotEqual(self.helper(task, 'cleanup').returncode, 0)
        self.assertEqual((task / 'unfinished').read_text(), 'preserve task work')
