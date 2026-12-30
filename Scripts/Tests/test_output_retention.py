"""Protect source, active work, and staged consumers while expiring disposable output."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from script_test_support import ROOT, ScriptRegressionTestCase, run_captured, write_json
from internal import output_retention as retention


class OutputRetentionTests(ScriptRegressionTestCase):
    def test_cli_rejects_conflicting_scopes_and_unsupported_receipts(self):
        receipt = self.root / 'unused/receipt.json'
        for flags in (
            ['--dry-run', '--intermediates-only', '--release-duplicates-only'],
            ['--dry-run', '--receipt', str(receipt)],
            ['--dry-run', '--intermediates-only', '--primary', '--worktrees'],
            ['--dry-run', '--worktrees', '--intermediates-only', '--receipt', str(receipt)],
            ['--dry-run', '--retired-releases-only', '--experiments'],
            ['--keep', str(self.root), '--release-duplicates-only'],
            ['--dry-run', '--evidence-limit', '1'],
        ):
            with self.subTest(flags=flags):
                result = run_captured([sys.executable, str(ROOT / 'Scripts/cleanup-outputs.py'), *flags])
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn('error:', result.stderr)
                self.assertFalse(receipt.parent.exists())

    def test_release_receipt_records_selected_scope_and_can_be_reused(self):
        from script_test_support import load_script
        cli = load_script('cleanup_outputs_test', 'cleanup-outputs.py')
        receipt = self.root / 'receipt.json'
        args = ['cleanup-outputs.py', '--dry-run', '--release-duplicates-only', '--receipt', str(receipt)]
        for flags, expected in (([], 'one-verified-release-duplicate'),
                                (['--all-release-duplicates'], 'all-verified-release-duplicates'),
                                ([], 'one-verified-release-duplicate')):
            with patch.object(sys, 'argv', args + flags), patch.object(cli, 'ROOT', self.root):
                cli.main()
            self.assertEqual(json.loads(receipt.read_text())['policy'], expected)

    def test_shared_build_cleanup_respects_producer_and_unmanaged_processes(self):
        primary = self.output('.DerivedData/Build/Intermediates.noindex/object', age=2 * 86400)
        primary_product = self.output('.DerivedData/Build/Products/app', age=2 * 86400)
        device = self.output('.DerivedData/Device/Build/Intermediates.noindex/object', age=2 * 86400)
        symbols = self.output('.DerivedData/Device/Build/Products/app.dSYM/symbol', age=2 * 86400)
        for file in (primary, primary_product, device, symbols):
            for parent in file.parents:
                if parent == self.root: break
                os.utime(parent, (0, 0))
        lease = self.root / '.DerivedData/.active-build/fixture.slot'
        lease.parent.mkdir(parents=True)
        lease.write_text('123 build')
        with patch.object(retention, 'process_snapshot', return_value=self.processes), \
             patch.object(retention.subprocess, 'run', return_value=subprocess.CompletedProcess('lsof', 1, '', '')):
            self.assertEqual(retention.cleanup(self.root, apply=True, intermediates_only=True,
                                               products=True, now=self.now, verbose=False)[0], 0)
            self.assertTrue(all(path.exists() for path in (primary, primary_product, device, symbols)))
            lease.unlink()
            with patch.object(retention, 'unmanaged_build_active', return_value=True):
                self.assertEqual(retention.cleanup(self.root, apply=True, intermediates_only=True,
                                                   products=True, now=self.now, verbose=False)[0], 0)
            with patch.object(retention, 'unmanaged_build_active', return_value=False):
                self.assertEqual(retention.cleanup(self.root, apply=True, intermediates_only=True,
                                                   products=True, now=self.now, verbose=False)[0], 4)
        self.assertFalse(symbols.exists())

    def test_nested_package_and_host_scratch_expire_without_touching_products_or_evidence(self):
        old = [self.output(name, age=2 * 86400) for name in (
            '.DerivedData/runs/agent-1/packages/BattleEngine/Build/Intermediates.noindex/object',
            '.DerivedData/runs/agent-1/host/BattleEngine/out/Intermediates.noindex/object')]
        products = self.output('.DerivedData/runs/agent-1/packages/BattleEngine/Build/Products/compiled', age=2 * 86400)
        evidence = self.output('.DerivedData/runs/agent-1/TestResults/unique.trace', age=2 * 86400)
        for file in old:
            for parent in file.parents:
                if parent == self.root / '.DerivedData/runs': break
                os.utime(parent, (0, 0))
        with patch.object(retention, 'process_snapshot', return_value=self.processes), \
             patch.object(retention.subprocess, 'run', return_value=subprocess.CompletedProcess('lsof', 1, '', '')):
            self.assertEqual(retention.cleanup(self.root, apply=True, intermediates_only=True,
                                               now=self.now, verbose=False)[0], 2)
        self.assertTrue(all(not file.exists() for file in old))
        self.assertTrue(products.exists())
        self.assertTrue(evidence.exists())

    def test_opt_in_agent_products_expire_without_touching_evidence(self):
        native = self.output('.DerivedData/runs/agent-1/host/BattleEngine/out/Products/native', age=2 * 86400)
        ios = self.output('.DerivedData/runs/agent-1/packages/BattleEngine/Build/Products/ios', age=2 * 86400)
        evidence = self.output('.DerivedData/runs/agent-1/TestResults/failure.trace', age=2 * 86400)
        for file in (native, ios):
            for parent in file.parents:
                if parent == self.root / '.DerivedData/runs': break
                os.utime(parent, (0, 0))
        with patch.object(retention, 'process_snapshot', return_value=self.processes), \
             patch.object(retention.subprocess, 'run', return_value=subprocess.CompletedProcess('lsof', 1, '', '')):
            self.assertEqual(retention.cleanup(self.root, apply=True, intermediates_only=True,
                                               products=True, now=self.now, verbose=False)[0], 2)
        self.assertFalse(native.exists())
        self.assertFalse(ios.exists())
        self.assertTrue(evidence.exists())

    def test_package_and_local_release_caches_expire_on_their_own_windows(self):
        package = [self.output(f'.DerivedData/packages/BattleEngine/Build/{name}/file', age=2 * 86400)
                   for name in ('Products', 'Intermediates.noindex')]
        release = [self.output(f'.DerivedData/local-release/{name}/file', age=2 * 86400)
                   for name in ('Build/Products', 'ModuleCache.noindex', 'packages/BattleEngine/Build/Products')]
        kept = [self.output(name, age=9 * 86400) for name in (
            '.DerivedData/packages/BattleEngine/TestResults/failure.trace',
            '.DerivedData/local-release/TestResults/failure.trace',
            '.DerivedData/local-release/SourcePackages/checkout')]
        for file in (*package, *release):
            os.utime(file.parent, (0, 0))
        def clean(now, active=False):
            with patch.object(retention, 'process_snapshot', return_value=self.processes), \
                 patch.object(retention, 'unmanaged_build_active', return_value=active), \
                 patch.object(retention.subprocess, 'run', return_value=subprocess.CompletedProcess('lsof', 1, '', '')):
                return retention.cleanup(self.root, apply=True, intermediates_only=True, products=True,
                                         now=now, verbose=False)[0]
        self.assertEqual(clean(self.now, active=True), 0)
        self.assertEqual(clean(self.now), 2)
        self.assertTrue(all(file.exists() for file in release))
        self.assertEqual(clean(self.now + 2 * 86400), 3)
        self.assertFalse(any(file.exists() for file in (*package, *release)))
        self.assertTrue(all(file.exists() for file in kept))

    def test_interrupted_product_retirement_leaves_no_reusable_partial_tree(self):
        product = self.output('.DerivedData/runs/agent-1/packages/BattleEngine/Build/Products/ios', age=2 * 86400)
        original = product.parent
        with patch.object(retention.shutil, 'rmtree', side_effect=SystemExit(143)):
            with self.assertRaises(SystemExit):
                retention.remove_products(original, self.root)
        self.assertFalse(original.exists())
        retired = retention.retired_product_paths(self.root)
        self.assertEqual(len(retired), 1)
        self.assertTrue((retired[0] / 'Products/ios').exists())
        for path in [retired[0], *retired[0].rglob('*')]:
            os.utime(path, (self.now - 2 * 86400,) * 2)
        with patch.object(retention, 'process_snapshot', return_value=self.processes), \
             patch.object(retention.subprocess, 'run', return_value=subprocess.CompletedProcess('lsof', 1, '', '')):
            self.assertEqual(retention.cleanup(self.root, apply=True, intermediates_only=True,
                                               products=True, now=self.now, verbose=False)[0], 1)
        self.assertFalse(retired[0].exists())

    def test_intermediate_only_cleanup_preserves_products_and_unique_evidence(self):
        old = self.output('.DerivedData/runs/old/Build/Intermediates.noindex/object.o', age=4 * 86400)
        kept = self.output('.DerivedData/runs/pinned/Build/Intermediates.noindex/object.o', age=4 * 86400)
        self.output('.DerivedData/runs/pinned/' + retention.KEEP, age=4 * 86400)
        product = self.output('.DerivedData/runs/old/Build/Products/App.app/binary', age=4 * 86400)
        evidence = self.output('.DerivedData/runs/old/TestResults/failure.trace', age=4 * 86400)
        warm = self.output('.DerivedData/CompilationCache.noindex/data.v1', age=4 * 86400)
        for file in [old, kept]:
            for parent in file.parents:
                if parent == self.root: break
                os.utime(parent, (0, 0))
        receipt = self.root / 'nested/cleanup.json'
        with patch.object(retention, 'process_snapshot', return_value=self.processes), \
             patch.object(retention.subprocess, 'run', return_value=subprocess.CompletedProcess('lsof', 1, '', '')):
            retention.cleanup(self.root, apply=False, intermediates_only=True, receipt=receipt, now=self.now, verbose=False)
            self.assertTrue(old.exists())
            self.assertEqual(len(json.loads(receipt.read_text())['decisions']), 1)
            retention.cleanup(self.root, apply=True, intermediates_only=True, receipt=receipt, now=self.now, verbose=False)
        self.assertFalse(old.exists())
        self.assertTrue(all(file.exists() for file in [kept, product, evidence, warm]))
        self.assertEqual(json.loads(receipt.read_text())['decisions'][0]['action'], 'removed')

    def test_unknown_receipt_is_preserved_before_any_cleanup(self):
        receipt = self.output('user-receipt.json', content='unique investigation')
        with self.assertRaises(ValueError):
            retention.cleanup(self.root, apply=True, intermediates_only=True, receipt=receipt,
                              now=self.now, verbose=False)
        self.assertEqual(receipt.read_text(), 'unique investigation')

    def test_legacy_swiftpm_cache_expires_after_one_day_without_touching_sources(self):
        old = self.output('Packages/TrinketCore/.build/debug/product', age=2 * 86400)
        source = self.output('Packages/TrinketCore/Sources/source.swift', age=4 * 86400)
        recent = self.output('Packages/BattleEngine/.build/debug/BalanceSweepCLI', age=86399)
        for path in (old, recent):
            for parent in (path.parent, path.parents[1]):
                os.utime(parent, (0, 0))
        with patch.object(retention.subprocess, 'run', return_value=subprocess.CompletedProcess('lsof', 1, '', '')):
            self.assertEqual(self.clean()[0], 1)
        self.assertFalse(old.exists())
        self.assertTrue(source.exists())
        self.assertTrue(recent.exists())

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.now = float(int(time.time()))
        self.processes = {123: ('Mon Oct 5 00:00:00 2026', 'fixture worker')}

    def output(self, name, age=86400, content='evidence'):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        os.utime(path, (self.now - age, self.now - age))
        return path

    def clean(self, apply=True, experiments=False):
        with patch.object(retention, 'process_snapshot', return_value=self.processes):
            return retention.cleanup(self.root, apply=apply, experiments=experiments,
                                     now=self.now, receipts_dir=self.root / 'receipts', verbose=False)

    def test_dry_run_boundary_preserves_caches_source_and_release_state(self):
        expired = self.output('.DerivedData/HandoffResults/expired.log')
        fresh = self.output('.DerivedData/HandoffResults/fresh.log', age=86399)
        preserved = [self.output(name) for name in (
            'Packages/BattleEngine/Sources/source.swift', '.DerivedData/Build/product',
            '.DerivedData/packages/BattleEngine/Build/product',
            '.DerivedData/runs/agent-1/Build/product', '.tools/swiftlint',
            '.DerivedData/testflight/deployment/receipt.json',
            '.DerivedData/testflight/deployment/artifacts/Trinket.xcarchive/product')]
        self.assertEqual(self.clean(apply=False)[0], 1)
        self.assertTrue(expired.exists())
        self.assertEqual(self.clean()[0], 1)
        self.assertFalse(expired.exists())
        self.assertTrue(fresh.exists())
        self.assertTrue(all(path.exists() for path in preserved))

    def test_symlink_roots_children_and_escaping_controls_cannot_delete_source(self):
        source = self.output('authored/source.txt')
        directory = self.root / '.DerivedData/HandoffResults'
        directory.mkdir(parents=True)
        (directory / 'escape').symlink_to(source.parent, target_is_directory=True)
        self.clean()
        self.assertTrue(source.exists())
        self.assertFalse(retention.managed_path(directory / 'escape/source.txt', self.root))
        self.assertFalse(retention.managed_path(self.root.parent / 'outside', self.root))
        self.assertFalse(retention.managed_path(self.root / '.DerivedData/Build/product', self.root))
        nested = directory / 'nested'
        nested.mkdir()
        (nested / 'escape').symlink_to(source)
        os.utime(nested / 'escape', (0, 0), follow_symlinks=False)
        os.utime(nested, (0, 0))
        self.clean()
        self.assertTrue(source.exists())
        self.assertFalse(nested.exists())

    def test_owner_identity_keep_release_and_unknown_owner_protect_output(self):
        path = self.output('.DerivedData/HandoffResults/run/log', age=90000)
        folder = path.parent
        os.utime(folder, (0, 0))
        owner = folder / retention.OWNER
        write_json(owner, {'pid': 123, 'started': self.processes[123][0]})
        self.clean()
        self.assertTrue(path.exists())
        # PID reuse is not the same invocation; its obsolete output can expire.
        write_json(owner, {'pid': 123, 'started': 'different start'})
        keep = folder / retention.KEEP
        keep.touch()
        self.clean()
        self.assertTrue(path.exists())
        keep.unlink()
        owner.write_text('broken owner')
        self.clean()
        self.assertTrue(path.exists())
        owner.unlink()
        os.utime(folder, (0, 0))
        self.clean()
        self.assertFalse(path.exists())

    def test_active_lease_and_failed_process_snapshot_fail_closed(self):
        path = self.output('.DerivedData/HandoffResults/old.log')
        slot = self.root / '.DerivedData/.active-sim/agent-1.slot'
        slot.parent.mkdir()
        slot.write_text('123 fixture lease')
        self.clean()
        self.assertTrue(path.exists())
        with patch.object(retention, 'process_snapshot', side_effect=subprocess.CalledProcessError(1, 'ps')):
            with self.assertRaises(subprocess.CalledProcessError):
                retention.cleanup(self.root, apply=True)
        self.assertTrue(path.exists())

    def test_transient_process_timeout_retries_without_losing_owner_protection(self):
        path = self.output('.DerivedData/HandoffResults/run/log', age=90000)
        owner = path.parent / retention.OWNER
        write_json(owner, {'pid': 123, 'started': self.processes[123][0]})
        timeout = subprocess.TimeoutExpired('ps', 10)
        snapshot = subprocess.CompletedProcess('ps', 0, '123 Mon Oct 5 00:00:00 2026 fixture worker\n', '')
        with patch.object(retention.subprocess, 'run', side_effect=[timeout, snapshot]) as command:
            retention.cleanup(self.root, apply=True, now=self.now, receipts_dir=self.root / 'receipts', verbose=False)
        self.assertEqual(command.call_count, 2)
        self.assertTrue(path.exists())
        for failure, expected in ((subprocess.TimeoutExpired('ps', 30), subprocess.TimeoutExpired),
                                  (subprocess.CompletedProcess('ps', 0, '', ''), ValueError)):
            with patch.object(retention.subprocess, 'run', side_effect=[timeout, failure]):
                with self.assertRaises(expected):
                    retention.cleanup(self.root, apply=True, now=self.now, receipts_dir=self.root / 'receipts', verbose=False)
            self.assertTrue(path.exists())

    def test_expire_raw_failures_individually_and_only_opt_in_experiments(self):
        old = self.output('.DerivedData/TestResults/raw/old.log')
        new = self.output('.DerivedData/TestResults/raw/current.log', age=1)
        experiment = self.output('.DerivedData/cpu-optimization-compile/Build/product', age=90000)
        # Rehoming a checkout refreshes directory dates without creating a build.
        os.utime(experiment.parent.parent, (self.now, self.now))
        self.clean()
        self.assertFalse(old.exists())
        self.assertTrue(new.exists())
        self.assertTrue(experiment.exists())
        with patch.object(retention.subprocess, 'run', return_value=subprocess.CompletedProcess('lsof', 0, 'open', '')):
            self.clean(experiments=True)
        self.assertTrue(experiment.exists())
        self.clean(experiments=True)
        self.assertFalse(experiment.exists())

    def test_mixed_timing_dates_and_legacy_entries_do_not_rejuvenate(self):
        date = lambda value: datetime.fromtimestamp(value, timezone.utc).isoformat()
        entries = [{'run': 'expired', 'recorded_at': date(self.now - 86400)},
                   {'run': 'current', 'recorded_at': date(self.now - 100)}, {'run': 'legacy'}]
        path = self.output('.DerivedData/TestResults/timing-log.jsonl', age=100,
                           content='\n'.join(json.dumps(e) for e in entries)+'\n')
        self.clean(apply=False)
        self.assertEqual(len(path.read_text().splitlines()), 3)
        self.clean()
        retained = [json.loads(line) for line in path.read_text().splitlines()]
        self.assertEqual([e['run'] for e in retained], ['current', 'legacy'])
        self.assertIn('recorded_at', retained[1])
        retention.update_timing(path, entry={'run': 'next', 'recorded_at': date(self.now + 86400)}, now=self.now + 86400)
        self.assertEqual([json.loads(line)['run'] for line in path.read_text().splitlines()], ['next'])

    def test_begin_finish_preserves_comparison_and_failure_but_removes_success(self):
        for status, comparison, survives in ((0, False, False), (1, False, True), (0, True, True)):
            path = self.output(f'.DerivedData/HandoffResults/run-{status}-{comparison}/log', age=1).parent
            with patch.object(retention, 'process_snapshot', return_value=self.processes):
                retention.begin(path, self.root, 123)
                with self.assertRaisesRegex(ValueError, 'live owner'):
                    retention.begin(path, self.root, 123)
                retention.finish(path, self.root, 123, status, comparison=comparison)
            self.assertEqual(path.exists(), survives)

    def test_begin_preserves_live_foreign_owner_outside_process_snapshot(self):
        path = self.output('.DerivedData/HandoffResults/foreign/log').parent
        owner = path / retention.OWNER
        write_json(owner, {'pid': 456, 'started': 'Mon Oct 5 01:00:00 2026'})
        original = owner.read_bytes()
        with patch.object(retention, 'process_snapshot', return_value=self.processes), \
             patch.object(retention, 'process_alive', return_value=True) as alive:
            with self.assertRaisesRegex(ValueError, 'live owner'):
                retention.begin(path, self.root, 123)
        alive.assert_called_once_with(456)
        self.assertEqual(owner.read_bytes(), original)

    def test_begin_recovers_proven_dead_owner_outside_process_snapshot(self):
        path = self.output('.DerivedData/HandoffResults/dead/log').parent
        owner = path / retention.OWNER
        write_json(owner, {'pid': 456, 'started': 'Mon Oct 5 01:00:00 2026'})
        with patch.object(retention, 'process_snapshot', return_value=self.processes), \
             patch.object(retention, 'process_alive', return_value=False) as alive:
            retention.begin(path, self.root, 123)
        alive.assert_called_once_with(456)
        self.assertEqual(json.loads(owner.read_text()), {'pid': 123, 'started': self.processes[123][0]})

    def test_begin_preserves_ambiguous_owner_markers(self):
        path = self.output('.DerivedData/HandoffResults/unknown/log').parent
        owner = path / retention.OWNER
        identities = [
            {'pid': 0, 'started': 'unknown'}, {'pid': -1, 'started': 'unknown'},
            {'pid': 456, 'started': ''}, {'pid': 456, 'started': '  '},
            {'pid': True, 'started': 'unknown'}, {'started': 'unknown'}, [], 'broken owner',
        ]
        for identity in identities:
            with self.subTest(identity=identity):
                write_json(owner, identity)
                original = owner.read_bytes()
                with patch.object(retention, 'process_snapshot', return_value=self.processes), \
                     patch.object(retention, 'process_alive') as alive:
                    with self.assertRaisesRegex(ValueError, 'unknown owner'):
                        retention.begin(path, self.root, 123)
                alive.assert_not_called()
                self.assertEqual(owner.read_bytes(), original)

    def test_staged_diagnostics_survive_cleanup_and_aliases_cannot_target_results_root(self):
        from script_test_support import load_script
        maintenance = load_script('retention_maintenance', 'diagnostic_maintenance.py')
        # Deployment's live lock must not govern this temporary retention fixture.
        fixture_root = patch('internal.cli.ROOT', self.root.resolve())
        fixture_root.start()
        self.addCleanup(fixture_root.stop)
        results = self.root / 'TestResults'
        bundle = results / 'passed.xcresult'
        bundle.mkdir(parents=True)
        (bundle / 'result').write_text('passed result')
        manifest = results / 'passed-invocation.json'
        write_json(manifest, {'status': 'passed', 'exit_code': 0, 'result_bundle': str(bundle)})
        (results / 'ci-diagnostics.json').write_text('{"category":"unknown"}')
        staged = self.root / 'staged'
        maintenance.stage(results, staged)
        keep = bundle / retention.KEEP
        keep.touch()
        maintenance.cleanup(results, False)
        self.assertTrue(bundle.exists())
        keep.unlink()
        maintenance.cleanup(results, False)
        self.assertFalse(bundle.exists())
        self.assertEqual((staged / 'passed.xcresult/result').read_text(), 'passed result')
        self.assertIsNone(maintenance.artifact_path(str(results), results.resolve()))
        self.assertIsNone(maintenance.artifact_path(str(results.resolve()), results))
        orphan = results / 'raw/orphan.log'
        orphan.parent.mkdir()
        orphan.write_text('crashed run')
        os.utime(orphan, (0, 0))
        pin = retention.marker(orphan, retention.KEEP)
        pin.touch()
        maintenance.cleanup(results, False)
        self.assertTrue(orphan.exists())
        pin.unlink()
        maintenance.cleanup(results, False)
        self.assertTrue(orphan.exists())
        review = json.loads((results / '.retention-review.json').read_text())
        self.assertFalse(review['permanent_deletion_approved'])
        self.assertEqual(review['candidates'][0]['path'], str(orphan))
        self.assertEqual(review['reclaimed_bytes'], 0)

    def test_guidance_receipts_only_expire_for_this_repository(self):
        owned = self.output('receipts/trinket-agent-owned.json', content=json.dumps({'root': str(self.root.resolve())}))
        other = self.output('receipts/trinket-agent-other.json', content=json.dumps({'root': str(self.root.parent)}))
        self.clean()
        self.assertFalse(owned.exists())
        self.assertTrue(other.exists())

    def test_shell_lifecycle_keeps_exit_code_and_finishes_after_consumers(self):
        root = self.make_repo_fixture(str(self.root), ('Scripts/lib/output-retention.sh',))
        for status in (0, 7):
            path = root / f'.DerivedData/HandoffResults/case-{status}'
            command = '''source Scripts/lib/output-retention.sh
trap 'printf "%s\\n" "$?" > "$1.original-status"' EXIT
mkdir -p "$1"
trinket_output_retention_begin "$1"
trinket_dir_lock_acquire "$1.lock" 1
trinket_dir_lock_chain_trap 'printf "%s\\n" "$?" >> "$1.consumer-status"; test -d "$1"'
trinket_dir_lock_chain_trap 'printf "%s\\n" "$?" >> "$1.consumer-status"; test -d "$1"'
echo complete > "$1/output.log"
test -f "$1/output.log"
exit "$2"
'''
            result = run_captured(
                ['bash', '-c', command, '_', str(path), str(status)], cwd=root, env={**os.environ, 'TRINKET_CLEANUP_TEST_ARTIFACTS': '1', 'TRINKET_KEEP_REPORTS': '0'}
            )
            self.assertEqual(result.returncode, status, result.stdout + result.stderr)
            self.assertEqual(path.exists(), status != 0, result.stdout + result.stderr)
            self.assertFalse(path.with_name(path.name + '.lock').exists())
            self.assertEqual(path.with_name(path.name + '.consumer-status').read_text().splitlines(), [str(status)])
            self.assertEqual(path.with_name(path.name + '.original-status').read_text().strip(), str(status))

    def test_expired_run_cache_preserves_active_recent_kept_and_shared_state(self):
        old = self.output('.DerivedData/runs/old/Build/Intermediates.noindex/product', age=2 * 86400)
        recent = self.output('.DerivedData/runs/recent/Build/Intermediates.noindex/product', age=86399)
        kept = self.output('.DerivedData/runs/kept/Build/Intermediates.noindex/product', age=2 * 86400)
        evidence = self.output('.DerivedData/runs/old/investigation/unique.trace', age=2 * 86400)
        product = self.output('.DerivedData/runs/old/Build/Products/app', age=2 * 86400)
        (kept.parents[2] / retention.KEEP).touch()
        for path in (old, recent, kept):
            for parent in path.parents:
                if parent == self.root / '.DerivedData/runs':
                    break
                os.utime(parent, (0, 0))
        with patch.object(retention.subprocess, 'run', return_value=subprocess.CompletedProcess('lsof', 1, '', '')):
            eligible = self.clean(apply=False)
            self.assertEqual(eligible[0], 1)
            self.assertTrue(old.exists())
            self.clean()
        self.assertFalse(old.exists())
        self.assertTrue(recent.exists())
        self.assertTrue(kept.exists())
        self.assertTrue(evidence.exists())
        self.assertTrue(product.exists())

    def test_old_run_cache_rejects_live_lease_and_unknown_open_file_inventory(self):
        old = self.output('.DerivedData/runs/old/Build/Intermediates.noindex/product', age=4 * 86400)
        for parent in (old.parent, old.parents[1], old.parents[2]):
            os.utime(parent, (0, 0))
        slot = self.root / '.DerivedData/.active-sim/agent-1.slot'
        slot.parent.mkdir()
        slot.write_text('123 fixture lease')
        self.clean()
        self.assertTrue(old.exists())
        slot.unlink()
        lock = slot.parent / '.sim-lifecycle.lock'
        lock.mkdir()
        self.clean()
        self.assertTrue(old.exists())
        lock.rmdir()
        with patch.object(retention.subprocess, 'run', return_value=subprocess.CompletedProcess('lsof', 2, '', 'unavailable')):
            self.clean()
        self.assertTrue(old.exists())

    def test_opt_in_products_expire_hosted_products_and_localization_ci(self):
        hosted_old = self.output('.DerivedData/HostedProducts/deadbeef/Trinket.app/binary', age=2 * 86400)
        hosted_recent = self.output('.DerivedData/HostedProducts/cafebabe/Trinket.app/binary', age=3600)
        hosted_kept = self.output('.DerivedData/HostedProducts/12345678/Trinket.app/binary', age=2 * 86400)
        loc_old = self.output('.DerivedData/LocalizationCI/cache.dat', age=2 * 86400)
        (hosted_kept.parents[1] / retention.KEEP).touch()
        for path in (hosted_old, hosted_kept, loc_old):
            for parent in path.parents:
                if parent in (self.root / '.DerivedData/HostedProducts', self.root / '.DerivedData'):
                    break
                os.utime(parent, (0, 0))
        with patch.object(retention, 'process_snapshot', return_value=self.processes), \
             patch.object(retention.subprocess, 'run', return_value=subprocess.CompletedProcess('lsof', 1, '', '')):
            self.assertEqual(retention.cleanup(self.root, apply=True, intermediates_only=True,
                                               products=True, now=self.now, verbose=False)[0], 2)
        self.assertFalse(hosted_old.exists())
        self.assertFalse(loc_old.exists())
        self.assertTrue(hosted_recent.exists())
        self.assertTrue(hosted_kept.exists())


if __name__ == '__main__':
    unittest.main()
