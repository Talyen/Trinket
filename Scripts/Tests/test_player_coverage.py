"""Requested profiles fail closed and retain the verdict for each journey."""
from __future__ import annotations

import json
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from contextlib import contextmanager, redirect_stdout
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from script_test_support import ROOT, load_script, run_captured, write_executable, write_json, temporary_path

MODULE = load_script('coverage_profiles', 'coverage_profiles.py')


class PlayerCoverageTests(unittest.TestCase):
    def setUp(self):
        environment = patch.dict(os.environ, {'GITHUB_ACTIONS': 'false'})
        environment.start()
        self.addCleanup(environment.stop)
        components = patch.object(MODULE, 'prepare_components')
        components.start()
        self.addCleanup(components.stop)

    def test_hosted_profiles_warm_the_selected_runtime_before_boot(self):
        runtime = dict(identifier='ios-27.0', version='27.0', buildversion='24A434')
        for profile, hosted in (('compact', True), ('tablet', True), ('compact', False)):
            with self.subTest(profile=profile, hosted=hosted), \
                    patch.object(sys, 'argv', ['coverage_profiles.py', 'prepare', '--name', profile]), \
                    patch.dict(os.environ, {'GITHUB_ACTIONS': str(hosted).lower()}), \
                    patch.object(MODULE, 'prepare_profile', return_value=runtime) as prepare, \
                    patch.object(MODULE, 'start_device_ui'), \
                    patch.object(MODULE.subprocess, 'run') as command:
                self.assertEqual(MODULE.main(), 0)
                prepare.assert_called_once_with(profile)
                if hosted:
                    command.assert_called_once_with(
                        ['xcrun', 'simctl', 'runtime', 'dyld_shared_cache', 'update', 'ios-27.0'],
                        check=True, timeout=300, stdout=None)
                else:
                    command.assert_not_called()

    def test_profile_simctl_queries_have_a_deadline(self):
        with patch.object(MODULE.subprocess, 'check_output', return_value='inventory\n') as query:
            self.assertEqual(MODULE.simctl('list', 'runtimes', '-j'), 'inventory')
        query.assert_called_once_with(['xcrun', 'simctl', 'list', 'runtimes', '-j'], text=True, timeout=30)
        timeout = subprocess.TimeoutExpired('simctl', 30)
        with patch.object(MODULE.subprocess, 'check_output', side_effect=[timeout, 'inventory\n']) as query:
            self.assertEqual(MODULE.simctl('list', 'runtimes', '-j'), 'inventory')
            self.assertEqual([call.kwargs['timeout'] for call in query.call_args_list], [30, 30])
        with patch.object(MODULE.subprocess, 'check_output', side_effect=[timeout, timeout]) as query:
            with self.assertRaises(subprocess.TimeoutExpired):
                MODULE.simctl('list', 'runtimes', '-j')
            self.assertEqual(query.call_count, 2)
        with patch.object(MODULE.subprocess, 'check_output', side_effect=[timeout, 'large\n']) as query:
            self.assertEqual(MODULE.simctl('ui', 'owned', 'content_size'), 'large')
            self.assertEqual([call.kwargs['timeout'] for call in query.call_args_list], [30, 30])
        with patch.object(MODULE.subprocess, 'check_output', side_effect=timeout) as query:
            with self.assertRaises(subprocess.TimeoutExpired):
                MODULE.simctl('ui', 'owned', 'content_size', 'large')
            query.assert_called_once()

    def test_hosted_missing_runtime_does_not_start_a_download(self):
        with patch.dict(os.environ, {'GITHUB_ACTIONS': 'true'}), \
                patch.object(MODULE, 'simctl', side_effect=[json.dumps({'devicetypes': [dict(identifier='phone')]}),
                                                           json.dumps({'runtimes': []})]), \
                patch.object(MODULE.subprocess, 'run') as download, \
                self.assertRaises(MODULE.CapabilityUnavailable):
            MODULE.prepare_runtime('phone', 26)
        download.assert_not_called()

    def test_older_ios_is_never_downloaded(self):
        types = json.dumps({'devicetypes': [dict(identifier='phone')]})
        installed = json.dumps({'runtimes': [dict(identifier='ios-27.0', version='27.0', platform='iOS', isAvailable=True)]})
        for arguments in ((26,), (26, '26.2'), (18,)):
            with self.subTest(arguments=arguments), \
                    patch.object(MODULE, 'simctl', side_effect=[types, installed]), \
                    patch.object(MODULE.subprocess, 'run') as download, \
                    self.assertRaisesRegex(ValueError, 'will not be downloaded'):
                MODULE.prepare_runtime('phone', *arguments)
            download.assert_not_called()

    def test_hosted_resolution_reuses_a_runner_device_and_keeps_id_stdout_clean(self):
        runtime = dict(identifier='ios-26', version='26.2', platform='iOS', isAvailable=True, buildversion='23C54')
        inventory = [json.dumps(dict(runtimes=[runtime])), json.dumps(dict(devicetypes=[dict(identifier='phone')])),
                     json.dumps(dict(devices={'ios-26': [dict(udid='stock', name='Stock iPhone',
                                                             deviceTypeIdentifier='phone', state='Booted')]}))]
        output = io.StringIO()
        with patch.dict(os.environ, GITHUB_ACTIONS='true', TRINKET_SIM_DEVICE_TYPE='phone',
                        TRINKET_SIM_OS_MAJOR='26', TRINKET_SIM_OS_VERSION='26.2', TRINKET_SIM_OS_BUILD='23C54'), \
                patch.object(MODULE, 'simctl', side_effect=inventory), \
                patch.object(MODULE.subprocess, 'run') as rename, redirect_stdout(output):
            MODULE.resolve('Trinket Agent 1')
        self.assertEqual(output.getvalue(), 'phone\tios-26\tstock\n')
        rename.assert_called_once_with(['xcrun', 'simctl', 'rename', 'stock', 'Trinket Agent 1'],
                                       check=True, timeout=30, stdout=sys.stderr)

    def test_explicit_runtime_and_device_requests_never_fall_back(self):
        runtimes = [dict(identifier=f'ios-{version}', version=version, platform='iOS', isAvailable=True)
                    for version in ('26.9', '26.10', '27.1', '18.0', '18.7')]
        types = [dict(identifier='compact')]
        self.assertEqual(MODULE.select_profile(runtimes, types, 'compact', 26)['identifier'], 'ios-26.10')
        self.assertEqual(MODULE.select_profile(runtimes, types, 'compact', 18)['identifier'], 'ios-18.7')
        for requested_type, major in [('tablet', 26), ('compact', 25)]:
            with self.subTest(device=requested_type, major=major), self.assertRaisesRegex(ValueError, 'unavailable'):
                MODULE.select_profile(runtimes, types, requested_type, major)
        runtimes[2]['supportedDeviceTypes'] = [dict(identifier='tablet')]
        with self.assertRaisesRegex(ValueError, 'incompatible'):
            MODULE.select_profile(runtimes, types, 'compact', 27)

    def test_exact_runtime_does_not_switch_to_newer_or_incompatible_minor(self):
        runtimes = [dict(identifier='ios-27.0', version='27.0', platform='iOS', isAvailable=True,
                         supportedDeviceTypes=[dict(identifier='phone')]),
                    dict(identifier='ios-27.1', version='27.1', platform='iOS', isAvailable=True,
                         supportedDeviceTypes=[dict(identifier='duo')])]
        types = [dict(identifier='phone')]
        self.assertEqual(MODULE.select_profile(runtimes, types, 'phone', 27, '27.0.0')['identifier'], 'ios-27.0')
        for version, error in [('27.2', 'unavailable'), ('27.1', 'incompatible'), ('26.0', 'conflicting'), ('27', 'invalid')]:
            with self.subTest(version=version), self.assertRaisesRegex(ValueError, error):
                MODULE.select_profile(runtimes, types, 'phone', 27, version)

    def test_runtime_version_ties_select_the_newest_build_in_either_inventory_order(self):
        older = dict(identifier='ios-26.2', version='26.2.0', buildversion='23C52',
                     platform='iOS', isAvailable=True)
        newer = dict(older, version='26.2', buildversion='23C54')
        for runtimes in ([older, newer], [newer, older]):
            for version in (None, '26.2'):
                with self.subTest(inventory=runtimes, version=version):
                    self.assertEqual(MODULE.select_profile(runtimes, [dict(identifier='phone')],
                                                          'phone', 26, version), newer)
                    self.assertEqual(MODULE.select_profile(runtimes, [dict(identifier='phone')],
                                                          'phone', 26, version, build='23C52'), older)
        with self.assertRaisesRegex(ValueError, 'unavailable iOS 26.2 build 23C54'):
            MODULE.select_profile([older], [dict(identifier='phone')], 'phone', 26, '26.2', build='23C54')
        with self.assertRaisesRegex(ValueError, 'invalid exact iOS build'):
            MODULE.select_profile([newer], [dict(identifier='phone')], 'phone', 26, build='invalid')

    def test_parallel_runtime_trains_select_the_newest_compatible_minor(self):
        phone = dict(identifier='ios-27.1', version='27.1', buildversion='24A94232',
                     platform='iOS', isAvailable=True, supportedDeviceTypes=[dict(identifier='phone')])
        duo = dict(phone, buildversion='24A94425', supportedDeviceTypes=[dict(identifier='duo')])
        for runtimes in ([phone, duo], [duo, phone]):
            for version in (None, '27.1'):
                with self.subTest(inventory=runtimes, version=version):
                    self.assertEqual(MODULE.select_profile(runtimes, [dict(identifier='phone')],
                                                          'phone', 27, version), phone)
        for runtimes in ([phone, dict(duo, version='27.2')], [dict(duo, version='27.2'), phone]):
            self.assertEqual(MODULE.select_profile(runtimes, [dict(identifier='phone')], 'phone', 27), phone)
            with self.assertRaisesRegex(ValueError, 'incompatible'):
                MODULE.select_profile(runtimes, [dict(identifier='phone')], 'phone', 27, '27.2')

    def test_runtime_preparation_installs_missing_major_and_validates_the_result(self):
        for name, architecture, variant, version in [('compact', 'arm64', 'arm64', '27.0'),
                                                      ('tablet', 'x86_64', 'universal', '27.0')]:
            device, major = MODULE.PROFILES[name]
            types = json.dumps({'devicetypes': [dict(identifier=device)]})
            missing = json.dumps({'runtimes': []})
            available = json.dumps({'runtimes': [dict(identifier=f'ios-{major}', version=version, buildversion='24A434',
                                                       platform='iOS', isAvailable=True)]})
            with self.subTest(profile=name), patch.object(MODULE.platform, 'machine', return_value=architecture), \
                    patch.object(MODULE, 'simctl', side_effect=[types, missing, available]), \
                    patch.object(MODULE.subprocess, 'run') as install:
                MODULE.prepare_profile(name)
                install.assert_called_once_with(
                    ['xcodebuild', '-downloadPlatform', 'iOS', '-buildVersion', version,
                     '-architectureVariant', variant], check=True, timeout=1800)
            installed = json.dumps({'runtimes': [dict(identifier=f'ios-{major}', version=f'{major}.0',
                                                       platform='iOS', isAvailable=True)]})
            with patch.object(MODULE, 'simctl', side_effect=[types, installed]), \
                    patch.object(MODULE.subprocess, 'run') as install:
                MODULE.prepare_profile(name)
                install.assert_not_called()
            with patch.object(MODULE, 'simctl', side_effect=[types, missing, missing]), \
                    patch.object(MODULE.subprocess, 'run'), self.assertRaisesRegex(ValueError, f'unavailable iOS {major}'):
                MODULE.prepare_profile(name)

    def test_exact_runtime_preparation_installs_the_requested_minor_despite_a_newer_one(self):
        device = 'com.apple.CoreSimulator.SimDeviceType.iPhone-17-Pro'
        types = json.dumps({'devicetypes': [dict(identifier=device)]})
        newer = dict(identifier='ios-27.5', version='27.5', platform='iOS', isAvailable=True)
        for version in ('27.0', '27.2'):
            exact = dict(identifier=f'ios-{version}', version=version, platform='iOS', isAvailable=True)
            with self.subTest(version=version), \
                    patch.object(MODULE, 'simctl', side_effect=[types, json.dumps({'runtimes': [newer]}),
                        json.dumps({'runtimes': [newer, exact]})]), \
                    patch.object(MODULE.platform, 'machine', return_value='arm64'), \
                    patch.object(MODULE.subprocess, 'run') as install:
                self.assertEqual(MODULE.prepare_runtime(device, 27, version), exact)
                install.assert_called_once_with(
                    ['xcodebuild', '-downloadPlatform', 'iOS', '-buildVersion', version,
                     '-architectureVariant', 'arm64'], check=True, timeout=1800)

    def test_exact_build_is_installed_and_validated_even_when_the_version_is_present(self):
        device = 'phone'
        types = json.dumps({'devicetypes': [dict(identifier=device)]})
        older = dict(identifier='ios-27.0', version='27.0', buildversion='24A400', platform='iOS', isAvailable=True)
        qualified = dict(older, buildversion='24A434')
        for downloaded in (older, qualified):
            with self.subTest(downloaded=downloaded['buildversion']), \
                    patch.object(MODULE, 'simctl', side_effect=[types, json.dumps({'runtimes': [older]}),
                        json.dumps({'runtimes': [downloaded]})]), \
                    patch.object(MODULE.platform, 'machine', return_value='arm64'), \
                    patch.object(MODULE.subprocess, 'run') as install:
                if downloaded == qualified:
                    self.assertEqual(MODULE.prepare_runtime(device, 27, '27.0', build='24A434'), qualified)
                else:
                    with self.assertRaisesRegex(ValueError, 'unavailable iOS 27.0 build 24A434'):
                        MODULE.prepare_runtime(device, 27, '27.0', build='24A434')
                install.assert_called_once_with(
                    ['xcodebuild', '-downloadPlatform', 'iOS', '-buildVersion', '24A434',
                     '-architectureVariant', 'arm64'], check=True, timeout=1800)
        with patch.dict(os.environ, dict(TRINKET_SIM_DEVICE_TYPE=device, TRINKET_SIM_OS_VERSION='27.0',
                                        TRINKET_SIM_OS_BUILD='24A434')), \
                patch.object(MODULE, 'simctl', side_effect=[json.dumps({'runtimes': [older]}), types]), \
                self.assertRaisesRegex(ValueError, 'unavailable iOS 27.0 build 24A434'):
            MODULE.resolve('owned')

    def test_native_text_size_restores_after_body_or_setting_failure(self):
        for fail in ('body', 'setting'):
            current, events = ['medium'], []
            def run(*args):
                events.append(args)
                if len(args) == 4:
                    current[0] = args[-1]
                    if fail == 'setting' and args[-1] == 'large':
                        raise RuntimeError('failed setter')
                return current[0]
            with self.subTest(fail=fail), self.assertRaises(RuntimeError):
                with MODULE.native_text_size('owned', run) as apply:
                    apply('large')
                    raise RuntimeError('journey failed')
            self.assertEqual(current[0], 'medium')
            self.assertIn(('ui', 'owned', 'content_size', 'medium'), events)
        with self.assertRaisesRegex(ValueError, 'unavailable'):
            with MODULE.native_text_size('owned', lambda *args: 'unsupported'):
                self.fail('must not start unsupported profile')

    def test_native_reduce_motion_is_read_back_and_restored_even_when_never_set(self):
        for original, restored in ((None, 'false'), ('0', 'false'), ('1', 'true')):
            stored, writes = [original], []
            def run(*args):
                if args[3] == 'write':
                    writes.append(args[-1])
                    stored[0] = '1' if args[-1] == 'true' else '0'
                elif stored[0] is None:
                    raise subprocess.CalledProcessError(1, 'defaults read')
                return stored[0]
            with self.subTest(original=original), self.assertRaisesRegex(RuntimeError, 'journey failed'):
                with MODULE.native_reduce_motion('owned', run) as apply:
                    apply(True)
                    raise RuntimeError('journey failed')
            self.assertEqual(writes, ['true', restored])
        with self.assertRaisesRegex(ValueError, 'did not change'):
            with MODULE.native_reduce_motion('owned', lambda *args: '0') as apply:
                apply(True)

    def test_duo_preparation_requires_27_1_even_when_27_0_is_installed(self):
        device, major = MODULE.PROFILES['duo']
        types = json.dumps({'devicetypes': [dict(identifier=device)]})
        older = dict(identifier='ios-27.0', version='27.0', platform='iOS', isAvailable=True)
        supported = dict(identifier='ios-27.1', version='27.1', platform='iOS', isAvailable=True,
                         supportedDeviceTypes=[dict(identifier=device)])
        with patch.object(MODULE, 'simctl', side_effect=[types, json.dumps({'runtimes': [older]}),
                json.dumps({'runtimes': [older, supported]})]), \
                patch.object(MODULE.platform, 'machine', return_value='arm64'), \
                patch.object(MODULE.subprocess, 'run') as install:
            MODULE.prepare_profile('duo')
            install.assert_called_once_with(
                ['xcodebuild', '-downloadPlatform', 'iOS', '-buildVersion', '27.1',
                 '-architectureVariant', 'arm64'], check=True, timeout=1800)
        with self.assertRaisesRegex(ValueError, 'unavailable iOS 27.1'):
            MODULE.select_profile([older], [dict(identifier=device)], device, major)
        self.assertEqual(MODULE.select_profile([older, supported], [dict(identifier=device)], device, major), supported)

    def test_failed_profile_is_recorded_and_other_settings_still_execute(self):
        for policy in [(), ('all',), ('representative',)]:
            current, writes, reads, motion = ['large'], [], [], []
            @contextmanager
            def reduce_motion(_):
                yield motion.append
            def run(*args):
                if len(args) == 4:
                    current[0] = args[-1]
                    writes.append(args[-1])
                else:
                    reads.append(current[0])
                return current[0]
            with tempfile.TemporaryDirectory() as temporary, patch.dict(os.environ, {'RESULTS_DIR': '/fixture/built-results'}), \
                    patch.object(MODULE, 'record_identity'), \
                    patch.object(MODULE, 'simctl', side_effect=run), \
                    patch.object(MODULE.subprocess, 'run', side_effect=[SimpleNamespace(returncode=1),
                        SimpleNamespace(returncode=0), SimpleNamespace(returncode=0)]) as command:
                # Default arguments bind at definition time: inject the native-setting
                # context through its real implementation with the controlled runner.
                native = MODULE.native_text_size
                with patch.object(MODULE, 'native_text_size', side_effect=lambda udid: native(udid, run)), \
                        patch.object(MODULE, 'native_reduce_motion', side_effect=reduce_motion):
                    output = Path(temporary) / 'profiles'
                    self.assertEqual(MODULE.run_profiles('owned', output, *policy), 1)
                rows = json.loads((output / 'profiles.json').read_text())
                self.assertEqual([row['status'] for row in rows], ['failed', 'passed', 'passed'])
                self.assertEqual([call.args[0] for call in command.call_args_list],
                                 [['./Scripts/test.sh', 'ui', '--no-build', 'CriticalAccessibilityUITests']] * 3)
                self.assertEqual(current[0], 'large')
                self.assertEqual(writes, [MODULE.TEXT_SIZES[1], 'large'])
                self.assertEqual(motion, [False, False, True])
                self.assertEqual(reads, ['large', MODULE.TEXT_SIZES[1], 'large'])
                self.assertEqual([row['nativeAuditsRequested'] for row in rows],
                                 [False, True, False] if policy == ('representative',) else [True] * 3)
                self.assertEqual([call.kwargs['env']['TEST_RUNNER_TRINKET_PROFILE_AUDIT_POLICY']
                                  for call in command.call_args_list], [policy[0] if policy else 'all'] * 3)
                environment = command.call_args.kwargs['env']
                self.assertEqual(environment['RESULTS_DIR'], '/fixture/built-results')
                self.assertEqual(environment['TRINKET_UI_PLAN'], 'Profiles')
                self.assertEqual(environment['TEST_RUNNER_TRINKET_PROFILE_REDUCE_MOTION'], '1')
        with self.assertRaisesRegex(ValueError, 'unsupported native audit policy'):
            MODULE.run_profiles('owned', Path('/unused'), 'typo')

    def test_identity_inventory_failure_preserves_executed_profiles_and_restored_settings(self):
        events = []
        @contextmanager
        def settings(*_):
            try:
                yield lambda size: events.append(size)
            finally:
                events.append('settings restored')
        def execute(*_, **__):
            events.append('test')
            return SimpleNamespace(returncode=0)
        def identity(*_):
            events.append('identity')
            raise subprocess.TimeoutExpired('simctl list devices', 30)
        with tempfile.TemporaryDirectory() as temporary, \
                patch.object(MODULE, 'native_text_size', side_effect=settings), \
                patch.object(MODULE, 'native_reduce_motion', side_effect=settings), \
                patch.object(MODULE, 'record_identity', side_effect=identity), \
                patch.object(MODULE.subprocess, 'run', side_effect=execute):
            output = Path(temporary) / 'profiles'
            with self.assertRaises(subprocess.TimeoutExpired):
                MODULE.run_profiles('owned', output)
            self.assertEqual(events.count('test'), 3)
            self.assertEqual(events[-2:], ['settings restored', 'identity'])
            self.assertEqual([row['status'] for row in json.loads((output / 'profiles.json').read_text())], ['passed'] * 3)

    def test_profile_artifacts_keep_screenshots_and_fall_back_to_full_bundle(self):
        for category, export_fails in [('passed', False), ('passed', True), ('passed', 'empty'), ('test-failure', False)]:
            with self.subTest(category=category, export_fails=export_fails), temporary_path() as root:
                results, output = root / 'TestResults', root / 'artifact'
                results.mkdir()
                output.mkdir()
                write_json(results / 'ci-diagnostics.json', dict(category=category))
                bundle = results / 'profile.xcresult'
                bundle.mkdir()
                (bundle / 'Info.plist').write_text('audit evidence')
                def run(command, **kwargs):
                    if command[0] == 'xcrun':
                        if export_fails is True:
                            raise subprocess.TimeoutExpired(command, 60)
                        if not export_fails:
                            screenshots = Path(command[command.index('--output-path') + 1])
                            screenshots.mkdir()
                            (screenshots / 'audit.png').write_bytes(b'fixture pixels')
                with patch.object(MODULE.subprocess, 'run', side_effect=run) as command:
                    MODULE.stage_results(results, output)
                exports = [call.args[0] for call in command.call_args_list if call.args[0][0] == 'xcrun']
                self.assertEqual(len(exports), int(category == 'passed'))
                if exports:
                    self.assertIn('*.png', exports[0])
                self.assertEqual((output / bundle.name / 'Info.plist').exists(), bool(export_fails))

    def test_soak_failure_does_not_hide_career_or_recovery_results(self):
        with temporary_path() as root:
            scripts = root / 'Scripts'
            (scripts / 'lib').mkdir(parents=True)
            (scripts / 'player-coverage.sh').write_text((ROOT / 'Scripts/player-coverage.sh').read_text())
            (scripts / 'lib/verification-policy.sh').write_text('trinket_require_heavy_verification() { return 0; }\ntrinket_host_admit() { :; }\n')
            (scripts / 'run-env.sh').write_text('''trinket_run_env_init() { export DERIVED_DATA_PATH="$PWD/data" RESULTS_DIR="$PWD/data/TestResults" SIMULATOR_UDID=owned SIMULATOR_DESTINATION=fixture; }
trinket_sim_slot_ensure() { :; }
trinket_run_env_install_self_clean() { :; }
''')
            (scripts / 'ensure-simulator.sh').write_text('ensure_test_simulator_logged() { :; }\n')
            for name, code in [('build-for-testing.sh', 0), ('test-package.sh', 0), ('test.sh', 1)]:
                write_executable(scripts / name, f'#!/bin/sh\nprintf "%s\\n" "{name} $* results=$RESULTS_DIR" >> "$PWD/calls"\nexit {code}\n')
            binaries = root / 'bin'
            binaries.mkdir()
            write_executable(binaries / 'python3', '#!/bin/sh\nprintf "%s\\n" "$*" >> "$PWD/calls"\nexit 0\n')
            run_captured(['bash', 'Scripts/player-coverage.sh', 'soak'], cwd=root, env={**os.environ, 'PATH': f'{binaries}:{os.environ["PATH"]}'}, expected=1)
            calls = (root / 'calls').read_text().splitlines()
            cohorts = [line.split() for line in calls if '--batch' in line]
            self.assertEqual(len(cohorts), 1)
            self.assertIn('--coverage-portfolio', cohorts[0])
            self.assertIn('--horizon 10', ' '.join(cohorts[0]))
            self.assertEqual(sum('test-package.sh --build-for-testing' in line for line in calls), 1)
            self.assertEqual(sum('--crash-proof' in line for line in calls), 1)
            self.assertIn(f'test.sh ui --no-build RepeatedPlayUITests results={root.resolve()}/data/TestResults', calls)

    def test_nightly_audit_sampling_retains_weekly_manual_and_soak_coverage(self):
        workflow = (ROOT / '.github/workflows/player-coverage.yml').read_text()
        self.assertNotIn('schedule:', workflow)
        profiles = workflow.split('  profiles:\n', 1)[1].split('    runs-on:', 1)[0]
        condition = "inputs.scope == 'profiles' || inputs.scope == 'all' || inputs.scope == 'rotation' || inputs.scope == 'reward-return' || inputs.scope == 'native-settings'"
        self.assertIn(f'if: {condition}', profiles)
        self.assertIn("if: inputs.scope == 'soak' || inputs.scope == 'all'", workflow)

    def test_advisory_status_propagates_failed_or_cancelled_requested_jobs(self):
        workflow = (ROOT / '.github/workflows/player-coverage.yml').read_text()
        command = workflow.split('      - name: Report actual requested-job conclusions', 1)[1].split('        run: |\n', 1)[1]
        command = '\n'.join(line[10:] for line in command.splitlines())
        with tempfile.TemporaryDirectory() as temporary:
            for profiles, soak, request_profiles, request_soak, expected in [
                ('success', 'success', 'true', 'true', 0),
                ('success', 'skipped', 'true', 'false', 0),
                ('skipped', 'success', 'false', 'true', 0),
                ('failure', 'success', 'true', 'true', 1),
                ('success', 'cancelled', 'true', 'true', 1),
                ('skipped', 'success', 'true', 'true', 1),
            ]:
                result = run_captured(
                    ['bash', '-ec', command], cwd=ROOT,
                    env={
                        **os.environ,
                        'JOB_RESULTS': json.dumps({'profiles': {'result': profiles}, 'soak': {'result': soak}}),
                        'PROFILES_REQUESTED': request_profiles,
                        'SOAK_REQUESTED': request_soak,
                        'GITHUB_STEP_SUMMARY': str(Path(temporary) / 'summary'),
                    },
                )
                self.assertEqual(result.returncode, expected, result.stderr)

    def test_unavailable_device_runtime_does_not_suppress_other_hosted_profiles(self):
        workflow = (ROOT / '.github/workflows/player-coverage.yml').read_text()
        profiles = workflow.split('  profiles:\n', 1)[1].split('\n  soak:', 1)[0]
        self.assertIn('fail-fast: false', profiles)
        self.assertIn('max-parallel: 1', profiles)
        expected = {'compact': ('iPhone-SE-3rd-generation', 27),
                    'tablet': ('iPad-A16', 27), 'duo': ('iPhone-Duo', 27)}
        entries = [dict(profile=name, check='reward-return') for name in ('compact', 'tablet')]
        entries += [dict(profile=name, check='profiles') for name in ('compact', 'tablet')]
        self.assertEqual(MODULE.coverage_matrix('profiles'), dict(include=[dict(profile='compact', check='profiles')]))
        self.assertEqual(MODULE.coverage_matrix('all'), dict(include=entries))
        self.assertEqual(MODULE.coverage_matrix('rotation'), dict(include=[dict(profile='duo', check='rotation')]))
        self.assertEqual(MODULE.coverage_matrix('reward-return'), dict(include=[dict(profile='compact', check='reward-return')]))
        self.assertEqual(MODULE.coverage_matrix('native-settings'), dict(include=entries[2:]))
        with self.assertRaises(ValueError):
            MODULE.coverage_matrix('unknown')
        self.assertIn('needs: plan', profiles)
        # GitHub validates a matrix even when the soak-only plan is skipped.
        self.assertIn("""matrix: ${{ fromJSON(needs.plan.outputs.matrix || '{"include":[{"profile":"compact","check":"profiles"}]}') }}""", profiles)
        self.assertIn('Scripts/coverage_profiles.py matrix --scope "$COVERAGE_SCOPE"', workflow)
        self.assertIn("xcode-channel: ${{ inputs.toolchain || 'latest' }}", profiles)
        self.assertEqual(MODULE.PROFILES, {
            name: (f'com.apple.CoreSimulator.SimDeviceType.{device}', major)
            for name, (device, major) in expected.items()
        })
        self.assertNotIn('for profile in', profiles)
        self.assertIn('PROFILE: ${{ matrix.profile }}', profiles)
        self.assertIn('Scripts/ci-test-capability.py --scope "prepare-$PROFILE" -- '
                      'python3 Scripts/coverage_profiles.py prepare --name "$PROFILE"', profiles)
        self.assertIn('Scripts/ci-test-capability.py --scope "$PROFILE-$COVERAGE_CHECK" --requires-simulator -- ./Scripts/player-coverage.sh "$PROFILE" "$COVERAGE_CHECK"', profiles)
        self.assertIn('player-${{ matrix.check }}-${{ matrix.profile }}-${{ github.run_id }}-${{ github.run_attempt }}', profiles)

    def test_player_upload_retries_only_the_artifact_transfer(self):
        workflow = (ROOT / '.github/workflows/player-coverage.yml').read_text()
        self.assertEqual(workflow.count('uses: ./.github/actions/player-evidence'), 2)
        action = (ROOT / '.github/actions/player-evidence/action.yml').read_text()
        first, retry = action.split('    - name: Retry player evidence upload')
        self.assertIn('continue-on-error: true', first)
        self.assertNotIn('continue-on-error', retry)
        self.assertIn("!cancelled() && steps.upload.outcome == 'failure'", retry)
        self.assertIn('overwrite: true', retry)
        self.assertEqual(action.count('uses: actions/upload-artifact@'), 2)

    def test_reward_and_rotation_run_without_native_settings(self):
        with temporary_path() as root:
            scripts = root / 'Scripts'
            (scripts / 'lib').mkdir(parents=True)
            (scripts / 'player-coverage.sh').write_text((ROOT / 'Scripts/player-coverage.sh').read_text())
            (scripts / 'lib/verification-policy.sh').write_text('trinket_require_heavy_verification() { return 0; }\ntrinket_host_admit() { :; }\n')
            (scripts / 'run-env.sh').write_text('''trinket_run_env_init() { export DERIVED_DATA_PATH="$PWD/data" RESULTS_DIR="$PWD/data/TestResults" SIMULATOR_UDID=owned; }
trinket_sim_slot_ensure() { :; }
trinket_run_env_install_self_clean() { :; }
''')
            (scripts / 'ensure-simulator.sh').write_text('ensure_test_simulator_logged() { :; }\n')
            write_executable(scripts / 'test.sh', '''#!/bin/sh
printf '%s\\n' "$* plan=$TRINKET_UI_PLAN duo=$TEST_RUNNER_TRINKET_DUO_PROFILE wall=$TRINKET_XCODE_WALL_TIMEOUT_SECONDS cases=$TRINKET_DEPLOY_EXPECTED_CASES" >> "$PWD/calls"
''')
            binaries = root / 'bin'
            binaries.mkdir()
            write_executable(binaries / 'python3', '''#!/bin/sh
case "$*" in
  *'definition --name '*) printf 'fixture-phone\\t27\\n' ;;
  *'coverage_profiles.py run'*) exit 9 ;;
  *) exit 2 ;;
esac
''')
            for profile, check, selector, duo, inherited_wall, expected_wall in [
                ('compact', 'reward-return', 'RewardReturnUITests/testClaimReturnsToCampaignAndOpensNextStage', '', '', '600'),
                ('tablet', 'reward-return', 'RewardReturnUITests/testClaimReturnsToCampaignAndOpensNextStage', '', '', '600'),
                ('compact', 'reward-return', 'RewardReturnUITests/testClaimReturnsToCampaignAndOpensNextStage', '', '120', '120'),
                ('duo', 'rotation', 'DuoRotationUITests/testDuoRotationPreservesBattleAndCardPlay', '1', '', ''),
            ]:
                with self.subTest(profile=profile, check=check):
                    (root / 'calls').unlink(missing_ok=True)
                    run_captured(['bash', 'Scripts/player-coverage.sh', profile, check], cwd=root,
                                 env={**os.environ, 'PATH': f'{binaries}:{os.environ["PATH"]}',
                                      'TRINKET_XCODE_WALL_TIMEOUT_SECONDS': inherited_wall,
                                      'TRINKET_DEPLOY_EXPECTED_CASES': '',
                                      'TRINKET_COVERAGE_NO_BUILD': '1'}, expected=0)
                    expected_cases = json.dumps([selector], separators=(',', ':')) if check == 'reward-return' else ''
                    self.assertEqual((root / 'calls').read_text().strip(),
                                     f'ui --no-build {selector} plan=Profiles duo={duo} wall={expected_wall} cases={expected_cases}')
            (root / 'calls').unlink()
            (scripts / 'ensure-simulator.sh').write_text('ensure_test_simulator_logged() { return 78; }\n')
            run_captured(['bash', 'Scripts/player-coverage.sh', 'compact', 'reward-return'], cwd=root,
                         env={**os.environ, 'PATH': f'{binaries}:{os.environ["PATH"]}',
                              'TRINKET_COVERAGE_NO_BUILD': '1'}, expected=78)
            self.assertFalse((root / 'calls').exists())

    def test_hosted_text_size_failure_keeps_baseline_and_preserves_its_failures(self):
        for status in (0, 65):
            with self.subTest(status=status), tempfile.TemporaryDirectory() as temporary, \
                    patch.dict(os.environ, {'GITHUB_ACTIONS': 'true', 'TRINKET_CI_ADAPTIVE': '1',
                                            'TRINKET_XCODE_WALL_TIMEOUT_SECONDS': '7200'}), \
                    patch.object(MODULE, 'native_text_size',
                                 side_effect=MODULE.SimulatorPrerequisiteTimeout('text-size-readiness')), \
                    patch.object(MODULE, 'record_coverage') as coverage, \
                    patch.object(MODULE, 'record_identity') as identity, \
                    patch.object(MODULE.subprocess, 'run', return_value=SimpleNamespace(returncode=status)) as execute:
                output = Path(temporary) / 'profiles'
                self.assertEqual(MODULE.run_profiles('owned', output), int(status != 0))
                execute.assert_called_once()
                self.assertEqual(execute.call_args.args[0], ['./Scripts/test.sh', 'smoke', '--no-build',
                                                            'SmokeBattleTests', 'SmokeShellTests', 'SmokeShopTests'])
                self.assertEqual(execute.call_args.kwargs['env']['TRINKET_UI_PLAN'], 'Smoke')
                self.assertEqual(execute.call_args.kwargs['env']['TRINKET_XCODE_WALL_TIMEOUT_SECONDS'], '2100')
                self.assertEqual([call.args[:2] for call in coverage.call_args_list],
                                 [('native-settings', 'unavailable'), ('native-fallback-storekit', 'unavailable')])
                self.assertEqual(coverage.call_args.kwargs['details']['deferred_selectors'], ['FullGamePurchaseSmokeTests'])
                identity.assert_not_called()
                row, = json.loads((output / 'profiles.json').read_text())
                self.assertEqual(row['status'], 'passed' if status == 0 else 'failed')
                self.assertEqual(row['textSize'], 'uncontrolled')
                self.assertIsNone(row['reduceMotion'])
                self.assertFalse(row['nativeAuditsRequested'])
                self.assertEqual(row['wallBudgetSeconds'], 2100)

    def test_available_baseline_budget_defaults_and_respects_a_shorter_caller(self):
        for inherited, expected in (('', 2100), ('90', 90)):
            with self.subTest(inherited=inherited), tempfile.TemporaryDirectory() as temporary, \
                    patch.dict(os.environ, {'TRINKET_XCODE_WALL_TIMEOUT_SECONDS': inherited}), \
                    patch.object(MODULE, 'record_coverage'), \
                    patch.object(MODULE.subprocess, 'run', return_value=SimpleNamespace(returncode=0)) as execute:
                self.assertEqual(MODULE.run_available_baseline(Path(temporary), ValueError('unavailable')), 0)
                self.assertEqual(execute.call_args.kwargs['env']['TRINKET_XCODE_WALL_TIMEOUT_SECONDS'], str(expected))

    def test_text_size_readiness_timeout_stops_before_test_or_inventory(self):
        timeout = subprocess.TimeoutExpired('simctl ui content_size', 30)
        native = MODULE.native_text_size
        with tempfile.TemporaryDirectory() as temporary, \
                patch.dict(os.environ, {'TRINKET_CI_ADAPTIVE': '0'}), \
                patch.object(MODULE, 'native_text_size', side_effect=lambda udid: native(udid, probe)), \
                patch.object(MODULE.subprocess, 'run') as execute, \
                patch.object(MODULE, 'record_identity') as identity:
            def probe(*_):
                raise timeout
            with self.assertRaisesRegex(MODULE.SimulatorPrerequisiteTimeout, 'text-size-readiness'):
                MODULE.run_profiles('owned', Path(temporary) / 'profiles')
            execute.assert_not_called()
            identity.assert_not_called()
