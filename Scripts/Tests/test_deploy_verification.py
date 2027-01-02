"""Release retries must retain only proven phases for unchanged inputs."""
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import sys
from unittest.mock import patch

from script_test_support import load_script, temporary_path

DEPLOY = load_script('deploy_verification_test', 'deploy-verification.py')


class DeployVerificationTests(unittest.TestCase):
    def test_standard_testflight_uses_local_journeys_and_waits_for_ci_before_upload(self):
        from types import SimpleNamespace
        args = SimpleNamespace(focused_only=True)
        client = SimpleNamespace(state=Path('/unused/verification.json'))
        identity = dict(build=dict(commit='abc'))
        with patch.dict(os.environ, {'TRINKET_RELEASE_FALLBACK': '1', 'TRINKET_DEPLOY_HOSTED': '0'}), \
                patch.object(DEPLOY, 'local_release') as local, patch.object(DEPLOY, 'verify_remote') as remote, \
                patch.object(DEPLOY, 'wait_for_beta_ci') as wait:
            DEPLOY.verify_beta(args, client, identity)
            local.assert_called_once_with(client, identity)
            wait.assert_not_called()
            args.focused_only = False
            DEPLOY.verify_beta(args, client, identity)
            wait.assert_called_once_with('abc')
            remote.assert_not_called()
            os.environ['TRINKET_DEPLOY_HOSTED'] = '1'
            DEPLOY.verify_beta(args, client, identity)
            remote.assert_called_once_with(args, client, identity)

    def test_hosted_fallback_requires_ten_minutes_without_assignment_and_no_real_failure(self):
        from datetime import datetime, timezone
        now = datetime(2026, 12, 24, 9, 10, tzinfo=timezone.utc)
        job = dict(id=12, name='Qualified release journeys', labels=['xcode-27'], status='queued',
                   created_at='2026-12-24T09:00:00Z', runner_id=None, runner_name=None, steps=[])
        def decide(*jobs):
            return DEPLOY.fallback.allocation(jobs, lambda _: [], now)
        self.assertEqual(decide(job), 12)
        for change in (dict(created_at='2026-12-24T09:00:01Z'), dict(runner_id=9),
                       dict(status='in_progress'), dict(labels=['ubuntu-latest']), dict(steps=[{}])):
            self.assertIsNone(decide({**job, **change}))
        for result in ('failure', 'cancelled', 'timed_out'):
            with self.assertRaises(ValueError):
                decide(job, dict(job, status='completed', conclusion=result))
        ended = dict(job, status='completed', conclusion='cancelled')
        message = DEPLOY.fallback.ALLOCATION_ERROR
        self.assertEqual(DEPLOY.fallback.allocation([ended], lambda _: [dict(message=message)], now), 12)

    def test_local_verification_does_not_inherit_the_upload_bundle(self):
        env = dict(BUNDLER_SETUP='bundler/setup.rb', BUNDLE_PATH='upload', RUBYOPT='-rbundler/setup',
                   TRINKET_DEPLOY_EXPECTED_CASES='["Purchase/testUnlock"]')
        with patch.object(DEPLOY.fallback.subprocess, 'run') as run:
            DEPLOY.fallback.execute(['./Scripts/test.sh', 'smoke'], env=env, check=True)
        self.assertEqual(run.call_args.kwargs['env'], {'TRINKET_DEPLOY_EXPECTED_CASES': env['TRINKET_DEPLOY_EXPECTED_CASES']})

    def content_fixture(self, root):
        for path, text in {
            'Scripts/config/ui-tests.tsv': 'Smoke|SHOP|ShopTests\nFullUI||AudioTests\n',
            'TrinketUITests/Smoke/ShopTests.swift': 'final class ShopTests: Base {\n    func testBuy() {}\n}\n',
            'TrinketUITests/Battle/AudioTests.swift': 'final class AudioTests: Base {\n    func testMusic() {}\n}\n',
            'TrinketUITests/Support/Base.swift': 'class Base: XCTestCase {}\n',
            'Trinket/App.swift': 'let app = 1\n',
            'Packages/Engine/Tests/EngineTests.swift': 'let test = 1\n',
        }.items():
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)
        subprocess.run(['git', 'init', '-q', str(root)], check=True)

    def commit_inputs(self, root, **changes):
        for path, text in changes.items():
            (root / path).write_text(text)
        subprocess.run(['git', '-C', str(root), 'add', '.'], check=True)
        subprocess.run(['git', '-C', str(root), '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                        '-c', 'core.hooksPath=/dev/null', '-c', 'commit.gpgsign=false',
                        'commit', '-qm', 'fixture', '--allow-empty'], check=True)
        commit = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
        identity = dict(build=dict(commit=commit, xcode='27', sdk='27', host='arm64'),
                        profile=dict(runtime='26.2'), root=str(root))
        return identity, DEPLOY.Inputs(root, identity)

    def test_local_ui_cache_survives_unrelated_test_commits_but_not_dependencies_or_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'checkout'
            root.mkdir()
            self.content_fixture(root)
            identity, inputs = self.commit_inputs(root)
            cache = DEPLOY.PhaseCache(Path(directory) / 'cache', inputs)
            for phase in ('ui:AudioTests/testMusic', 'ui:ShopTests'):
                cache.passed(phase, dict(commit=identity['build']['commit'], evidence='local', seconds=1), {})
            identity2, changed = self.commit_inputs(root, **{
                'TrinketUITests/Smoke/ShopTests.swift': 'final class ShopTests: Base {\n    func testBuy() { fixed() }\n}\n'})
            self.assertNotEqual(identity['build']['commit'], identity2['build']['commit'])
            reused = DEPLOY.PhaseCache(cache.root, changed)
            self.assertIsNotNone(reused.proof('ui:AudioTests/testMusic'))
            self.assertIsNone(reused.proof('ui:ShopTests'))
            self.assertIsNone(reused.proof('ci'))
            self.assertIsNone(reused.proof('ui:UnregisteredTests'))
            with patch.dict(DEPLOY.os.environ, {'TRINKET_MAX_AGENT_SIMS': '2', 'TRINKET_AGENT_SLOT': '2'}):
                self.assertEqual(changed.key('ui:AudioTests/testMusic'), DEPLOY.Inputs(root, identity2).key('ui:AudioTests/testMusic'))
            with patch.dict(DEPLOY.os.environ, {'TRINKET_UI_LOCALE': 'fr'}):
                self.assertNotEqual(changed.key('ui:AudioTests/testMusic'), DEPLOY.Inputs(root, identity2).key('ui:AudioTests/testMusic'))
            self.assertEqual(changed.changed_cases(['TrinketUITests/Smoke/ShopTests.swift']), ['ShopTests'])
            self.assertEqual(changed.changed_cases(['TrinketUITests/README.md']), [])
            self.assertEqual(changed.changed_cases(['TrinketUITests/README.md', 'TrinketUITests/Smoke/ShopTests.swift']), ['ShopTests'])
            _, app_change = self.commit_inputs(root, **{'Trinket/App.swift': 'let app = 2'})
            self.assertEqual(changed.key('unit:BattleEngine'), app_change.key('unit:BattleEngine'))
            self.assertNotEqual(changed.key('ui:ShopTests'), app_change.key('ui:ShopTests'))
            self.commit_inputs(root, **{'Trinket/App.swift': 'let app = 1\n'})
            _, package_test = self.commit_inputs(root, **{'Packages/Engine/Tests/EngineTests.swift': 'let test = 2'})
            self.assertEqual(changed.key('ui:AudioTests/testMusic'), package_test.key('ui:AudioTests/testMusic'))
            self.assertEqual(inputs.key('unit:BattleEngine'), changed.key('unit:BattleEngine'))
            self.assertNotEqual(changed.key('unit:BattleEngine'), package_test.key('unit:BattleEngine'))
            for field in ('build', 'profile'):
                altered = copy.deepcopy(identity2)
                altered[field]['changed'] = 'new'
                self.assertNotEqual(changed.key('ui:AudioTests/testMusic'), DEPLOY.Inputs(root, altered).key('ui:AudioTests/testMusic'))
            for path in ('TrinketUITests/Support/Base.swift', 'Trinket/App.swift'):
                _, altered = self.commit_inputs(root, **{path: (root / path).read_text() + '// changed\n'})
                self.assertIsNone(DEPLOY.PhaseCache(cache.root, altered).proof('ui:AudioTests/testMusic'))

    def test_shared_extensions_and_referenced_test_classes_invalidate_dependents(self):
        with temporary_path() as root:
            self.content_fixture(root)
            _, initial = self.commit_inputs(root, **{'TrinketUITests/Battle/AudioTests.swift':
                'final class AudioTests: Base {\n    func testMusic() {}\n}\nextension Base { func shared() {} }\n'})
            _, changed = self.commit_inputs(root, **{'TrinketUITests/Battle/AudioTests.swift':
                'final class AudioTests: Base {\n    func testMusic() {}\n}\nextension Base { func shared() { fixed() } }\n'})
            self.assertNotEqual(initial.key('ui:ShopTests'), changed.key('ui:ShopTests'))
            self.assertEqual(changed.changed_cases(['TrinketUITests/Battle/AudioTests.swift']), ['AudioTests', 'ShopTests'])
            _, referenced = self.commit_inputs(root, **{
                'TrinketUITests/Smoke/ShopTests.swift': 'final class ShopTests: Base {\n    func testBuy() { AudioTests.helper() }\n}\n',
                'TrinketUITests/Battle/AudioTests.swift': 'final class AudioTests: Base {\n    func testMusic() {}\n    static func helper() {}\n}\n'})
            _, edited = self.commit_inputs(root, **{'TrinketUITests/Battle/AudioTests.swift':
                'final class AudioTests: Base {\n    func testMusic() {}\n    static func helper() { fixed() }\n}\n'})
            self.assertNotEqual(referenced.key('ui:ShopTests'), edited.key('ui:ShopTests'))

    def test_failed_ui_is_prioritized_and_cannot_reuse_previous_success_or_malformed_proof(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'checkout'
            root.mkdir()
            self.content_fixture(root)
            identity, inputs = self.commit_inputs(root)
            cache = DEPLOY.PhaseCache(Path(directory) / 'cache', inputs)
            phase = 'ui:ShopTests'
            cache.passed(phase, dict(commit=identity['build']['commit'], evidence='local', seconds=1), {})
            cache.passed('ui:ShopTests/testBuy', dict(commit=identity['build']['commit'], evidence='local', seconds=1), {})
            cache.failed('ui:ShopTests/testBuy')
            self.assertIsNone(cache.proof('ui:ShopTests/testBuy'))
            self.assertIsNone(cache.proof(phase))

            self.assertEqual(cache.failed_cases(), ['ShopTests'])
            commands = []
            state = Path(directory) / 'run.json'
            verification = DEPLOY.Verification(state, identity, True, execute=lambda command, **_: commands.append(command), cache=cache)
            args = type('Args', (), dict(ci_only=False, focused_only=True, no_build=True))()
            with patch.object(DEPLOY, 'capture', side_effect=lambda *args: identity['build']['commit'] if args[:2] == ('git', 'rev-parse') else ''), \
                    patch.object(DEPLOY, 'changed_since_release', return_value=['Trinket/App.swift']), \
                    patch.dict(DEPLOY.CRITICAL_CASES, {'audio': 'AudioTests/testMusic', 'purchase': 'ShopTests/testBuy'}, clear=True):
                DEPLOY.verify_hosted_beta(args, verification, identity)
            self.assertEqual(commands[0], ['./Scripts/test.sh', 'smoke', '--no-build', 'ShopTests'])
            self.assertFalse(cache.failed_cases())
            self.assertIsNotNone(cache.proof(phase))
            self.assertIsNone(DEPLOY.PhaseCache(cache.root, inputs).proof('ci'))
            proof = cache.path(phase, f'-{inputs.key(phase)}')
            value = json.loads(proof.read_text())
            value['result'] = True
            proof.write_text(json.dumps(value))
            self.assertIsNone(cache.proof(phase))
            proof.write_text('broken JSON')
            self.assertIsNone(cache.proof(phase))

    def test_only_changed_class_reruns_while_unchanged_critical_ui_uses_content_proof(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'checkout'
            root.mkdir()
            self.content_fixture(root)
            identity, inputs = self.commit_inputs(root)
            cache = DEPLOY.PhaseCache(Path(directory) / 'cache', inputs)
            cache.passed('ui:AudioTests/testMusic', dict(commit=identity['build']['commit'], evidence='local', seconds=100), {})
            identity, changed = self.commit_inputs(root, **{'TrinketUITests/Smoke/ShopTests.swift':
                'final class ShopTests: Base {\n    func testBuy() { fixed() }\n}\n'})
            cache.inputs = changed
            calls = []
            verification = DEPLOY.Verification(Path(directory) / 'new-run.json', identity, True,
                execute=lambda command, **_: calls.append(command), cache=cache)
            args = type('Args', (), dict(ci_only=False, focused_only=True, no_build=False))()
            with patch.dict(DEPLOY.os.environ, {'TRINKET_DEPLOY_FEEDBACK_BASE_COMMIT': 'previous'}), \
                    patch.object(DEPLOY, 'capture', side_effect=lambda *args: identity['build']['commit'] if args[:2] == ('git', 'rev-parse') else ''), \
                    patch.object(DEPLOY, 'changed_since_release', return_value=['TrinketUITests/Smoke/ShopTests.swift']), \
                    patch.object(DEPLOY.subprocess, 'run', side_effect=lambda command, **_: calls.append(command)), \
                    patch.dict(DEPLOY.CRITICAL_CASES, {'audio': 'AudioTests/testMusic', 'purchase': 'ShopTests/testBuy'}, clear=True):
                DEPLOY.verify_hosted_beta(args, verification, identity)
            self.assertEqual(calls, [['./Scripts/build-for-testing.sh', '--reuse', '--app-only'],
                                     ['./Scripts/test.sh', 'smoke', '--no-build', 'ShopTests']])
            self.assertIn('local_cache', verification.completed['ui:AudioTests/testMusic']['evidence'])

    def test_batch_checkpoints_only_complete_passed_selectors_and_resumes_the_failure(self):
        for complete in (True, False):
            with self.subTest(complete=complete), tempfile.TemporaryDirectory() as directory:
                root = Path(directory) / 'checkout'
                root.mkdir()
                self.content_fixture(root)
                identity, inputs = self.commit_inputs(root)
                cache = DEPLOY.PhaseCache(Path(directory) / 'cache', inputs)
                results = Path(directory) / 'results'
                results.mkdir()
                calls = []
                def execute(command, **options):
                    calls.append(command)
                    expected = json.loads(options['env']['TRINKET_DEPLOY_EXPECTED_CASES'])
                    self.assertEqual(expected, ['AudioTests/testMusic', 'ShopTests/testBuy'])
                    (results / 'batch-invocation.json').write_text(json.dumps(dict(
                        session_id=options['env']['TRINKET_DIAGNOSTICS_SESSION_ID'], label='ui',
                        action='test-without-building', result_bundle_complete=complete, result_bundle='batch.xcresult')))
                    raise subprocess.CalledProcessError(65, command)
                verification = DEPLOY.Verification(Path(directory) / 'state.json', identity, True, execute, cache)
                evidence = dict(summary=dict(result='Failed', passed=1, failed=1, skipped=0), tests=[
                    dict(id='AudioTests/testMusic()', result='Passed'), dict(id='ShopTests/testBuy()', result='Failed')])
                with patch.dict(DEPLOY.os.environ, RESULTS_DIR=str(results)), \
                        patch.object(DEPLOY.UI_RESULTS, 'parse_xcresult', return_value=evidence), \
                        patch.object(DEPLOY, 'capture', side_effect=lambda *args: identity['build']['commit']
                                     if args[:2] == ('git', 'rev-parse') else ''):
                    with self.assertRaises(subprocess.CalledProcessError):
                        verification.ui_batch('ui', ['AudioTests', 'ShopTests'])
                    self.assertEqual('ui:AudioTests' in verification.completed, complete)
                    self.assertNotIn('ui:ShopTests', verification.completed)
                    self.assertEqual(cache.proof('ui:AudioTests') is not None, complete)
                    verification.execute = lambda command, **_: calls.append(command)
                    verification.ui_batch('ui', ['AudioTests', 'ShopTests'])
                self.assertEqual(calls[-1][3:], ['ShopTests'] if complete else ['AudioTests', 'ShopTests'])

    def test_hosted_failure_selectors_are_read_only_from_failed_ui_jobs(self):
        jobs = [dict(id=1, name='tests / Build and smoke UI', conclusion='failure'),
                dict(id=2, name='tests / Unit tests (State)', conclusion='failure')]
        log = '''ordinary selected PassingTests/testSomething
1. test-failure: TrinketUITests (ShopTests/testBuy())
error: -[TrinketUITests.AudioTests testMusic] : Failed
'''
        with patch.object(DEPLOY, 'capture', return_value=log) as capture:
            self.assertEqual(DEPLOY.failed_ui_cases('owner/repo', jobs), ['AudioTests/testMusic', 'ShopTests/testBuy'])
            capture.assert_called_once_with('gh', 'api', 'repos/owner/repo/actions/jobs/1/logs')
    def test_beta_consumes_hosted_evidence_without_local_fallback(self):
        for hosted_smoke in (False, True):
            with self.subTest(hosted_smoke=hosted_smoke), tempfile.TemporaryDirectory() as directory:
                identity = dict(build=dict(commit='abc'), profile=dict(version='26.2'))
                calls = []
                verification = DEPLOY.Verification(Path(directory) / 'verification.json', identity, True,
                    execute=lambda command, **_: calls.append(command))
                args = type('Args', (), dict(ci_only=False, focused_only=False, no_build=False))()
                with patch.object(DEPLOY, 'wait_for_beta_ci', return_value=dict(smoke=hosted_smoke, run_id=42)), \
                        patch.object(DEPLOY, 'wait_for_release_ci', return_value=dict(run_id=43)), \
                        patch.object(DEPLOY, 'release_receipt', return_value=dict(identity=identity,
                            completed={f'ui:{name}': {} for name in DEPLOY.required_smoke_classes()})), \
                        patch.object(DEPLOY, 'capture', side_effect=lambda *c: 'abc' if c[:2] == ('git', 'rev-parse') else ''):
                    DEPLOY.verify_beta(args, verification, identity)
                    self.assertEqual(set(verification.completed), {'hosted-focused', 'ci', 'smoke'})
                    if not hosted_smoke:
                        verification.completed.clear()
                        args.ci_only = True
                        with self.assertRaisesRegex(ValueError, 'local fallback is disabled'):
                            DEPLOY.verify_beta(args, verification, identity)
                self.assertEqual(calls, [])

    def test_beta_preflight_does_not_inspect_or_boot_local_simulators(self):
        with patch.object(sys, 'argv', ['deploy-verification.py', '--mode', 'beta', '--preflight']), \
                patch.object(DEPLOY, 'profile', side_effect=AssertionError('local simulator queried')), \
                patch.object(DEPLOY.BUILD, 'identity', side_effect=AssertionError('native build queried')):
            DEPLOY.main()

    def test_hosted_receipt_requires_actual_profile_toolchain_and_complete_journeys(self):
        identity = dict(build=dict(commit='abc', xcode='27', sdk='iphonesimulator', sdk_version='27.1',
                                   sdk_build='abc', host_architecture='arm64'), profile=dict(version='26.2', build='23C54'))
        saved = dict(schema=1, identity=copy.deepcopy(identity),
                     completed={f'ui:{case}': dict(evidence='local') for case in DEPLOY.CRITICAL_CASES.values()})
        saved['completed'].update({f'ui:{name}': dict(evidence='local') for name in DEPLOY.required_smoke_classes()})
        DEPLOY.validate_release_receipt(saved, identity)
        for field in ('commit', 'xcode', 'sdk_version', 'sdk_build', 'host_architecture'):
            changed = copy.deepcopy(saved)
            changed['identity']['build'][field] = 'different'
            with self.assertRaises(ValueError):
                DEPLOY.validate_release_receipt(changed, identity)
        changed = copy.deepcopy(saved)
        changed['identity']['profile']['version'] = '27.1'
        with self.assertRaisesRegex(ValueError, 'profile'):
            DEPLOY.validate_release_receipt(changed, identity)
        changed = copy.deepcopy(saved)
        changed['identity']['profile']['build'] = '23C52'
        with self.assertRaisesRegex(ValueError, 'profile'):
            DEPLOY.validate_release_receipt(changed, identity)
        incomplete = copy.deepcopy(saved)
        incomplete['completed'].pop(f'ui:{DEPLOY.required_smoke_classes()[0]}')
        with self.assertRaisesRegex(ValueError, 'missing qualified Smoke'):
            DEPLOY.validate_release_receipt(incomplete, identity)
        denial = f'ui:{DEPLOY.CRITICAL_CASES["purchase"]}'
        gap = dict(kind='storekit-denial-unqualified', reason='Known test-service defect')
        newest = copy.deepcopy(saved)
        newest['identity']['profile'] = dict(version='27.0', build='24A434')
        del newest['completed'][denial]
        newest['coverage_gaps'] = {denial: gap}
        DEPLOY.validate_release_receipt(newest, newest['identity'])
        other = f'ui:{DEPLOY.CRITICAL_CASES["save"]}'
        for gaps, profile in (({denial: gap}, identity['profile']), ({other: gap}, newest['identity']['profile']),
                              ({denial: dict(gap, kind='runner-unavailable')}, newest['identity']['profile'])):
            invalid = copy.deepcopy(newest)
            invalid['identity']['profile'], invalid['coverage_gaps'] = profile, gaps
            with self.subTest(gaps=gaps), self.assertRaisesRegex(ValueError, 'unsupported coverage gap'):
                DEPLOY.validate_release_receipt(invalid, invalid['identity'])
        saved['completed'].pop(next(iter(saved['completed'])))
        with self.assertRaisesRegex(ValueError, 'missing critical'):
            DEPLOY.validate_release_receipt(saved, identity)

    def test_adaptive_release_receipt_accounts_for_every_gap_without_requiring_matching_runner_tools(self):
        identity = dict(build=dict(commit='abc', xcode='local'), profile=dict(selection='runner-available'))
        actual = dict(build=dict(commit='abc', xcode='runner', sdk='iphonesimulator', sdk_version='27.2',
                                 sdk_build='runner-sdk', host_architecture='arm64'),
                      profile=dict(version='27.2', build='24B8117'))
        selectors = [*DEPLOY.required_smoke_classes(), *DEPLOY.CRITICAL_CASES.values()]
        denial = DEPLOY.CRITICAL_CASES['purchase']
        proof = dict(schema=2, coverage_policy='runner-available-v1', identity=actual,
                     completed={f'ui:{name}': {} for name in selectors if name != denial},
                     coverage_gaps={f'ui:{denial}': dict(kind='storekit-denial-unqualified', reason='Known test-service defect')})
        DEPLOY.validate_release_receipt(proof, identity)
        for mutation in ('foreign-commit', 'unaccounted', 'unknown-gap', 'old-runtime'):
            invalid = copy.deepcopy(proof)
            if mutation == 'foreign-commit':
                invalid['identity']['build']['commit'] = 'other'
            elif mutation == 'unaccounted':
                invalid['coverage_gaps'] = {}
            elif mutation == 'unknown-gap':
                invalid['coverage_gaps'][f'ui:{denial}']['kind'] = 'test-failure'
            else:
                invalid['identity']['profile']['version'] = '18.0'
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                DEPLOY.validate_release_receipt(invalid, identity)

    def test_adaptive_ui_defer_requires_real_infrastructure_evidence(self):
        for infrastructure in (True, False):
            with self.subTest(infrastructure=infrastructure), temporary_path() as root:
                results = root / 'results'
                results.mkdir()
                def execute(command, **options):
                    log = root / 'failure.log'
                    log.write_text('Simulator boot timed out after 240s' if infrastructure else 'XCTAssertTrue failed - lost reward')
                    (results / 'fixture-invocation.json').write_text(json.dumps(dict(
                        session_id=options['env']['TRINKET_DIAGNOSTICS_SESSION_ID'], status='failed', exit_code=1,
                        classification='simulator-infrastructure' if infrastructure else 'test-failure',
                        raw_log_path=str(log))))
                    raise subprocess.CalledProcessError(1, command)
                verification = DEPLOY.Verification(root / 'proof.json', dict(profile=dict(build='24B8117')), True,
                                                    execute=execute, adaptive=True)
                with patch.dict(os.environ, RESULTS_DIR=str(results), DERIVED_DATA_PATH=str(root),
                                GITHUB_STEP_SUMMARY='', GITHUB_OUTPUT=''):
                    if infrastructure:
                        verification.ui_batch('smoke', ['SmokeShellTests'])
                        self.assertIn('ui:SmokeShellTests', verification.gaps)
                        self.assertNotIn('ui:SmokeShellTests', verification.completed)
                    else:
                        with self.assertRaises(subprocess.CalledProcessError):
                            verification.ui_batch('smoke', ['SmokeShellTests'])
                        self.assertEqual(verification.gaps, {})

    def test_release_proof_requires_exact_commit_branch_and_successful_qualified_step(self):
        run = dict(id=10, head_sha='abc', head_branch='main', event='workflow_dispatch',
                   status='completed', conclusion='success')
        job = dict(name='Qualified release journeys', conclusion='success',
                   steps=[dict(name='Verify all critical journeys on iOS 26.2', conclusion='success')])
        def status(runs, jobs):
            with patch.object(DEPLOY.REUSE, 'api', side_effect=[[dict(workflow_runs=runs)], [dict(jobs=jobs)]]):
                return DEPLOY.hosted_release_status('owner/repo', 'abc', 'main')
        self.assertEqual(status([run], [job])['conclusion'], 'success')
        for changes in ({'head_sha': 'old'}, {'head_branch': 'other'}, {'event': 'push'}):
            self.assertEqual(status([{**run, **changes}], [job])['status'], 'missing')
        for jobs in ([], [{**job, 'conclusion': 'skipped'}], [{**job, 'steps': []}]):
            with self.assertRaisesRegex(ValueError, 'qualified journey evidence'):
                status([run], jobs)
        self.assertEqual(status([{**run, 'conclusion': 'failure'}], [])['conclusion'], 'failure')

    def test_release_diff_preserves_git_paths_for_ui_selection(self):
        with temporary_path() as root:
            self.content_fixture(root)
            identity, _ = self.commit_inputs(root)
            old = 'TrinketUITests/Battle/AudioTests.swift'
            renamed = 'TrinketUITests/Battle/Audio\tChecks.swift'
            (root / old).rename(root / renamed)
            _, inputs = self.commit_inputs(root)
            with patch.dict(os.environ, GIT_DIR=str(root / '.git'), GIT_WORK_TREE=str(root)):
                paths = DEPLOY.changed_since_release(identity['build']['commit'])
                self.assertCountEqual(paths, [old, renamed])
                self.assertIn('AudioTests', inputs.changed_cases(paths))
                self.assertEqual(DEPLOY.changed_since_release('HEAD'), [])

    def test_hosted_verification_uses_the_configured_github_origin(self):
        for remote in ('https://github.com/owner/repo.git', 'git@github.com:owner/repo'):
            with self.subTest(remote=remote), patch.object(DEPLOY, 'capture', return_value=remote):
                self.assertEqual(DEPLOY.github_repository(), 'owner/repo')
        with patch.object(DEPLOY, 'capture', return_value='https://githubXcom/owner/repo.git'):
            with self.assertRaisesRegex(ValueError, 'GitHub origin'):
                DEPLOY.github_repository()

    def test_beta_selection_compares_shipping_changes_and_unknown_product_ownership_fails_broad(self):
        self.assertEqual(DEPLOY.focused_cases([]), [])
        self.assertEqual(DEPLOY.focused_cases(['Scripts/internal/testflight.rb', 'Docs/Platform/Release.md']), [])
        self.assertEqual(DEPLOY.focused_cases(['Packages/TrinketPersistence/Sources/Cloud/CloudSaveMerge.swift']),
                         [DEPLOY.CRITICAL_CASES['save']])
        self.assertEqual(DEPLOY.focused_cases(['StoreKit/Trinket.storekit']), [DEPLOY.CRITICAL_CASES['purchase']])
        self.assertEqual(DEPLOY.focused_cases(['Packages/BattleEngine/Sources/Combat.swift']), [DEPLOY.CRITICAL_CASES['battle']])
        for paths in (None, ['Trinket/App/ContentView.swift'], ['project.yml'], ['NewProductInput/input.json']):
            self.assertEqual(DEPLOY.focused_cases(paths), sorted(DEPLOY.CRITICAL_CASES.values()))
        # Selectors must exist as concrete non-inherited methods in their owner.
        retry = load_script('beta_selector_check', 'ci_ui_retry.py')
        self.assertEqual(set(retry.expected_cases(list(DEPLOY.CRITICAL_CASES.values()))), set(DEPLOY.CRITICAL_CASES.values()))

    def test_full_ui_requires_latest_executed_verified_job_and_actual_test_step(self):
        run = dict(id=10, head_sha='abc', head_branch='main', event='workflow_dispatch',
                   display_title='Trinket CI (verified)', status='completed', conclusion='success')
        job = dict(id=20, name='tests / Exhaustive UI (All)', conclusion='success', steps=[
            dict(name='Read exhaustive test classes', conclusion='success'),
            dict(name='Run ./.github/actions/test-job', conclusion='success'),
            dict(name='Record assessed exhaustive coverage', conclusion='success')])

        def status(runs, jobs):
            def api(path):
                if '/workflows/' in path:
                    return [dict(workflow_runs=runs)]
                return [dict(jobs=jobs.get(int(path.split('/runs/')[1].split('/')[0]), []))]
            with patch.object(DEPLOY.REUSE, 'api', side_effect=api):
                return DEPLOY.full_ui_ci_status('owner/repo', 'abc', 'main')

        self.assertTrue(status([run], {10: [job]})['passed'])
        for changed in ({'head_sha': 'old'}, {'head_branch': 'other'}, {'event': 'schedule'},
                        {'display_title': 'Trinket CI (latest)'}):
            self.assertEqual(status([{**run, **changed}], {10: [job]})['status'], 'missing')
        for changed in ({'conclusion': 'failure'}, {'conclusion': 'cancelled'}, {'conclusion': None},
                        {'steps': []}, {'steps': [job['steps'][0]]}):
            self.assertFalse(status([run], {10: [{**job, **changed}]})['passed'])
        for jobs in ([], [{**job, 'conclusion': 'skipped'}]):
            self.assertEqual(status([run], {10: jobs})['status'], 'missing')
        newer = {**run, 'id': 11}
        self.assertFalse(status([run, newer], {10: [job], 11: [{**job, 'conclusion': 'failure'}]})['passed'])
        self.assertTrue(status([run, newer], {10: [job], 11: [{**job, 'conclusion': 'skipped'}]})['passed'])

    def test_beta_full_ui_gate_records_hosted_proof_and_never_runs_local_suites(self):
        with tempfile.TemporaryDirectory() as directory:
            identity = dict(build=dict(commit='abc'))
            execute = []
            verification = DEPLOY.Verification(Path(directory) / 'proof.json', identity, True,
                execute=lambda command, **_: execute.append(command))
            args = type('Args', (), dict(ci_only=False, focused_only=False, require_full_ui=True))()
            with patch.object(DEPLOY, 'wait_for_beta_ci', return_value=dict(smoke=True)), \
                    patch.object(DEPLOY, 'wait_for_release_ci', return_value=dict(run_id=1)), \
                    patch.object(DEPLOY, 'release_receipt', return_value=dict(identity=identity,
                        completed={f'ui:{name}': {} for name in DEPLOY.required_smoke_classes()})), \
                    patch.object(DEPLOY, 'require_hosted_full_ui', return_value=dict(run_id=2)) as full, \
                    patch.object(DEPLOY, 'capture', side_effect=lambda *c: 'abc' if c[:2] == ('git', 'rev-parse') else ''):
                DEPLOY.verify_beta(args, verification, identity)
                full.assert_called_once_with('abc')
                self.assertIn('hosted-full-ui', verification.completed)
                full.side_effect = ValueError('FullUI failed')
                with self.assertRaisesRegex(ValueError, 'FullUI failed'):
                    DEPLOY.verify_beta(args, verification, identity)
            self.assertEqual(execute, [])

    def test_beta_ci_requires_latest_exact_commit_gate_and_actual_smoke_step(self):
        run = dict(id=10, head_sha='abc', head_branch='main', event='push', status='completed', conclusion='success')
        jobs = [dict(id=1, name='tests / CI OK', conclusion='success'),
                dict(id=2, name='tests / Build and smoke UI', conclusion='success',
                     steps=[dict(name='Run smoke on the build runner', conclusion='success'),
                            dict(name='Record completed Smoke execution', conclusion='success')])]
        def status(runs, selected=jobs):
            with patch.object(DEPLOY.REUSE, 'api', side_effect=[[dict(workflow_runs=runs)], [dict(jobs=selected)]]):
                return DEPLOY.beta_ci_status('owner/repo', 'abc', 'main')
        self.assertTrue(status([run])['smoke'])
        push = dict(run, display_title='Linux push (verified)')
        portable = dict(id=3, name='portable / Portable checks', conclusion='success')
        self.assertFalse(status([push], [portable])['smoke'])
        for result in ('skipped', 'failure'):
            with self.assertRaisesRegex(ValueError, 'no successful CI OK'):
                status([push], [dict(portable, conclusion=result)])
        self.assertNotIn('needs_full_ci', status([run]))
        with self.assertRaisesRegex(ValueError, 'Release CI lacks'):
            status([{**run, 'event': 'workflow_dispatch', 'display_title': 'Trinket CI (release)'}])
        self.assertFalse(status([run], jobs[:1])['smoke'])
        for changes in ({'head_sha': 'old'}, {'head_branch': 'other'}, {'event': 'schedule'},
                        {'event': 'workflow_dispatch', 'display_title': 'Trinket CI (latest)'}):
            self.assertEqual(status([{**run, **changes}])['status'], 'missing')
        for conclusion in ('skipped', 'failure', 'cancelled'):
            self.assertEqual(status([{**run, 'conclusion': conclusion}])['conclusion'], conclusion)
        with self.assertRaisesRegex(ValueError, 'no successful CI OK'):
            status([run], jobs[1:])
        self.assertEqual(status([run, {**run, 'id': 11, 'conclusion': 'failure'}])['conclusion'], 'failure')

    def test_successful_scoped_push_does_not_dispatch_a_second_build(self):
        scoped = dict(run_id=11, status='completed', conclusion='success', smoke=False)
        with patch.object(DEPLOY, 'github_repository', return_value='owner/repo'), \
             patch.object(DEPLOY, 'origin_default_branch', return_value='main'), \
             patch.object(DEPLOY, 'beta_ci_status', return_value=scoped), \
             patch.object(DEPLOY, 'capture') as dispatch:
            self.assertEqual(DEPLOY.wait_for_beta_ci('abc'), scoped)
            dispatch.assert_not_called()

    def test_beta_accepts_proven_standard_checks_without_claiming_advisory_success(self):
        run = dict(id=10, head_sha='abc', head_branch='main', event='workflow_dispatch',
                   display_title='Trinket CI (verified)', status='completed', conclusion='failure')
        jobs = [dict(id=1, name='tests / CI OK', conclusion='success'),
                dict(id=2, name='tests / Build and smoke UI', conclusion='success',
                     steps=[dict(name='Run smoke on the build runner', conclusion='success'),
                            dict(name='Record completed Smoke execution', conclusion='success')]),
                dict(id=3, name='tests / Exhaustive UI (All)', conclusion='failure')]
        artifacts = [dict(name='build-derived-data-10-1', expired=False)]
        responses = [[dict(workflow_runs=[run])], [dict(jobs=jobs)], [dict(artifacts=artifacts)]]
        with patch.object(DEPLOY.REUSE, 'api', side_effect=responses), \
                patch.object(DEPLOY.REUSE, 'screenshot_only_failure', return_value=True), \
                patch.object(DEPLOY.REUSE, 'proof', return_value={'standard': 'true'}) as proof:
            result = DEPLOY.beta_ci_status('owner/repo', 'abc', 'main')
        self.assertEqual(result['conclusion'], 'failure')
        self.assertTrue(result['standard_passed'])
        self.assertTrue(result['smoke'])
        proof.assert_called_once_with(run, jobs, artifacts, 'abc', 'main', history=jobs, screenshot_failure=True)

        with patch.object(DEPLOY, 'capture', side_effect=['https://github.com/owner/repo.git', 'origin/main']), \
                patch.object(DEPLOY, 'beta_ci_status', return_value=result):
            self.assertEqual(DEPLOY.wait_for_beta_ci('abc'), result)
        responses = [[dict(workflow_runs=[run])], [dict(jobs=jobs)], [dict(artifacts=artifacts)]]
        with patch.object(DEPLOY.REUSE, 'api', side_effect=responses), \
                patch.object(DEPLOY.REUSE, 'screenshot_only_failure', return_value=True), \
                patch.object(DEPLOY.REUSE, 'proof', return_value=None), \
                patch.object(DEPLOY, 'failed_ui_cases', return_value=[]):
            self.assertFalse(DEPLOY.beta_ci_status('owner/repo', 'abc', 'main')['standard_passed'])

    def test_ui_overlaps_hosted_verification_and_missing_proof_runs_all_remaining_checks(self):
        for hosted in (None, {'run-id': '10'}):
            with self.subTest(hosted=hosted), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / 'verification.json'
                commands = []
                def capture(*command):
                    if command[:2] == ('git', 'rev-parse'):
                        return 'abc'
                    if command[0] == 'git':
                        return ''
                    if command[0] == 'bash':
                        return 'OnePackage\nTwoPackage'
                    return 'SecondTests FirstTests'
                with patch.dict(DEPLOY.os.environ, {'TRINKET_DEPLOY_VERIFICATION_STATE': str(path)}), \
                        patch.object(sys, 'argv', ['deploy-verification.py']), \
                        patch.object(DEPLOY, 'profile', return_value={'runtime': '26.2'}), \
                        patch.object(DEPLOY.BUILD, 'identity', return_value={'commit': 'abc'}), \
                        patch.object(DEPLOY, 'capture', side_effect=capture), \
                        patch.object(DEPLOY, 'hosted_proof', return_value=hosted), \
                        patch.object(DEPLOY.subprocess, 'run', side_effect=lambda command, **_: commands.append(command)):
                    DEPLOY.main()
                self.assertEqual(commands[:3], [
                    ['./Scripts/build-for-testing.sh', '--reuse', '--app-only'],
                    ['./Scripts/test.sh', 'ui', '--no-build', 'FirstTests'],
                    ['./Scripts/test.sh', 'ui', '--no-build', 'SecondTests']])
                if hosted:
                    self.assertEqual(len(commands), 3)
                else:
                    self.assertEqual(commands[3:], [
                        ['./Scripts/ci-gate.sh'], ['./Scripts/build-for-testing.sh', '--reuse'],
                        ['./Scripts/test-package.sh', '--no-build', 'OnePackage'],
                        ['./Scripts/test-package.sh', '--no-build', 'TwoPackage']])
                self.assertEqual(set(json.loads(path.read_text())['completed']),
                                 {'ui:FirstTests', 'ui:SecondTests', 'gate', 'unit:OnePackage', 'unit:TwoPackage'})

    def test_failed_phase_is_retried_without_repeating_success_and_changed_inputs_invalidate(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'verification.json'
            identity = dict(build=dict(commit='abc', xcode='27', sdk='27', host='arm64'),
                            profile=dict(runtime='26.2'), root='checkout')
            calls = []
            def execute(command, check):
                calls.append(command)
                if command == ['fail']:
                    raise subprocess.CalledProcessError(1, command)
            def capture(*command):
                return 'abc' if command[:2] == ('git', 'rev-parse') else ''
            with patch.object(DEPLOY, 'capture', side_effect=capture):
                run = DEPLOY.Verification(path, identity, True, execute)
                run.phase('unit', ['pass'])
                with self.assertRaises(subprocess.CalledProcessError):
                    run.phase('ui', ['fail'])
                self.assertEqual(set(json.loads(path.read_text())['completed']), {'unit'})
                resumed = DEPLOY.Verification(path, identity, True, execute)
                resumed.phase('unit', ['pass'])
                resumed.phase('ui', ['fixed'])
                self.assertEqual(calls, [['pass'], ['fail'], ['fixed']])
                for changed in ('build', 'profile', 'root'):
                    altered = copy.deepcopy(identity)
                    altered[changed] = 'different'
                    self.assertFalse(DEPLOY.Verification(path, altered, True, execute).completed)
                self.assertFalse(DEPLOY.Verification(path, identity, False, execute).completed)
                with patch.object(DEPLOY, 'capture', return_value=' M source.swift'):
                    with self.assertRaisesRegex(ValueError, 'Source changed'):
                        resumed.phase('another', ['pass'])
                self.assertNotIn('another', json.loads(path.read_text())['completed'])

    def test_incomplete_profile_fails_before_querying_or_building(self):
        with patch.dict(DEPLOY.os.environ, {'TRINKET_SIM_OS_VERSION': '26.2'}, clear=True), \
                patch.object(DEPLOY.PROFILES, 'simctl') as simctl:
            with self.assertRaisesRegex(ValueError, 'requires TRINKET_SIM_DEVICE_TYPE'):
                DEPLOY.profile()
            simctl.assert_not_called()

    def test_default_profile_is_newest_supported_and_explicit_unavailable_profile_never_falls_back(self):
        phone = DEPLOY.RELEASE_DEVICE
        duo = 'com.apple.CoreSimulator.SimDeviceType.iPhone-Duo'
        runtimes = dict(runtimes=[
            dict(identifier=f'ios-{version}', version=version, buildversion=build, isAvailable=True, platform='iOS',
                 supportedDeviceTypes=[dict(identifier=device)])
            for version, build, device in (('26.2', '23C54', phone), ('27.0', '24A434', phone), ('27.1', '24A94232', duo))])
        devices = dict(devicetypes=[dict(identifier=phone, name='iPhone 17 Pro'), dict(identifier=duo, name='iPhone Duo')])
        with patch.dict(DEPLOY.os.environ, {}, clear=True), \
                patch.object(DEPLOY.PROFILES, 'simctl', side_effect=[json.dumps(runtimes), json.dumps(devices)]):
            self.assertEqual(DEPLOY.profile(), dict(device=phone, runtime='ios-27.0', version='27.0', build='24A434'))
            self.assertEqual(DEPLOY.os.environ['TRINKET_SIM_OS_VERSION'], '27.0')
        with patch.dict(DEPLOY.os.environ, dict(TRINKET_SIM_DEVICE_TYPE=devices['devicetypes'][0]['identifier'],
                                             TRINKET_SIM_OS_VERSION='18.0'), clear=True), \
                patch.object(DEPLOY.PROFILES, 'simctl', side_effect=[json.dumps(runtimes), json.dumps(devices)]):
            with self.assertRaisesRegex(ValueError, 'unavailable iOS 18.0'):
                DEPLOY.profile()

    def test_hosted_preflight_accepts_available_builds_and_rejects_missing_identity(self):
        for build in ('24B8117', None):
            selected = dict(device=DEPLOY.RELEASE_DEVICE, runtime='ios-27.0', version='27.0', build='24A434')
            if build is None:
                selected.pop('build')
            else:
                selected['build'] = build
            with self.subTest(build=build), \
                    patch.dict(DEPLOY.os.environ, {'GITHUB_ACTIONS': 'true'}, clear=True), \
                    patch.object(sys, 'argv', ['deploy-verification.py', '--mode', 'hosted-beta', '--preflight']), \
                    patch.object(DEPLOY, 'profile', return_value=selected), \
                    patch.object(DEPLOY.BUILD, 'identity', side_effect=AssertionError('native build queried')):
                if build is None:
                    with self.assertRaisesRegex(ValueError, 'runtime with build identity'):
                        DEPLOY.main()
                else:
                    DEPLOY.main()

    def test_ui_batch_cannot_checkpoint_passes_from_an_old_or_unknown_guest_build(self):
        for build in ('23C54', '23C52', None):
            with self.subTest(build=build), temporary_path() as root:
                self.content_fixture(root)
                identity, _ = self.commit_inputs(root)
                identity['profile']['build'] = '23C54'
                cache = DEPLOY.PhaseCache(root / 'cache', DEPLOY.Inputs(root, identity))
                verification = DEPLOY.Verification(root / 'run.json', identity, True, execute=lambda *a, **k: None, cache=cache)
                manifest = root / 'invocation.json'
                manifest.write_text(json.dumps(dict(action='test-without-building', result_bundle_complete=True,
                                                     result_bundle=str(root / 'test.xcresult'))))
                summary = dict(devicesAndConfigurations=[dict(device=dict(osBuildNumber=build, osVersion='26.2'))])
                with patch.object(DEPLOY.UI_RESULTS, 'new_manifest', return_value=manifest), \
                        patch.object(DEPLOY, 'capture', side_effect=lambda *command: json.dumps(summary)
                                     if command[0] == 'xcrun' else identity['build']['commit']
                                     if command[:2] == ('git', 'rev-parse') else ''):
                    if build == '23C54':
                        verification.ui_batch('smoke', ['ShopTests'])
                        self.assertEqual(verification.completed['ui:ShopTests']['evidence']['runtime_devices'][0]['osBuildNumber'], build)
                    else:
                        with self.assertRaisesRegex(ValueError, 'runtime build'):
                            verification.ui_batch('smoke', ['ShopTests'])
                        self.assertEqual(verification.completed, {})
                        self.assertIsNone(cache.proof('ui:ShopTests'))


if __name__ == '__main__':
    unittest.main()
