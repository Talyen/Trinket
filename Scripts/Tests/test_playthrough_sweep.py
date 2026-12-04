"""Regression checks for playthrough evidence and report acceptance."""

import copy
import hashlib
import json
from pathlib import Path
import plistlib
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from script_test_support import load_script, write_json, temporary_path

MODULE = load_script("playthrough_sweep", "playthrough_sweep.py")


class PlaythroughSweepTests(unittest.TestCase):
    def test_dirty_hash_tracks_untracked_names_modes_and_link_targets(self):
        with temporary_path() as parent:
            root = parent / 'checkout'
            root.mkdir()
            def git(*args):
                return subprocess.check_output(['git', '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                                                '-c', 'commit.gpgsign=false', '-c', 'core.hooksPath=/dev/null', *args], cwd=root)
            git('init', '-q')
            tracked = root / 'tracked'
            tracked.write_bytes(b'original')
            git('add', 'tracked')
            git('commit', '-qm', 'baseline')
            tracked.write_bytes(b'changed')
            tracked_only = hashlib.sha256(git('diff', '--binary', 'HEAD')).hexdigest()
            self.assertEqual(MODULE.dirty_sha256(root), tracked_only)

            file = root / 'a\tb\nc'
            file.write_bytes(b'payload')
            first = MODULE.dirty_sha256(root)
            self.assertNotEqual(first, tracked_only)
            file.write_bytes(b'edited')
            self.assertNotEqual(MODULE.dirty_sha256(root), first)
            file.write_bytes(b'payload')
            file.chmod(0o755)
            self.assertNotEqual(MODULE.dirty_sha256(root), first)
            file.unlink()

            target = parent / 'outside'
            link = root / 'link'
            link.symlink_to(target)
            dangling = MODULE.dirty_sha256(root)
            self.assertNotEqual(dangling, tracked_only)
            target.write_bytes(b'external')
            self.assertEqual(MODULE.dirty_sha256(root), dangling)
            link.unlink()
            link.symlink_to(parent / 'other')
            self.assertNotEqual(MODULE.dirty_sha256(root), dangling)

    def test_timeout_cleanup_preserves_reused_pid_and_reaps_vanished_process_group(self):
        process = Mock(pid=100)
        process.wait.side_effect = [MODULE.subprocess.TimeoutExpired('fixture', 10), 0]
        with patch.object(MODULE, 'process_identity', return_value='new owner'), \
                patch.object(MODULE.os, 'kill') as kill, \
                patch.object(MODULE.os, 'killpg', side_effect=[None, ProcessLookupError]):
            MODULE.stop_worker(process, (200, 'old owner'))
        kill.assert_not_called()
        self.assertEqual(process.wait.call_count, 2)

    def test_batch_keeps_independent_evidence_and_rejects_partial_or_failed_invocations(self):
        with tempfile.TemporaryDirectory() as temporary:
            args = SimpleNamespace(output=Path(temporary), scenarios=3, seed=101, seed_stride=2,
                                   horizon=10, full_access=True, mode="contracts", policy="setupAware-v1",
                                   hero="knight", companion="wolf")
            def invoke(*unused, **kwargs):
                requests = kwargs['careers']
                self.assertEqual([request['seed'] for request in requests], [101, 103, 105])
                self.assertEqual(len({request['output'] for request in requests}), 3)
                for request in requests[:2]:
                    folder = Path(request['output'])
                    folder.mkdir(exist_ok=True)
                    write_json(folder / 'summary.json', dict(termination='completedObjective'))
                    (folder / 'worker-wall-seconds.txt').write_text('2.5')
                    write_json(
                        folder / 'scenario.json',
                        dict(worldSeed=request['seed'], attempts=10, fullAccess=True, mode='contracts', policy='setupAware-v1', heroID='knight', companionID='wolf'),
                    )
                return dict(exitCode=0, processWallSeconds=12)
            with patch.object(MODULE, 'worker', side_effect=invoke):
                results = MODULE.batch_workers(args, Path('unused'))
            self.assertEqual([row['exitCode'] for row in results], [0, 0, 1])
            self.assertEqual(results[-1]['termination'], 'missingWorkerResult')
            self.assertEqual(results[0]['scenarioManifest']['worldSeed'], 101)
            self.assertEqual(results[0]['careerBodySeconds'], 2.5)
            self.assertNotIn('processWallSeconds', results[0])
            self.assertNotIn('careerBodySeconds', results[-1])
            elapsed = args.output / 'career-0001/worker-wall-seconds.txt'
            for text in ('', 'truncated', '-1', 'NaN', 'inf', '0'):
                with self.subTest(elapsed=text), patch.object(MODULE, 'worker', return_value=dict(exitCode=0, processWallSeconds=12)):
                    elapsed.write_text(text)
                    rows = MODULE.batch_workers(args, Path('unused'))
                    self.assertEqual(rows[0]['exitCode'], 0)
                    self.assertEqual(rows[1]['exitCode'], 0 if text == '0' else 1)
                    self.assertEqual(rows[1].get('careerBodySeconds'), 0.0 if text == '0' else None)
            write_json(args.output / 'career-0000/scenario.json', dict(worldSeed=999))
            with patch.object(MODULE, 'worker', return_value=dict(exitCode=0, processWallSeconds=12)):
                mismatched = MODULE.batch_workers(args, Path('unused'))
            self.assertEqual(mismatched[0]['exitCode'], 1)
            self.assertEqual(mismatched[0]['termination'], 'workerFailure')
            with patch.object(MODULE, 'worker', return_value=dict(exitCode=124, processWallSeconds=180)):
                failed = MODULE.batch_workers(args, Path('unused'))
            self.assertTrue(all(row['exitCode'] == 124 for row in failed))

    def test_stalled_batch_stops_owned_worker_at_the_current_career_deadline(self):
        with temporary_path() as root:
            folder = root / 'batch'
            folder.mkdir()
            (folder / 'active-career.txt').write_text('0')
            (folder / 'worker-pid.txt').write_text('321')
            args = SimpleNamespace(output=root, seed=101, horizon=10, full_access=True,
                                   mode='contracts', policy='setupAware-v1', hero='knight', companion='wolf',
                                   scenario=None, timeout=180, crash_proof=False, destination='fixture')
            process = Mock()
            process.poll.return_value = None
            with patch.object(MODULE, 'configure_worker'), patch.object(MODULE.subprocess, 'Popen', return_value=process), \
                    patch.object(MODULE, 'process_identity', return_value='owned-start-time'), \
                    patch.object(MODULE.time, 'monotonic', side_effect=[0, 1, 181, 182]), \
                    patch.object(MODULE, 'stop_worker') as stop:
                result = MODULE.worker(args, root / 'unused', 'batch', operation='batch', careers=[{}, {}])
            self.assertEqual(result['exitCode'], 124)
            self.assertEqual(result['termination'], 'watchdogTimeout')
            stop.assert_called_once_with(process, (321, 'owned-start-time'))

    def test_coverage_portfolio_keeps_all_modes_seeds_policies_and_rejects_missing_evidence(self):
        with tempfile.TemporaryDirectory() as temporary:
            args = SimpleNamespace(output=Path(temporary), scenarios=1, seed=42, seed_stride=1,
                                   horizon=10, full_access=True, mode='campaign', policy='greedy-v1',
                                   hero='knight', companion='wolf', coverage_portfolio=True)
            def invoke(*unused, **kwargs):
                requests = kwargs['careers']
                self.assertEqual(len(requests), 20)
                self.assertEqual(len({row['output'] for row in requests}), 20)
                self.assertEqual({(row['mode'], row['seed'], row['policy']) for row in requests},
                                 {(mode, seed, 'random-v1' if seed % 2 == 0 else 'setupAware-v1')
                                  for mode in ('campaign', 'contracts', 'labyrinth', 'spires')
                                  for seed in (101, 102, 103, 104, 105)})
                for request in requests[:-1]:
                    folder = Path(request['output'])
                    folder.mkdir()
                    write_json(folder / 'summary.json', dict(termination='completedObjective'))
                    (folder / 'worker-wall-seconds.txt').write_text('1')
                    manifest = dict(worldSeed=request['seed'], attempts=10, fullAccess=True,
                                    mode=request['mode'], policy=request['policy'], heroID='knight', companionID='wolf')
                    write_json(folder / 'scenario.json', manifest)
                return dict(exitCode=0, processWallSeconds=30)
            with patch.object(MODULE, 'worker', side_effect=invoke) as worker:
                rows = MODULE.batch_workers(args, Path('unused'))
            worker.assert_called_once()
            self.assertEqual(sum(row['exitCode'] == 0 for row in rows), 19)
            self.assertEqual(rows[-1]['termination'], 'missingWorkerResult')
            self.assertEqual(rows[-1]['worker'], 'spires-105')
            args.products, args.destination = Path(temporary), 'fixture'
            (args.products / 'template.xctestrun').touch()
            args.output = Path(temporary) / 'portfolio'
            args.batch, args.scenario, args.crash_proof = True, None, False
            args.replay_bundle, args.baseline = None, None
            with patch.object(MODULE, 'worker', side_effect=invoke), patch.object(MODULE, 'identity', return_value={}):
                self.assertEqual(MODULE.run_sweep(args), 1)
            reports = list(args.output.glob('*/report.json'))
            self.assertEqual(len(reports), 8)
            for report_path in reports:
                report = json.loads(report_path.read_text())
                self.assertEqual(report['planned'], 2 if report['policy'] == 'random-v1' else 3)
                for row in report['workers']:
                    self.assertEqual((row['mode'], row['policy']), (report['mode'], report['policy']))
                    self.assertTrue(row['worker'].startswith(report['mode'] + '-'))
                    self.assertEqual(row['seed'] % 2 == 0, report['policy'] == 'random-v1')
            incomplete = args.output / 'spires-setupAware-v1'
            analysis = json.loads((incomplete / 'report-agent.json').read_text())
            timings = analysis['metrics']['workerMetrics']['careerBodySeconds']
            self.assertEqual((timings['min'], timings['mean']), (1.0, 1.0))
            self.assertIn('<td>Unavailable</td>', (incomplete / 'report.html').read_text())

    def test_worker_configuration_relocates_products_and_passes_request(self):
        with temporary_path() as root:
            template = root / "template.xctestrun"
            template.write_bytes(plistlib.dumps({"TestConfigurations": [{"TestTargets": [{
                "TestBundlePath": "__TESTROOT__/Debug/bundle.xctest"}]}]}))
            output = root / "worker.xctestrun"
            request = root / "request.json"
            MODULE.configure_worker(template, request, output)
            target = plistlib.loads(output.read_bytes())["TestConfigurations"][0]["TestTargets"][0]
            self.assertEqual(target["TestBundlePath"], str(root / "Debug/bundle.xctest"))
            self.assertEqual(target["EnvironmentVariables"]["TRINKET_PLAYTHROUGH_REQUEST"], str(request))
            self.assertFalse(target["ParallelizationEnabled"])

    def test_uncertainty_uses_careers_and_handles_empty_population(self):
        self.assertIsNone(MODULE.wilson(0, 0))
        single = MODULE.wilson(1, 1)
        self.assertAlmostEqual(single["interval95"][0], 0.2065493144)
        self.assertAlmostEqual(single["interval95"][1], 1)

    def test_report_keeps_incomplete_and_zero_milestones(self):
        with tempfile.TemporaryDirectory() as temporary:
            args = SimpleNamespace(output=Path(temporary), scenarios=2, horizon=2,
                                   full_access=False, mode="campaign", policy="greedy-v1", hero="knight", companion="wolf",
                                   baseline=None, crash_proof=False, replay_bundle=None)
            workers = [dict(worker="first", seed=42, termination="completedObjective", exitCode=0,
                            outcomes=["victory", "defeat"], processWallSeconds=1.0),
                       dict(worker="second", seed=43, termination="budgetExhaustion", exitCode=65,
                            outcomes=["defeat"], processWallSeconds=2.0)]
            result = MODULE.report(args, workers, {})
            self.assertEqual((result["planned"], result["completed"], result["incomplete"]), (2, 1, 1))
            self.assertEqual(result["careersWithVictory"]["careers"], 1)
            self.assertIn("0 / 0 / 0", (args.output / "report.html").read_text())
            agent_report = json.loads((args.output / "report-agent.json").read_text())
            self.assertEqual(agent_report["verdict"], "incomplete-run")
            self.assertIn("insights", agent_report)
            self.assertNotIn("workers", agent_report)
            self.assertFalse(agent_report["rawEvidence"]["included"])
            args.baseline = args.output / "baseline.json"
            bad = dict(result, horizon=3)
            write_json(args.baseline, bad)
            with self.assertRaisesRegex(ValueError, "baseline manifest"):
                MODULE.report(args, workers, {})

    def test_agent_report_derives_retry_and_economy_actions(self):
        with tempfile.TemporaryDirectory() as temporary:
            args = SimpleNamespace(output=Path(temporary), scenarios=2, horizon=2,
                                   full_access=False, mode="campaign", policy="greedy-v1", hero="knight", companion="wolf",
                                   baseline=None, crash_proof=False, replay_bundle=None)
            workers = [dict(worker="first", seed=42, termination="completedObjective", exitCode=0,
                            outcomes=["defeat", "victory"], processWallSeconds=1.0),
                       dict(worker="second", seed=43, termination="completedObjective", exitCode=0,
                            outcomes=["victory", "victory"], processWallSeconds=1.0)]
            MODULE.report(args, workers, {})
            agent_report = json.loads((args.output / "report-agent.json").read_text())
            insight_ids = {insight["id"] for insight in agent_report["insights"]}
            self.assertIn("retry-delta", insight_ids)
            self.assertIn("economy-unexercised", insight_ids)
            self.assertEqual(agent_report["metrics"]["outcomes"]["attemptsSettled"], 4)

    def test_agent_report_flags_late_regression_and_avoids_recommending_current_experiment(self):
        with tempfile.TemporaryDirectory() as temporary:
            args = SimpleNamespace(output=Path(temporary), scenarios=1, horizon=10,
                                   full_access=False, mode="campaign", policy="setupAware-v1", hero="knight", companion="wolf",
                                   baseline=None, crash_proof=False, replay_bundle=None)
            workers = [dict(worker="long", seed=42, termination="completedObjective", exitCode=0,
                            outcomes=["victory"] * 9 + ["defeat"], processWallSeconds=1.0)]
            MODULE.report(args, workers, {})
            agent_report = json.loads((args.output / "report-agent.json").read_text())
            insight_ids = {insight["id"] for insight in agent_report["insights"]}
            self.assertIn("attempt-regression", insight_ids)
            self.assertIn("greedy-v1", " ".join(agent_report["nextExperiments"]))
            self.assertNotIn("setupAware-v1", " ".join(agent_report["nextExperiments"]))
            self.assertNotIn("Use a longer horizon", " ".join(agent_report["nextExperiments"]))

    def test_report_allows_cross_policy_baseline(self):
        with tempfile.TemporaryDirectory() as temporary:
            args = SimpleNamespace(output=Path(temporary), scenarios=2, horizon=10,
                                   full_access=False, mode="campaign", policy="setupAware-v1", hero="knight", companion="wolf",
                                   baseline=None, crash_proof=False, replay_bundle=None)
            workers = [dict(worker="first", seed=42, termination="completedObjective", exitCode=0,
                            outcomes=["defeat", "victory"] + ["victory"] * 8, processWallSeconds=1.0),
                       dict(worker="second", seed=43, termination="completedObjective", exitCode=0,
                            outcomes=["victory"] * 10, processWallSeconds=1.0)]
            for worker in workers:
                worker["scenarioManifest"] = dict(version=1, worldSeed=worker["seed"], combatSeed=99,
                                                  policySeed=100, heroID="knight", companionID="wolf",
                                                  fullAccess=False, attempts=10, maxActions=2000,
                                                  maxTurns=100, maxSteps=200, maxArtifactBytes=33554432,
                                                  startDate=821692800, policy="setupAware-v1", mode="campaign",
                                                  invest=True, sessionSeconds=3600)
            baseline = copy.deepcopy(dict(MODULE.report(args, workers, {}), policy="greedy-v1"))
            for worker in baseline["workers"]:
                worker["scenarioManifest"]["policy"] = "greedy-v1"
            baseline_path = Path(temporary) / "baseline.json"
            write_json(baseline_path, baseline)
            args.baseline = baseline_path
            result = MODULE.report(args, workers, {})
            self.assertEqual(result["baselinePolicy"], "greedy-v1")
            agent_report = json.loads((args.output / "report-agent.json").read_text())
            paired = agent_report["metrics"]["pairedComparison"]
            self.assertEqual((paired["beforePolicy"], paired["afterPolicy"]), ("greedy-v1", "setupAware-v1"))
            self.assertEqual(agent_report["insights"][-1]["title"], "Paired policy comparison available")
            recommendations = " ".join(agent_report["nextExperiments"])
            self.assertNotIn("Run the same seed cohort with greedy-v1", recommendations)
            self.assertNotIn("Run the same seed cohort with setupAware-v1", recommendations)
            retry_insight = next(insight for insight in agent_report["insights"] if insight["id"] == "retry-delta")
            self.assertNotIn("longer horizon", retry_insight["recommendation"])

            # Missing or ambiguous evidence must not produce a paired comparison,
            # even when both reports share the same malformed scenario record.
            for manifest in (None, {}, [], "scenario", {"policy": "greedy-v1"}):
                with self.subTest(manifest=manifest):
                    bad_baseline, bad_workers = copy.deepcopy(baseline), copy.deepcopy(workers)
                    for worker in bad_baseline["workers"] + bad_workers:
                        worker["scenarioManifest"] = manifest
                    write_json(baseline_path, bad_baseline)
                    with self.assertRaisesRegex(ValueError, "scenario manifest"):
                        MODULE.report(args, bad_workers, {})
            for population in ("baseline", "current"):
                with self.subTest(duplicate=population):
                    bad_baseline, bad_workers = copy.deepcopy(baseline), copy.deepcopy(workers)
                    duplicate_workers = bad_baseline["workers"] if population == "baseline" else bad_workers
                    duplicate_workers.append(copy.deepcopy(duplicate_workers[0]))
                    write_json(baseline_path, bad_baseline)
                    with self.assertRaisesRegex(ValueError, "seed population"):
                        MODULE.report(args, bad_workers, {})

    def test_agent_report_groups_failure_context_without_raw_journal(self):
        with tempfile.TemporaryDirectory() as temporary:
            args = SimpleNamespace(output=Path(temporary), scenarios=1, horizon=2,
                                   full_access=False, mode="campaign", policy="greedy-v1", hero="knight", companion="wolf",
                                   baseline=None, crash_proof=False, replay_bundle=None)
            workers = [dict(worker="failure", seed=42, termination="completedObjective", exitCode=0,
                            outcomes=["defeat", "victory"], processWallSeconds=1.0,
                            battleOutcomes=[{"attempt": 1, "outcome": "defeat", "encounterID": "chapter-2-stage-10",
                                             "enemyID": "enemy-warden", "enemyEncounterLevel": 12,
                                             "heroLevel": 5, "companionLevel": 5, "heroTalentCount": 2,
                                             "companionTalentCount": 1, "heroEquipmentCount": 3,
                                             "companionEquipmentCount": 2}])]
            MODULE.report(args, workers, {})
            agent_report = json.loads((args.output / "report-agent.json").read_text())
            failures = agent_report["metrics"]["battleFailures"]
            self.assertEqual(failures["total"], 1)
            self.assertEqual(failures["byContext"][0]["encounterID"], "chapter-2-stage-10")
            self.assertEqual(failures["examples"][0]["enemyID"], "enemy-warden")
            self.assertEqual(failures["examples"][0]["heroLevel"], 5)
            self.assertFalse(agent_report["rawEvidence"]["included"])

    def test_large_preview_preserves_complete_analysis_and_late_warning(self):
        with tempfile.TemporaryDirectory() as temporary:
            args = SimpleNamespace(output=Path(temporary), scenarios=30, horizon=100,
                                   full_access=True, mode="campaign", policy="setupAware-v1", hero="knight", companion="wolf",
                                   baseline=None, crash_proof=False, replay_bundle=None)
            workers = [dict(worker=f"career-{seed}", seed=seed, termination="completedObjective", exitCode=0,
                            outcomes=["victory"] * 99 + ["defeat"], processWallSeconds=1.0,
                            battleOutcomes=[dict(attempt=100, outcome="defeat", encounterID=f"stage-{seed}",
                                                 enemyID="warden", enemyEncounterLevel=100)]) for seed in range(30)]
            MODULE.report(args, workers, {})
            preview = (args.output / "report-agent.md").read_text()
            analysis = json.loads((args.output / "report-agent.json").read_text())
            self.assertLessEqual(len(preview), 12_000)
            self.assertIn("Late-run outcome regression", preview)
            self.assertIn("Attempt 100", preview)
            self.assertLess(preview.index("Late-run outcome regression"), preview.index("Cohort completed cleanly"))
            self.assertIn("showing 5 of 30; 25 omitted", preview)
            self.assertIn("showing 5 of 20; 15 omitted", preview)
            self.assertEqual(len(analysis["metrics"]["outcomes"]["byAttempt"]), 100)
            self.assertEqual(len(analysis["metrics"]["battleFailures"]["byContext"]), 30)
            self.assertEqual(json.loads((args.output / "report.json").read_text())["workers"], workers)

            # Exercise both field shortening and block omission without changing
            # the complete analysis or allowing info findings to displace warnings.
            analysis["insights"] += [dict(severity="info", title=f"Detail {index}", observation="x" * 2000,
                                          recommendation="Inspect complete evidence.") for index in range(100)]
            before = json.dumps(analysis)
            oversized = MODULE.render_agent_preview(analysis)
            self.assertLessEqual(len(oversized), 12_000)
            self.assertIn("Late-run outcome regression", oversized)
            self.assertIn("[field shortened]", oversized)
            self.assertNotIn("Preview omissions: 0 blocks", oversized)
            self.assertIn("[Complete analysis](report-agent.json)", oversized)
            self.assertEqual(json.dumps(analysis), before)



class CrashBoundaryTests(unittest.TestCase):
    def test_each_boundary_archives_inputs_before_recovery_and_missing_marker_fails(self):
        for missing_cloud_marker in (False, True):
            with temporary_path() as root:
                products = root / 'products'
                products.mkdir()
                (products / 'tests.xctestrun').write_bytes(b'fixture')
                args = SimpleNamespace(products=products, destination='owned', scenario=None, replay_bundle=None,
                    seed=101, scenarios=1, horizon=10, full_access=True, mode='campaign', policy='setupAware-v1',
                    hero='knight', companion='wolf', output=root / 'result', crash_proof=True, baseline=None)
                recovered = []
                def worker(arguments, template, name, operation='run', source=None, **kwargs):
                    folder = arguments.output / name
                    folder.mkdir()
                    if name in {'interrupted', 'before-settlement-interrupted', 'cloud-interrupted', 'settlement-interrupted'}:
                        (folder / 'store').mkdir()
                        (folder / 'store' / 'raw').write_bytes(b'unmodified interrupted input')
                        if not (missing_cloud_marker and name == 'cloud-interrupted'):
                            (folder / 'interrupted.json').write_text('{}')
                        return dict(worker=name, exitCode=86, termination='injectedInterruption')
                    self.assertTrue(source.name.endswith('archive'))
                    self.assertEqual((source / 'store' / 'raw').read_bytes(), b'unmodified interrupted input')
                    if name == 'replay':
                        (folder / 'final-save.json').write_text('{}')
                    if name == 'recovery':
                        self.assertEqual(kwargs['expected'], arguments.output / 'replay' / 'final-save.json')
                        self.assertTrue(kwargs['expected'].is_file(), 'replay must finish before recovery')
                    recovered.append(name)
                    outcome = 'cloudProcessRecovered' if operation == 'cloud-recover' else \
                        'recoveredCapturedStore' if operation == 'recover' else 'replayedUnknownOutcome'
                    return dict(worker=name, exitCode=0, termination=outcome)
                with patch.object(MODULE, 'identity', return_value={}), patch.object(MODULE, 'report'), \
                        patch.object(MODULE, 'worker', side_effect=worker):
                    self.assertEqual(MODULE.run_sweep(args), 1 if missing_cloud_marker else 0)
                self.assertEqual(set(recovered), {'recovery', 'replay', 'before-settlement-recovery',
                    'before-settlement-replay', 'cloud-recovery', 'settlement-replay', 'settlement-recovery'})


if __name__ == "__main__":
    unittest.main()
