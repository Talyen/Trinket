"""Prevent reuse or targeted retries from turning incomplete verification green."""
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess
import sys

from script_test_support import ROOT, load_script, write_json, temporary_path

REUSE = load_script('ci_reuse_test', 'ci-reuse.py')
RETRY = load_script('ci_retry_test', 'ci_ui_retry.py')
AGGREGATE = load_script('ci_aggregate_test', 'ci-diagnostics.py')
from internal import cli


class CIEffortTests(unittest.TestCase):
    def test_release_wait_ends_when_build_step_finishes_before_smoke(self):
        run = dict(id=7, event='push', status='in_progress')
        step = dict(name='Restore warm cache and build', status='in_progress')
        job = dict(name='tests / Build and smoke UI', head_sha='sha', status='in_progress', steps=[step])
        done = dict(job, steps=[dict(step, status='completed')])
        with patch.object(REUSE, 'source_runs', return_value=[run]), patch.object(
                REUSE, 'api', side_effect=[[{'jobs': [job]}], [{'jobs': [done]}]]), patch.object(
                REUSE.time, 'sleep') as sleep:
            REUSE.wait_for_build('repo', 'sha', 'main')
            sleep.assert_called_once_with(20)
        pending = dict(run, status='pending')
        with patch.object(REUSE, 'source_runs', return_value=[pending]), patch.object(
                REUSE, 'api', side_effect=[[{'jobs': []}], [pending], [{'jobs': [done]}]]), patch.object(
                REUSE.time, 'sleep') as sleep:
            REUSE.wait_for_build('repo', 'sha', 'main')
            sleep.assert_called_once_with(30)
        with patch.object(REUSE, 'source_runs', return_value=[run]), patch.object(
                REUSE, 'api', return_value=[{'jobs': [dict(job, status='queued')]}]), patch.object(
                REUSE.time, 'sleep') as sleep, patch.object(REUSE.time, 'monotonic', side_effect=[0, 0, 0, 90, 90]):
            REUSE.wait_for_build('repo', 'sha', 'main')
            sleep.assert_called_once_with(30)
        for jobs in ([done], [dict(job, status='completed')]):
            with patch.object(REUSE, 'source_runs', return_value=[run]), patch.object(
                    REUSE, 'api', return_value=[{'jobs': jobs}]), patch.object(REUSE.time, 'sleep') as sleep:
                REUSE.wait_for_build('repo', 'sha', 'main')
                sleep.assert_not_called()

    def test_retry_discovery_covers_the_registered_ui_suites(self):
        from internal.ui_registration import registrations
        suites = [row['name'] for row in registrations(ROOT) if row['suite'] in {'Smoke', 'FullUI'}]
        cases = RETRY.expected_cases(suites, ROOT / 'TrinketUITests')
        self.assertEqual({case.split('/')[0] for case in cases}, set(suites))

    def test_retry_discovery_includes_inherited_attributed_and_reindented_cases(self):
        with temporary_path() as root:
            support = root / 'Support'
            support.mkdir()
            (support / 'Base.swift').write_text('''
                class SharedBase: XCTestCase {
                  func testInherited() {}
                }
            ''')
            (root / 'Cases.swift').write_text('''
                @MainActor final class FlowTests: SharedBase {
                  @MainActor func testAttributed() {}
                  func testTwoSpaces() {}
                  func `testEscaped`() {}
                  func testHelper(value: Int) {}
                  func helper() { func testNested() {} }
                  /*\nclass Fake: XCTestCase {\n    func testGhost() {}\n}\n*/
                  let example = "class Fake { func testString() {} }"
                }
                extension FlowTests {
                    func testExtension() {}
                }
            ''')
            cases = RETRY.expected_cases(['FlowTests'], root)
            self.assertEqual(cases, ['FlowTests/testAttributed', 'FlowTests/testEscaped', 'FlowTests/testExtension',
                                     'FlowTests/testInherited', 'FlowTests/testTwoSpaces'])
            self.assertEqual(RETRY.expected_cases(['FlowTests/testInherited'], root), ['FlowTests/testInherited'])

    def test_retry_discovery_fails_closed_for_unknown_inheritance_and_conditionals(self):
        with temporary_path() as root:
            source = root / 'Cases.swift'
            for content in (
                'class FlowTests: ExternalBase { func testCase() {} }',
                'class FlowTests: XCTestCase {\n#if DEBUG\n func testCase() {}\n#endif\n}',
                '#if DEBUG\nclass FlowTests: XCTestCase { func testCase() {} }\n#endif',
                'class FlowTests: XCTestCase { @objc(testDynamic) func renamed() {} func testCase() {} }',
                r'class FlowTests: XCTestCase { func testOne() { let pattern = /\}\}\{\{/ } func testTwo() {} }',
            ):
                source.write_text(content)
                with self.subTest(content=content):
                    self.assertEqual(RETRY.expected_cases(['FlowTests'], root), [])

    def test_worktree_inventory_retries_only_timeout_and_never_caches_missing_ownership(self):
        with temporary_path() as root:
            (root / '.git').mkdir()
            listing = b'worktree ' + os.fsencode(root) + b'\0\0'
            for recovers in (True, False):
                cli.worktree_roots.cache_clear()
                timeout = subprocess.TimeoutExpired(['git', 'worktree', 'list'], 10)
                with patch.object(cli.subprocess, 'check_output', side_effect=[timeout, listing if recovers else timeout]) as query:
                    if recovers:
                        self.assertEqual(cli.worktree_roots(root), (root.resolve(),))
                    else:
                        with self.assertRaises(subprocess.TimeoutExpired):
                            cli.worktree_roots(root)
                        self.assertEqual(cli.worktree_roots.cache_info().currsize, 0)
                    self.assertEqual([call.kwargs['timeout'] for call in query.call_args_list], [10, 30])
            cli.worktree_roots.cache_clear()

    def proof_fixture(self):
        run = dict(id=10, head_sha='abc', head_branch='main', event='push', status='completed', conclusion='success')
        names = ['tests / CI OK', 'tests / gate / Portable checks', 'tests / Build and smoke UI']
        jobs = [dict(name=name, conclusion='success') for name in names]
        jobs[-1].update(run_attempt=1, head_sha='abc', steps=[dict(name='Restore warm cache and build', conclusion='success'),
                                                          dict(name='Record completed Smoke execution', conclusion='success')])
        jobs += [dict(name=f'tests / Unit tests ({shard})', conclusion='success',
                      steps=[dict(name=f'Test packages ({" ".join(packages)})', conclusion='success'),
                             dict(name='Record completed package execution', conclusion='success')])
                 for shard, packages in REUSE.SHARDS.items() if shard != 'Logic']
        for job in jobs:
            if job['name'] not in ('tests / CI OK', 'tests / gate / Portable checks'):
                job.setdefault('steps', []).append(dict(name='Record qualified Xcode', conclusion='success'))
        return run, jobs, [dict(name='build-derived-data-10-1', expired=False)]

    def test_reuse_requires_exact_commit_complete_checks_and_available_products(self):
        run, jobs, artifacts = self.proof_fixture()
        self.assertEqual(REUSE.proof(run, jobs, artifacts, 'abc', 'main')['standard'], 'true')
        for changes in ({'head_sha': 'old'}, {'head_branch': 'other'}, {'status': 'in_progress'}, {'conclusion': 'failure'}):
            self.assertIsNone(REUSE.proof({**run, **changes}, jobs, artifacts, 'abc', 'main'))
        fallback = copy.deepcopy(jobs)
        fallback[-1]['steps'][-1]['conclusion'] = 'skipped'
        self.assertIsNone(REUSE.proof(run, fallback, artifacts, 'abc', 'main'))
        for conclusion in ('skipped', 'failure', 'cancelled'):
            altered = copy.deepcopy(jobs)
            altered[-1]['conclusion'] = conclusion
            self.assertIsNone(REUSE.proof(run, altered, artifacts, 'abc', 'main'))
        for steps in (None, [], [dict(name='Test packages (TrinketPersistence)', conclusion='success')],
                      [dict(name='Test packages (TrinketPersistence TrinketDesignSystem TrinketFeatureSupport TrinketBattleFeature TrinketAppState)', conclusion='skipped')]):
            altered = copy.deepcopy(jobs)
            next(job for job in altered if job['name'] == 'tests / Unit tests (iOS)')['steps'] = steps
            self.assertIsNone(REUSE.proof(run, altered, artifacts, 'abc', 'main'))
        for expired in (True, 0, None):
            self.assertIsNone(REUSE.proof(run, jobs, [{**artifacts[0], 'expired': expired}], 'abc', 'main'))
        self.assertEqual(REUSE.proof(run, jobs, artifacts, 'abc', 'main')['assets'], 'false')
        jobs.append(dict(name='tests / Prepared asset integrity', conclusion='success'))
        self.assertEqual(REUSE.proof(run, jobs, artifacts, 'abc', 'main')['assets'], 'true')

    def test_advisory_failure_does_not_discard_proven_standard_checks(self):
        run, jobs, artifacts = self.proof_fixture()
        failed_run = {**run, 'event': 'workflow_dispatch', 'display_title': 'Trinket CI (verified)',
                      'conclusion': 'failure'}
        advisory = [dict(name='tests / Exhaustive UI (All)', conclusion='failure'),
                    dict(name='tests / Exhaustive OK (advisory)', conclusion='failure')]
        self.assertEqual(REUSE.proof(failed_run, jobs + advisory, artifacts, 'abc', 'main', screenshot_failure=True)['standard'], 'true')
        self.assertIsNone(REUSE.proof(failed_run, jobs + advisory, artifacts, 'abc', 'main'))
        for extra in (dict(name='tests / Unit tests (Battle)', conclusion='failure'),
                      dict(name='unknown job', conclusion='failure'),
                      dict(name='tests / Exhaustive UI (All)', conclusion='cancelled')):
            self.assertIsNone(REUSE.proof(failed_run, jobs + advisory + [extra], artifacts, 'abc', 'main', screenshot_failure=True))
        for changes in ({'display_title': 'Trinket CI (latest)'}, {'event': 'schedule'},
                        {'status': 'in_progress'}, {'conclusion': 'cancelled'}):
            self.assertIsNone(REUSE.proof({**failed_run, **changes}, jobs + advisory, artifacts, 'abc', 'main', screenshot_failure=True))
        altered = copy.deepcopy(jobs)
        next(job for job in altered if job['name'] == 'tests / CI OK')['conclusion'] = 'failure'
        self.assertIsNone(REUSE.proof(failed_run, altered + advisory, artifacts, 'abc', 'main', screenshot_failure=True))
        self.assertIsNone(REUSE.proof(failed_run, jobs, artifacts, 'abc', 'main', screenshot_failure=True))

        responses = [[{'workflow_runs': [failed_run]}], [{'jobs': jobs + advisory}], [{'artifacts': artifacts}]]
        with patch.object(REUSE, 'api', side_effect=responses), patch.object(REUSE, 'screenshot_only_failure', return_value=True):
            self.assertEqual(REUSE.find_proof('owner/repo', 'abc', 'main', '20')['run-id'], '10')

    def test_screenshot_failure_requires_complete_explicit_low_value_evidence(self):
        jobs = [dict(id=10, name='tests / Exhaustive UI (All)', conclusion='failure')]
        log = ('Classification: test-failure\nIssues: 1 (showing at most 12)\n'
               '1. test-failure: TrinketUITests (LocalizationUITests/testEnglishScreenshots())\n')
        with patch.object(REUSE.subprocess, 'check_output', return_value=log):
            self.assertTrue(REUSE.screenshot_only_failure('owner/repo', jobs))
        for altered in (log.replace('Issues: 1', 'Issues: 2'),
                        log.replace('Classification: test-failure', 'Classification: build-failure'),
                        log.replace('testEnglishScreenshots', 'testPurchaseRecovery'),
                        log.replace('Issues: 1 (showing at most 12)', 'Issues: 13 (showing at most 12)'), ''):
            with patch.object(REUSE.subprocess, 'check_output', return_value=altered):
                self.assertFalse(REUSE.screenshot_only_failure('owner/repo', jobs))
        with patch.object(REUSE.subprocess, 'check_output', side_effect=subprocess.CalledProcessError(1, 'gh')):
            self.assertFalse(REUSE.screenshot_only_failure('owner/repo', jobs))

    def test_newer_unproven_failure_blocks_older_standard_proof(self):
        run, jobs, artifacts = self.proof_fixture()
        failed = {**run, 'id': 11, 'conclusion': 'failure'}
        jobs = [{**job, 'id': index + 1} for index, job in enumerate(jobs)]
        failed_jobs = [*jobs, dict(id=100, name='tests / Unit tests (Battle)', conclusion='failure')]
        responses = [[{'workflow_runs': [failed, run]}], [{'jobs': failed_jobs}], [{'artifacts': artifacts}]]
        with patch.object(REUSE, 'api', side_effect=responses):
            self.assertEqual(REUSE.find_proof('owner/repo', 'abc', 'main', '20')['standard'], 'false')

    def test_reuse_reads_successful_prior_attempts_but_latest_failure_wins(self):
        run, jobs, artifacts = self.proof_fixture()
        jobs = [{**job, 'id': index + 1} for index, job in enumerate(jobs)]
        responses = [[{'workflow_runs': [{**run, 'id': 9, 'head_branch': 'other'}, run]}],
                     [{'jobs': jobs}], [{'artifacts': artifacts}]]
        with patch.object(REUSE, 'api', side_effect=responses):
            self.assertEqual(REUSE.find_proof('owner/repo', 'abc', 'main', '20')['run-id'], '10')
        jobs += [{**jobs[-1], 'id': 100, 'conclusion': 'failure'}]
        with patch.object(REUSE, 'api', side_effect=[[{'workflow_runs': [run]}], [{'jobs': jobs}], [{'artifacts': artifacts}]]):
            self.assertEqual(REUSE.find_proof('owner/repo', 'abc', 'main', '20')['standard'], 'false')

    def test_standard_reuse_binds_products_to_the_successful_producing_attempt(self):
        run, jobs, artifacts = self.proof_fixture()
        newer = dict(name='build-derived-data-10-2', expired=False)
        self.assertEqual(REUSE.proof(run, jobs, artifacts + [newer], 'abc', 'main')['build-artifact'], artifacts[0]['name'])
        self.assertIsNone(REUSE.proof(run, jobs, [newer], 'abc', 'main'))
        self.assertIsNone(REUSE.proof(run, jobs, artifacts * 2, 'abc', 'main'))
        build = next(job for job in jobs if job['name'] == 'tests / Build and smoke UI')
        for changes in ({'head_sha': 'wrong'}, {'head_sha': None}, {'run_attempt': 2},
                        {'steps': None}, {'steps': []},
                        {'steps': [dict(name='Restore warm cache and build', conclusion='skipped')]}):
            altered = [job if job is not build else {**build, **changes} for job in jobs]
            self.assertIsNone(REUSE.proof(run, altered, artifacts, 'abc', 'main'))

    def test_unreadable_run_does_not_hide_a_later_valid_proof(self):
        run, jobs, artifacts = self.proof_fixture()
        jobs = [{**job, 'id': index + 1} for index, job in enumerate(jobs)]
        broken = {**run, 'id': 11}
        responses = [[{'workflow_runs': [broken, run]}], [{'jobs': [None]}],
                     [{'jobs': jobs}], [{'artifacts': artifacts}]]
        with patch.object(REUSE, 'api', side_effect=responses):
            self.assertEqual(REUSE.find_proof('owner/repo', 'abc', 'main', '20')['run-id'], '10')

    def test_partial_rerun_can_reuse_the_original_verified_producer(self):
        run, jobs, artifacts = self.proof_fixture()
        jobs = [{**job, 'id': index + 1} for index, job in enumerate(jobs)]
        original = next(job for job in jobs if job['name'] == 'tests / Build and smoke UI')
        cloned = {**original, 'id': 100, 'run_attempt': 2}
        history = [*jobs, cloned]
        responses = [[{'workflow_runs': [run]}], [{'jobs': history}], [{'artifacts': artifacts}]]
        for products_only in (False, True):
            with self.subTest(products_only=products_only), patch.object(REUSE, 'api', side_effect=responses):
                proof = REUSE.find_proof('owner/repo', 'abc', 'main', '20', products_only)
                self.assertEqual(proof['build-artifact'], 'build-derived-data-10-1')
        bad_history = [job if job is not original else {**job, 'head_sha': 'old'} for job in history]
        with patch.object(REUSE, 'api', side_effect=[[{'workflow_runs': [run]}], [{'jobs': bad_history}], [{'artifacts': artifacts}]]):
            self.assertEqual(REUSE.find_proof('owner/repo', 'abc', 'main', '20')['standard'], 'false')
        for changes in ({'head_sha': 'old'}, {'steps': []}):
            latest = [job if job['name'] != original['name'] else {**cloned, **changes} for job in jobs]
            self.assertIsNone(REUSE.proof(run, latest, artifacts, 'abc', 'main', history=history))
        latest = [job if job['name'] != original['name'] else {**cloned, 'head_sha': 'old'} for job in jobs]
        self.assertIsNone(REUSE.product_proof(run, latest, artifacts, 'abc', 'main', history=history))

    def test_product_transfer_does_not_require_or_certify_unrelated_checks(self):
        run, jobs, artifacts = self.proof_fixture()
        build = dict(name='tests / Build and smoke UI', conclusion='success', run_attempt=1, head_sha='abc',
                     steps=[dict(name='Restore warm cache and build', conclusion='success')])
        running = {**run, 'status': 'in_progress', 'conclusion': None}
        proof = REUSE.product_proof(running, [build], artifacts, 'abc', 'main')
        self.assertEqual(proof['products'], 'true')
        self.assertEqual(proof['standard'], 'false')
        self.assertIsNotNone(REUSE.product_proof(running, [{**build, 'conclusion': 'failure'}], artifacts, 'abc', 'main'))
        self.assertIsNone(REUSE.proof(run, [build], artifacts, 'abc', 'main'))
        manual = {**running, 'event': 'workflow_dispatch', 'display_title': 'Trinket CI (verified)'}
        self.assertIsNotNone(REUSE.product_proof(manual, [build], artifacts, 'abc', 'main'))
        for changed in ({'head_sha': 'old'}, {'head_branch': 'other'}, {'event': 'schedule'},
                        {'event': 'workflow_dispatch', 'display_title': 'Trinket CI (latest)'}):
            self.assertIsNone(REUSE.product_proof({**running, **changed}, [build], artifacts, 'abc', 'main'))
        for changed in ({'steps': []}, {'steps': None}, {'steps': [dict(name='Restore warm cache and build', conclusion='failure')]},
                        {'run_attempt': 2}, {'run_attempt': None}, {'head_sha': 'other'}):
            self.assertIsNone(REUSE.product_proof(running, [{**build, **changed}], artifacts, 'abc', 'main'))
        self.assertIsNone(REUSE.product_proof(running, [build], [{**artifacts[0], 'expired': True}], 'abc', 'main'))
        self.assertIsNone(REUSE.product_proof(running, [build], artifacts * 2, 'abc', 'main'))

    def test_explicit_checkout_uses_source_revision_instead_of_workflow_revision(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, GITHUB_REPOSITORY='owner/repo', GITHUB_SHA='workflow-sha',
                            GITHUB_REF_NAME='main', GITHUB_RUN_ID='20', GITHUB_OUTPUT=str(Path(directory) / 'output')), \
                    patch.object(sys, 'argv', ['ci-reuse.py', '--products-only']), \
                    patch.object(REUSE.subprocess, 'check_output', return_value='source-sha\n'), \
                    patch.object(REUSE, 'find_proof', return_value=dict(standard='false', products='false')) as find:
                REUSE.main()
            find.assert_called_once_with('owner/repo', 'source-sha', 'main', '20', True)

    def retry_fixture(self, root):
        bundle = root / 'original.xcresult'
        bundle.mkdir()
        (bundle / 'Info.plist').touch()
        original = dict(status='failed', exit_code=65, action='test-without-building',
                        session_id='session', result_bundle_complete=True, result_bundle=str(bundle))
        report = dict(classification='simulator-infrastructure', issues=[dict(kind='simulator-infrastructure', test='BattleTests/testLaunch()')])
        evidence = dict(expected_tests=['BattleTests/testLaunch', 'OtherTests/testInteraction'],
                        summary=dict(result='Failed', passed=1, failed=1, skipped=0), tests=[
            dict(id='BattleTests/testLaunch()', result='Failed'), dict(id='OtherTests/testInteraction()', result='Passed'),
        ])
        return original, report, evidence

    def test_targeted_retry_never_accepts_mixed_or_missing_execution_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            original, report, evidence = self.retry_fixture(Path(directory))
            self.assertEqual(RETRY.failed_cases(original, report, evidence, ['BattleTests', 'OtherTests']), ['BattleTests/testLaunch'])
            for kind in ('test-failure', 'unknown', 'build-failure'):
                mixed = copy.deepcopy(report)
                mixed['issues'].append(dict(kind=kind, test='OtherTests/testInteraction'))
                self.assertEqual(RETRY.failed_cases(original, mixed, evidence, ['BattleTests']), [])
            self.assertEqual(RETRY.failed_cases(original, report, evidence, ['AbsentTests']), [])
            self.assertEqual(RETRY.failed_cases({**original, 'result_bundle_complete': False}, report, evidence, ['BattleTests']), [])
            for code in (0, False, None):
                self.assertEqual(RETRY.failed_cases({**original, 'exit_code': code}, report, evidence,
                                                    ['BattleTests', 'OtherTests']), [])
            contradictory_summary = copy.deepcopy(evidence)
            contradictory_summary['summary']['result'] = 'Passed'
            self.assertEqual(RETRY.failed_cases(original, report, contradictory_summary, ['BattleTests', 'OtherTests']), [])
            omitted = copy.deepcopy(evidence)
            omitted['expected_tests'].append('BattleTests/testNeverExecuted')
            self.assertEqual(RETRY.failed_cases(original, report, omitted, ['BattleTests']), [])
            incomplete = copy.deepcopy(evidence)
            incomplete['tests'][1]['result'] = 'Not Run'
            self.assertEqual(RETRY.failed_cases(original, report, incomplete, ['BattleTests']), [])
            for arguments in (['Failed'], ['Skipped'], ['Passed', 'Failed']):
                contradictory = copy.deepcopy(evidence)
                contradictory['tests'][1]['arguments'] = arguments
                self.assertEqual(RETRY.failed_cases(original, report, contradictory, ['BattleTests', 'OtherTests']), [])
            for malformed in ({**evidence, 'tests': [None]}, {**evidence, 'summary': []},
                              {**evidence, 'expected_tests': [None]}):
                self.assertEqual(RETRY.failed_cases(original, report, malformed, ['BattleTests']), [])
            self.assertEqual(RETRY.failed_cases(original, report, evidence, []), [])
            self.assertEqual(RETRY.failed_cases(original, report, evidence, ['BattleTests']), [])

    def test_recovery_requires_matching_successful_retry_and_keeps_original_failure(self):
        with temporary_path() as root:
            original, report, evidence = self.retry_fixture(root)
            retry_bundle = root / 'retry.xcresult'
            retry_bundle.mkdir()
            (retry_bundle / 'Info.plist').touch()
            retry = dict(status='passed', exit_code=0, session_id='session', action='test-without-building',
                         result_bundle_complete=True, result_bundle=str(retry_bundle))
            retry_path = root / 'retry-invocation.json'
            write_json(retry_path, retry)
            original['infrastructure_recovery'] = dict(retry_manifest=str(retry_path), targets=['BattleTests', 'OtherTests'],
                original_bundle_identity=RETRY.bundle_identity(Path(original['result_bundle'])),
                retry_bundle_identity=RETRY.bundle_identity(retry_bundle),
                original_evidence=evidence, retry_evidence=dict(summary=dict(result='Passed', passed=1, failed=0, skipped=0),
                    tests=[dict(id='BattleTests/testLaunch()', result='Passed')]))
            self.assertTrue(RETRY.recovery_valid(original, report))
            recovery = original['infrastructure_recovery']
            for bundle, key in ((Path(original['result_bundle']), 'original_bundle_identity'),
                                (retry_bundle, 'retry_bundle_identity')):
                (bundle / 'Info.plist').write_text('replacement')
                self.assertFalse(RETRY.recovery_valid(original, report))
                recovery[key] = RETRY.bundle_identity(bundle)
            self.assertTrue(RETRY.recovery_valid(original, report))
            original['infrastructure_recovery']['retry_evidence']['tests'][0]['arguments'] = ['Failed']
            self.assertFalse(RETRY.recovery_valid(original, report))
            original['infrastructure_recovery']['retry_evidence']['tests'][0]['arguments'] = ['Passed']
            write_json(retry_path, {**retry, 'result_bundle': original['result_bundle']})
            self.assertFalse(RETRY.recovery_valid(original, report))
            write_json(retry_path, retry)
            self.assertEqual(original['exit_code'], 65)
            retry_summary = original['infrastructure_recovery']['retry_evidence']['summary']
            retry_summary['skipped'] = 1
            self.assertFalse(RETRY.recovery_valid(original, report))
            retry_summary['skipped'] = 0
            normalized = AGGREGATE.normalise_report(None, report, manifest=original)
            self.assertFalse(normalized['failed'])
            self.assertTrue(normalized['infrastructure_recovered'])
            for changes in ({'session_id': 'unrelated'}, {'status': 'failed'}, {'exit_code': 1},
                            {'exit_code': False}, {'exit_code': 0.0}):
                write_json(retry_path, {**retry, **changes})
                self.assertFalse(RETRY.recovery_valid(original, report))
            write_json(retry_path, retry)
            original['infrastructure_recovery']['retry_evidence']['tests'][0]['id'] = 'OtherTests/testInteraction()'
            self.assertFalse(RETRY.recovery_valid(original, report))

    def test_wrapper_retries_only_failed_case_and_aggregate_recognizes_coverage(self):
        with temporary_path() as root:
            results = root / 'TestResults'
            results.mkdir()
            original, report, evidence = self.retry_fixture(results)
            calls = []
            def execute(command, env=None):
                calls.append(command)
                session = env['TRINKET_DIAGNOSTICS_SESSION_ID']
                if len(calls) == 1:
                    original.update(session_id=session, label='ui')
                    report_path = results / 'original-diagnostics.json'
                    write_json(report_path, report)
                    original['diagnostics_json'] = str(report_path)
                    write_json(results / 'original-invocation.json', original)
                    (results / 'unrelated-invocation.json').write_text('broken')
                    return 65
                self.assertEqual(env['TRINKET_REPREP_UI_SIMULATOR'], '1')
                bundle = results / 'retry.xcresult'
                bundle.mkdir()
                (bundle / 'Info.plist').touch()
                retry = dict(status='passed', exit_code=0, session_id=session, label='ui',
                             action='test-without-building', result_bundle_complete=True, result_bundle=str(bundle))
                write_json(results / 'retry-invocation.json', retry)
                return 0
            retried = dict(summary=dict(result='Passed', passed=1, failed=0, skipped=0), tests=[dict(id='BattleTests/testLaunch()', result='Passed')])
            with patch.dict(os.environ, RESULTS_DIR=str(results)), patch.object(RETRY.subprocess, 'call', side_effect=execute), \
                    patch.object(RETRY, 'parse_xcresult', side_effect=[evidence, retried]), \
                    patch.object(RETRY, 'expected_cases', return_value=evidence['expected_tests']):
                self.assertEqual(RETRY.run(['./Scripts/test.sh', 'ui', '--no-build', 'BattleTests', 'OtherTests']), 0)
            self.assertEqual(calls[1], ['./Scripts/test.sh', 'ui', '--no-build', 'BattleTests/testLaunch'])
            final = json.loads((results / 'original-invocation.json').read_text())
            self.assertEqual(final['status'], 'failed')
            self.assertTrue(RETRY.recovery_valid(final, report))
            (results / 'unrelated-invocation.json').unlink()
            maintenance = load_script('ci_recovery_cleanup_test', 'diagnostic_maintenance.py')
            write_json(results / 'ci-diagnostics.json', dict(category='passed', invocations=[
                dict(infrastructure_recovered=True)]))
            (results / 'raw').mkdir()
            (results / 'raw' / 'original.log').write_text('Original launch failure')
            (results / 'raw' / 'retry.log').write_text('Targeted retry passed')
            staged = root / 'artifact'
            output = root / 'github-output'
            with patch.dict(os.environ, GITHUB_OUTPUT=str(output)):
                maintenance.stage(results, staged)
            self.assertTrue((staged / 'original.xcresult' / 'Info.plist').is_file())
            self.assertTrue((staged / 'retry.xcresult' / 'Info.plist').is_file())
            self.assertEqual(len(list((staged / 'raw').glob('*.log'))), 2)
            self.assertIn('retain-forensics=true', output.read_text())
            maintenance.cleanup(results.resolve(), False)
            self.assertFalse(list(results.glob('*-invocation.json')))
            self.assertFalse(list(results.glob('*.xcresult')))



if __name__ == '__main__':
    unittest.main()
