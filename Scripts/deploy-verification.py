#!/usr/bin/env python3
"""Resume release verification by exact source/toolchain/profile, failing at the first failed phase."""
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path
import subprocess
import time
import tempfile
import uuid

from internal import release_fallback as fallback
from internal.cli import ROOT, load_sibling, primary_worktree_root, write_json_atomic
from internal.deploy_cache import Inputs, PhaseCache
from internal.ui_registration import registrations
from internal.ci_capabilities import (MINIMUM_TEST_MAJOR, available_profiles, available_ui_selectors, denial_qualified,
                                      record_coverage, unavailable_failure)

BUILD = load_sibling('deploy_build_metadata', 'build-metadata.py')
REUSE = load_sibling('deploy_ci_reuse', 'ci-reuse.py')
PROFILES = load_sibling('deploy_profiles', 'coverage_profiles.py')
UI_RESULTS = load_sibling('deploy_ui_results', 'ci_ui_retry.py')

RELEASE_DEVICE = load_sibling('deploy_ui_profile', 'ci-ui-profile.py').QUALIFIED_PROFILE['device']

CRITICAL_CASES = {
    'audio': 'AudioLifecycleUITests/testRealBackendsPlayAfterBattleAndForegroundRouting',
    'purchase': 'FullGamePurchaseUITests/testDeclinedAskToBuyRemainsLockedAndAllowsAnotherPurchase',
    'save': 'BattleLifecycleUITests/testCommittedRewardSurvivesTerminationWithoutReseeding',
    'battle': 'SmokeBattleTests/testCampaignVictoryAndClaimUnlockTheNextStage',
    'navigation': 'PlayModeNavigationUITests/testLabyrinthBossContinueOpensAUsableNextFloor',
}


def focused_cases(paths):
    if paths is None:
        return sorted(CRITICAL_CASES.values())
    risks = set()
    for path in paths:
        if path.endswith('.md') or path.startswith(('Docs/', 'Scripts/', '.github/', '.githooks/')):
            continue
        lowered = path.lower()
        if any(word in lowered for word in ('audio', 'music', 'sound', 'sfx')):
            risks.add('audio')
        elif any(word in lowered for word in ('purchase', 'fullgame', 'storekit', 'contentaccess')):
            risks.add('purchase')
        elif '/TrinketPersistence/' in path or any(word in lowered for word in ('reward', 'save', 'cloud')):
            risks.add('save')
        elif '/BattleEngine/' in path or '/TrinketBattleFeature/' in path or '/TrinketContent/' in path:
            risks.add('battle')
        elif path.startswith(('ContentManifest/', 'ArtManifest/')):
            risks.add('battle')
        elif path.startswith('Trinket/Features/Play/'):
            risks.update(('battle', 'navigation'))
        elif path.startswith(('Trinket/', 'Packages/', 'TrinketUITests/', 'StoreKit/')) or path.endswith('.xctestplan') or path == 'project.yml':
            # Shared/unknown product ownership gets every critical journey.
            risks.update(CRITICAL_CASES)
        elif path not in ('Gemfile', 'Gemfile.lock') and not path.startswith('.'):
            risks.update(CRITICAL_CASES)
    return sorted(CRITICAL_CASES[risk] for risk in risks)


def changed_since_release(base):
    if not base:
        return None
    commit = capture('git', 'rev-parse', '--verify', '--end-of-options', f'{base}^{{commit}}')
    paths = subprocess.check_output(['git', 'diff', '--no-renames', '--name-only', '-z', commit, 'HEAD', '--'], timeout=60)
    return [os.fsdecode(path) for path in paths.split(b'\0') if path]


def github_repository():
    remote = capture('git', 'remote', 'get-url', 'origin')
    match = re.fullmatch(r'(?:https://github\.com/|git@github\.com:)([^/]+/[^/]+?)(?:\.git)?', remote)
    if not match:
        raise ValueError('Hosted verification requires a GitHub origin.')
    return match[1]


def origin_default_branch():
    return capture('git', 'symbolic-ref', '--short', 'refs/remotes/origin/HEAD').removeprefix('origin/')


def beta_ci_status(repository, commit, branch):
    runs = REUSE.source_runs(repository, commit, branch)
    if not runs:
        return dict(status='missing', smoke=False)
    run = max(runs, key=lambda item: int(item['id']))
    result = dict(status=run['status'], conclusion=run.get('conclusion'), run_id=run['id'], smoke=False)
    if run['status'] != 'completed':
        return result
    pages = REUSE.api(f'repos/{repository}/actions/runs/{run["id"]}/jobs?filter=all&per_page=100')
    history = [job for page in pages for job in page.get('jobs', [])]
    latest = {job['name']: job for job in sorted(history, key=lambda job: int(job['id']))}
    if run.get('conclusion') != 'success':
        if run.get('conclusion') == 'failure' and REUSE.screenshot_only_failure(repository, list(latest.values())):
            pages = REUSE.api(f'repos/{repository}/actions/runs/{run["id"]}/artifacts?per_page=100')
            artifacts = [artifact for page in pages for artifact in page.get('artifacts', [])]
            result['standard_passed'] = bool(REUSE.proof(run, list(latest.values()), artifacts, commit, branch,
                                                         history=history, screenshot_failure=True))
        if not result.get('standard_passed'):
            result['failed_cases'] = failed_ui_cases(repository, latest.values())
            return result
    portable = (run.get('event') == 'push' and run.get('display_title') == 'Linux push (verified)'
                and latest.get('portable / Portable checks', {}).get('conclusion') == 'success')
    if not portable and latest.get('tests / CI OK', {}).get('conclusion') != 'success':
        raise ValueError('Green workflow has no successful CI OK gate; refusing release proof.')
    build = latest.get('tests / Build and smoke UI', {})
    result['smoke'] = build.get('conclusion') == 'success' and all(any(
        step.get('name') == name and step.get('conclusion') == 'success'
        for step in build.get('steps', [])) for name in ('Run smoke on the build runner', 'Record completed Smoke execution'))
    successful = {name: job for name, job in latest.items() if job.get('conclusion') == 'success'}
    complete = result['smoke'] and (result.get('standard_passed') or REUSE.complete_packages(successful))
    if run.get('display_title') == 'Trinket CI (release)':
        if not complete or not {'tests / Device Release compilation', 'tests / Prepared asset integrity'} <= successful.keys():
            raise ValueError('Release CI lacks completed package, gate, device or Smoke evidence.')
    return result


def full_ui_ci_status(repository, commit, branch):
    runs = REUSE.source_runs(repository, commit, branch)
    for run in sorted(runs, key=lambda item: int(item['id']), reverse=True):
        pages = REUSE.api(f'repos/{repository}/actions/runs/{run["id"]}/jobs?filter=latest&per_page=100')
        jobs = [job for page in pages for job in page.get('jobs', [])
                if job.get('name') == 'tests / Exhaustive UI (All)' and job.get('conclusion') != 'skipped']
        if not jobs:
            continue
        job = max(jobs, key=lambda item: int(item['id']))
        steps = {step['name']: step.get('conclusion') for step in job.get('steps', [])}
        passed = run.get('conclusion') == 'success' and job.get('conclusion') == 'success' and all(
            steps.get(name) == 'success' for name in ('Read exhaustive test classes', 'Run ./.github/actions/test-job',
                                                     'Record assessed exhaustive coverage'))
        return dict(status=run['status'], conclusion='success' if passed else job.get('conclusion'),
                    passed=passed, coverage_complete=steps.get('Record completed exhaustive execution') == 'success',
                    run_id=run['id'], job_id=job['id'])
    return dict(status='missing', passed=False)


def require_hosted_full_ui(commit):
    repository = github_repository()
    branch = origin_default_branch()
    status = full_ui_ci_status(repository, commit, branch)
    if not status['passed']:
        raise ValueError(f'Exact-commit hosted FullUI has not passed ({status}); run verified exhaustive CI, then resume.')
    return status


def failed_ui_cases(repository, jobs):
    cases = set()
    for job in jobs:
        if job.get('conclusion') != 'failure' or job.get('name') not in ('tests / Build and smoke UI', 'tests / Smoke UI'):
            continue
        try:
            log = capture('gh', 'api', f'repos/{repository}/actions/jobs/{int(job["id"])}/logs')
            for line in log.splitlines():
                if 'test-failure:' in line:
                    cases.update('/'.join(match) for match in re.findall(r'(\w+)/(test\w+)', line))
                elif 'error:' in line:
                    cases.update('/'.join(match) for match in re.findall(r'-\[TrinketUITests\.(\w+) (test\w+)\]', line))
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            print(f'Failed UI selector log unavailable: {error}', flush=True)
    return sorted(cases)


def ci_wait_expired(start, status):
    # Running jobs already have GitHub deadlines. Bound missing or stalled dispatches.
    limit = os.environ.get('TRINKET_CI_WAIT_SECONDS')
    if limit is None and status['status'] == 'in_progress':
        return False
    return time.monotonic() - start >= int(limit or '1800')


def wait_for_beta_ci(commit, cache=None):
    repository = github_repository()
    branch = origin_default_branch()
    start = time.monotonic()
    while True:
        status = beta_ci_status(repository, commit, branch)
        fallback.consider(REUSE.api, repository, commit, status)
        if status['status'] == 'completed':
            if status.get('conclusion') != 'success' and not status.get('standard_passed'):
                if cache:
                    for selector in status.get('failed_cases', []):
                        cache.failed(f'ui:{selector}')
                raise ValueError(f'Exact-commit CI {status.get("run_id")} failed: {status.get("conclusion")}')
            label = 'Standard CI passed, screenshot assessment failed' if status.get('standard_passed') else 'Green CI'
            print(f'{label}: https://github.com/{repository}/actions/runs/{status["run_id"]}', flush=True)
            return status
        if ci_wait_expired(start, status):
            raise ValueError('Exact-commit CI is not green yet; resume this retained deployment after CI completes.')
        print(f'Waiting for exact-commit CI ({status["status"]}); signed artifacts remain retained.', flush=True)
        time.sleep(30)


def verify_hosted_beta(args, verification, identity):
    if not args.ci_only:
        targets = focused_cases(changed_since_release(os.environ.get('TRINKET_DEPLOY_BASE_COMMIT')))
        print(f'Beta focused journeys since last available build: {len(targets)}', flush=True)
        early = []
        if verification.cache:
            early = verification.cache.failed_cases()
            base = os.environ.get('TRINKET_DEPLOY_FEEDBACK_BASE_COMMIT')
            changed = changed_since_release(base) if base else None
            early += verification.cache.inputs.changed_cases(changed)
        early += sorted(verification.cache.inputs.smoke) if verification.cache else required_smoke_classes()
        # A selected full class already executes its required critical methods.
        classes = {name for name in early if '/' not in name}
        targets = list(dict.fromkeys(early + [name for name in targets if name.split('/')[0] not in classes]))
        targets = [name for name in targets if '/' not in name or name.split('/')[0] not in classes]
        if verification.adaptive:
            targets = verification.defer_denial(targets)
            if identity['profile'].get('unavailable'):
                verification.defer(targets, 'runner-unavailable', 'No installed compatible simulator was available.')
                targets = []
        print(f'Early changed/failed/Smoke UI selectors: {len(early)}', flush=True)
        for name in targets:
            verification.reuse(f'ui:{name}')
        pending = [name for name in targets if f'ui:{name}' not in verification.completed]
        if pending and not args.no_build:
            os.environ.pop('SKIP_GENERATE', None)
            subprocess.run(['./Scripts/build-for-testing.sh', '--reuse', '--app-only'], check=True)
        os.environ['SKIP_GENERATE'] = '1'
        smoke = verification.cache.inputs.smoke if verification.cache else required_smoke_classes()
        # Keep plan selection (and StoreKit configuration) intact while paying
        # simulator/XCTest startup once per plan, rather than once per selector.
        for mode in ('smoke', 'ui'):
            selected = [name for name in targets if (name.split('/')[0] in smoke) == (mode == 'smoke')]
            verification.ui_batch(mode, selected)
    if not args.focused_only:
        status = wait_for_beta_ci(identity['build']['commit'], verification.cache)
        verification.phase('ci', [], {'github': status})
        if status['smoke']:
            verification.phase('smoke', [], {'github': status})
        else:
            if not args.no_build:
                os.environ.pop('SKIP_GENERATE', None)
                subprocess.run(['./Scripts/build-for-testing.sh', '--reuse', '--app-only'], check=True)
            os.environ['SKIP_GENERATE'] = '1'
            verification.phase('smoke', ['./Scripts/test.sh', 'smoke', '--no-build'])


def hosted_release_status(repository, commit, branch):
    pages = REUSE.api(f'repos/{repository}/actions/workflows/release-verification.yml/runs?head_sha={commit}&per_page=20')
    runs = [run for page in pages for run in page.get('workflow_runs', [])
            if run.get('head_sha') == commit and run.get('head_branch') == branch
            and run.get('event') == 'workflow_dispatch']
    if not runs:
        return dict(status='missing')
    run = max(runs, key=lambda item: int(item['id']))
    result = dict(status=run['status'], conclusion=run.get('conclusion'), run_id=run['id'], attempt=run.get('run_attempt', 1))
    if run['status'] == 'completed' and run.get('conclusion') == 'success':
        pages = REUSE.api(f'repos/{repository}/actions/runs/{run["id"]}/jobs?filter=latest&per_page=100')
        jobs = [job for page in pages for job in page.get('jobs', [])]
        qualified = [job for job in jobs if job.get('name') == 'Qualified release journeys']
        if len(qualified) != 1 or qualified[0].get('conclusion') != 'success' or not any(
                step.get('name') in ('Verify all critical journeys on iOS 26.2', 'Verify available critical journeys')
                and step.get('conclusion') == 'success' for step in qualified[0].get('steps', [])):
            raise ValueError('Hosted release run lacks successful qualified journey evidence.')
    return result


def wait_for_release_ci(commit):
    repository = github_repository()
    branch = origin_default_branch()
    start = time.monotonic()
    dispatched = False
    while True:
        status = hosted_release_status(repository, commit, branch)
        fallback.consider(REUSE.api, repository, commit, status)
        if os.environ.get('TRINKET_RELEASE_FALLBACK') == '1' and status['status'] in ('queued', 'in_progress'):
            runs = REUSE.source_runs(repository, commit, branch)
            if runs:
                standard = max(runs, key=lambda item: int(item['id']))
                if standard['status'] in ('queued', 'in_progress'):
                    fallback.consider(REUSE.api, repository, commit, dict(run_id=standard['id']))
        if status['status'] == 'missing' and not dispatched:
            tip = REUSE.api(f'repos/{repository}/git/ref/heads/{branch}')[0]['object']['sha']
            if tip != commit:
                raise ValueError('Push the release commit to the default branch before hosted verification; branch tip differs.')
            capture('gh', 'workflow', 'run', 'release-verification.yml', '--repo', repository, '--ref', branch, '-f', f'commit={commit}')
            dispatched = True
        elif status['status'] == 'completed':
            if status.get('conclusion') != 'success':
                raise ValueError(f'Hosted release verification {status["run_id"]} failed: {status.get("conclusion")}')
            print(f'Qualified hosted journeys: https://github.com/{repository}/actions/runs/{status["run_id"]}', flush=True)
            return status
        if ci_wait_expired(start, status):
            raise ValueError('Hosted release verification is pending; resume this retained deployment after it completes.')
        print(f'Waiting for hosted release journeys ({status["status"]}); no local simulator is required.', flush=True)
        time.sleep(30)


def required_smoke_classes():
    return sorted(row['name'] for row in registrations(ROOT) if row['suite'] == 'Smoke')


def validate_release_receipt(saved, identity):
    if not isinstance(saved, dict) or not isinstance(saved.get('identity'), dict):
        raise ValueError('Hosted release proof is malformed.')
    actual = saved['identity']
    if not isinstance(actual.get('build'), dict):
        raise ValueError('Hosted release proof lacks build identity.')
    if saved.get('schema') == 2:
        if (saved.get('coverage_policy') != 'runner-available-v1'
                or actual['build'].get('commit') != identity['build'].get('commit')):
            raise ValueError('Adaptive hosted evidence has a different source commit or coverage policy.')
        if any(not actual['build'].get(key) for key in ('xcode', 'sdk', 'sdk_version', 'sdk_build', 'host_architecture')):
            raise ValueError('Adaptive hosted evidence lacks its actual toolchain identity.')
        profile = actual.get('profile', {})
        version = str(profile.get('version', '')).split('.')[0]
        if not profile.get('unavailable') and (not version.isdigit() or int(version) < MINIMUM_TEST_MAJOR or not profile.get('build')):
            raise ValueError(f'Adaptive hosted evidence lacks its actual iOS {MINIMUM_TEST_MAJOR}+ runtime identity.')
        completed, gaps = saved.get('completed'), saved.get('coverage_gaps')
        if not isinstance(completed, dict) or not isinstance(gaps, dict) or any(
                not isinstance(gap, dict) or gap.get('kind') not in ('runner-unavailable', 'storekit-denial-unqualified')
                or not gap.get('reason') for gap in gaps.values()):
            raise ValueError('Adaptive hosted coverage is malformed.')
        if any(gap['kind'] == 'storekit-denial-unqualified' and selector != f'ui:{CRITICAL_CASES["purchase"]}'
               for selector, gap in gaps.items()):
            raise ValueError('A StoreKit denial capability gap cannot replace another journey.')
        requested = [*required_smoke_classes(), *CRITICAL_CASES.values()]
        if any(f'ui:{case}' not in completed and f'ui:{case.split("/")[0]}' not in completed
               and f'ui:{case}' not in gaps and f'ui:{case.split("/")[0]}' not in gaps for case in requested):
            raise ValueError('Adaptive hosted evidence has unaccounted critical coverage.')
        return
    required = ('commit', 'xcode', 'sdk', 'sdk_version', 'sdk_build', 'host_architecture')
    if saved.get('schema') != 1 or any(actual.get('build', {}).get(key) != identity['build'].get(key) for key in required):
        raise ValueError('Hosted release proof has a different commit, toolchain, SDK, or architecture.')
    if actual.get('profile') != identity['profile']:
        raise ValueError('Hosted release proof has a different simulator profile.')
    completed = saved.get('completed', {})
    if not isinstance(completed, dict) or any(f'ui:{name}' not in completed for name in required_smoke_classes()):
        raise ValueError('Hosted release proof is missing qualified Smoke coverage.')
    gaps = saved.get('coverage_gaps', {})
    denial = CRITICAL_CASES['purchase']
    if not isinstance(gaps, dict) or any(
            selector != f'ui:{denial}' or not isinstance(gap, dict) or gap.get('kind') != 'storekit-denial-unqualified'
            or not gap.get('reason') or denial_qualified(identity['profile']) for selector, gap in gaps.items()):
        raise ValueError('Release proof has an unsupported coverage gap.')
    if any(
            f'ui:{case}' not in completed and f'ui:{case.split("/")[0]}' not in completed and f'ui:{case}' not in gaps
            for case in CRITICAL_CASES.values()):
        raise ValueError('Hosted release proof is missing critical journeys.')


def release_receipt(status, identity):
    repository = github_repository()
    with tempfile.TemporaryDirectory(prefix='trinket-release-proof-') as directory:
        capture('gh', 'run', 'download', str(status['run_id']), '--repo', repository,
                '--name', f'release-proof-{status["run_id"]}-{status["attempt"]}', '--dir', directory)
        saved = json.loads((Path(directory) / 'deploy-verification.json').read_text())
    validate_release_receipt(saved, identity)
    return saved


def verify_beta(args, verification, identity):
    try:
        if os.environ.get('TRINKET_RELEASE_FALLBACK') == '1' and (
                os.environ.get('TRINKET_DEPLOY_HOSTED') != '1' or verification.state.with_suffix('.local.json').exists()):
            local_release(verification, identity)
            if not args.focused_only:
                wait_for_beta_ci(identity['build']['commit'])
            return
        return verify_remote(args, verification, identity)
    except fallback.LocalRequired as reason:
        print(f'{reason}. Starting local release verification.', flush=True)
        local_release(verification, identity)


def local_release(client, identity):
    commit = identity['build']['commit']
    repository, branch = github_repository(), origin_default_branch()

    def check_hosted():
        # Inspect both workflows before using local evidence, including on resume.
        standard = REUSE.source_runs(repository, commit, branch)
        if not standard:
            raise ValueError('Missing exact-commit standard workflow.')
        run = max(standard, key=lambda item: int(item['id']))
        focused = hosted_release_status(repository, commit, branch)
        fallback.check(REUSE.api, repository, commit, run['id'])
        if focused.get('run_id'):
            fallback.check(REUSE.api, repository, commit, focused['run_id'])

    check_hosted()
    if capture('git', 'status', '--porcelain', '--untracked-files=all') or capture('git', 'rev-parse', 'HEAD') != commit:
        raise ValueError('Local release requires unchanged clean source.')
    # Local evidence always uses the newest installed iOS, not a caller's simulator override.
    for key in PROFILE_KEYS:
        os.environ.pop(key, None)
    os.environ['TRINKET_ISOLATE'] = '1'
    local = dict(identity, profile=profile())
    config = json.loads((ROOT / 'Scripts/config/ci-xcode.json').read_text())
    if identity['build']['xcode'].split()[-1] not in {row['build'] for row in config['qualified_builds']}:
        raise ValueError('Local release requires a qualified compiler.')
    state = client.state.with_suffix('.local.json')
    proof = Verification(state, local, True, execute=fallback.execute)
    derived = ROOT / '.DerivedData' / 'local-release'
    # Let run-env acquire the managed device lease. Pinning a simulator
    # name alongside DerivedData would bypass the slot pool.
    os.environ.pop('TRINKET_SIMULATOR_NAME', None)
    os.environ.update(DERIVED_DATA_PATH=str(derived), RESULTS_DIR=str(derived / 'TestResults'),
                      TRINKET_SIM_OS_BUILD=local['profile']['build'],
                      TEST_RUNNER_TRINKET_EXPECTED_OS_BUILD=local['profile']['build'])
    os.environ.pop('SKIP_GENERATE', None)
    os.environ.pop('TRINKET_GATE_PLATFORM', None)
    inputs = Inputs(ROOT, local)
    proof.cache = PhaseCache(client.cache.root / 'qualified-local', inputs)
    proof.phase('inputs', ['bash', '-ec',
        './Scripts/assert-generated-output.sh && ./Scripts/ci-gate.sh --fast'])
    os.environ['SKIP_GENERATE'] = '1'
    for package in ('TrinketPersistence', 'TrinketAppState', 'BattleEngine'):
        proof.phase(f'unit:{package}', ['./Scripts/test-package.sh', package])
    smoke = required_smoke_classes()
    changed = inputs.changed_cases(changed_since_release(os.environ.get('TRINKET_DEPLOY_BASE_COMMIT')))
    changed += client.cache.failed_cases() + proof.cache.failed_cases()
    classes = set(smoke + [case for case in changed if '/' not in case])
    targets = sorted(set(changed + list(CRITICAL_CASES.values())) - set(smoke))
    targets = [case for case in targets if '/' not in case or case.split('/')[0] not in classes]
    targets = proof.defer_denial(targets)
    for name in smoke + targets:
        proof.reuse(f'ui:{name}')
    if any(f'ui:{name}' not in proof.completed for name in smoke + targets):
        fallback.execute(['./Scripts/build-for-testing.sh', '--reuse', '--app-only'], check=True)
        # Two boots for the common path. ui_batch retains each passed selector
        # from a complete result bundle even when another selector failed.
        proof.ui_batch('smoke', smoke)
        proof.ui_batch('ui', targets)
    validate_release_receipt(json.loads(state.read_text()), local)
    check_hosted()
    print(f'Local release checks passed for {commit}. Evidence: {state}', flush=True)


def verify_remote(args, verification, identity):
    if not args.ci_only:
        status = wait_for_release_ci(identity['build']['commit'])
        proof = release_receipt(status, identity)
        if verification.adaptive:
            verification.gaps = dict(proof.get('coverage_gaps', {}))
            verification.completed.pop('hosted-focused', None)
        smoke_complete = all(f'ui:{name}' in proof['completed'] for name in required_smoke_classes())
        verification.phase('hosted-focused', [], {'github': status, 'identity': proof['identity'],
                                                 'qualified_smoke': smoke_complete, 'coverage_gaps': proof.get('coverage_gaps', {})})
    if not args.focused_only:
        status = wait_for_beta_ci(identity['build']['commit'])
        qualified = verification.completed.get('hosted-focused', {}).get('evidence', {}).get('qualified_smoke') is True
        if not status['smoke'] and not qualified:
            raise ValueError('Exact-commit CI and qualified proof lack Smoke coverage; local fallback is disabled.')
        verification.phase('ci', [], {'github': status})
        verification.phase('hosted-smoke-assessment' if verification.adaptive else 'smoke', [],
                           {'github': status, 'qualified_hosted_smoke': qualified})
    if getattr(args, 'require_full_ui', False):
        status = require_hosted_full_ui(identity['build']['commit'])
        verification.phase('hosted-full-ui', [], {'github': status})


def capture(*command):
    return subprocess.check_output(command, text=True, timeout=60).strip()


PROFILE_KEYS = ('TRINKET_SIM_DEVICE_TYPE', 'TRINKET_SIM_OS_VERSION', 'TRINKET_SIM_OS_MAJOR')


def newest_release_version(runtimes, device_types):
    """Newest installed iOS that supports the release phone; some runtimes carry only other devices."""
    choices = available_profiles(runtimes, [item for item in device_types if item['identifier'] == RELEASE_DEVICE], {})
    if not choices:
        raise ValueError(f'Release checks require an installed iOS {MINIMUM_TEST_MAJOR}+ simulator runtime that supports iPhone 17 Pro.')
    return choices[0]['version']


def profile():
    inventory = None
    if not any(os.environ.get(key) for key in PROFILE_KEYS):
        inventory = simulator_inventory()
        os.environ.update(TRINKET_SIM_DEVICE_TYPE=RELEASE_DEVICE,
                          TRINKET_SIM_OS_VERSION=newest_release_version(*inventory))
    type_id = os.environ.get('TRINKET_SIM_DEVICE_TYPE')
    version = os.environ.get('TRINKET_SIM_OS_VERSION')
    major = os.environ.get('TRINKET_SIM_OS_MAJOR') or (version or '').split('.')[0]
    if not type_id or not major or not major.isdigit():
        raise ValueError('Explicit release profile requires TRINKET_SIM_DEVICE_TYPE and TRINKET_SIM_OS_VERSION or TRINKET_SIM_OS_MAJOR.')
    runtime = PROFILES.select_profile(*(inventory or simulator_inventory()), type_id, int(major), version)
    runtime_build = runtime.get('buildversion')
    if not isinstance(runtime_build, str) or not runtime_build.strip():
        raise ValueError(f'Simulator runtime build is unavailable for iOS {runtime["version"]}.')
    os.environ.update(TRINKET_SIM_DEVICE_TYPE=type_id, TRINKET_SIM_OS_VERSION=runtime['version'])
    print(f'Release simulator preflight: {type_id}, iOS {runtime["version"]} ({runtime_build})', flush=True)
    return dict(device=type_id, runtime=runtime['identifier'], version=runtime['version'], build=runtime_build)


def simulator_inventory():
    return (json.loads(PROFILES.simctl('list', 'runtimes', 'available', '-j'))['runtimes'],
            json.loads(PROFILES.simctl('list', 'devicetypes', '-j'))['devicetypes'])


def verify_ui_runtime(manifest_path, expected_build):
    if manifest_path is None:
        raise ValueError('UI runtime execution receipt is missing.')
    manifest = UI_RESULTS.read(manifest_path)
    if manifest.get('result_bundle_complete') is not True or manifest.get('action') != 'test-without-building':
        raise ValueError('UI runtime requires a complete result bundle.')
    summary = json.loads(capture('xcrun', 'xcresulttool', 'get', 'test-results', 'summary',
                                 '--path', manifest['result_bundle'], '--compact'))
    configurations = summary.get('devicesAndConfigurations')
    if not isinstance(configurations, list) or not configurations:
        raise ValueError('UI runtime device evidence is missing.')
    devices = [item.get('device') if isinstance(item, dict) else None for item in configurations]
    if any(not isinstance(device, dict) or device.get('osBuildNumber') != expected_build for device in devices):
        raise ValueError(f'UI runtime build does not match qualified build {expected_build}: {devices}')
    return [{key: device.get(key) for key in ('modelName', 'osVersion', 'osBuildNumber', 'platform')}
            for device in devices]


class Verification:
    def __init__(self, state, identity, reusable, execute=None, cache=None, adaptive=False):
        self.state, self.identity, self.reusable = state, identity, reusable
        self.cache = cache if reusable else None
        self.execute = execute or subprocess.run
        self.completed = {}
        self.adaptive, self.gaps, self.runtime_unavailable = adaptive, {}, False
        if reusable and state.is_file():
            saved = json.loads(state.read_text())
            if saved.get('identity') == identity and saved.get('schema') == (2 if adaptive else 1):
                self.completed = saved.get('completed', {})
                self.gaps = saved.get('coverage_gaps', {})

    def save(self):
        if self.reusable:
            self.state.parent.mkdir(parents=True, exist_ok=True)
            payload = dict(schema=2 if self.adaptive else 1, identity=self.identity, completed=self.completed)
            if self.adaptive:
                payload['coverage_policy'] = 'runner-available-v1'
            if self.adaptive or self.gaps:
                payload['coverage_gaps'] = self.gaps
            write_json_atomic(self.state, payload)

    def defer(self, selectors, kind, reason):
        if not selectors:
            return
        for selector in selectors:
            self.gaps[f'ui:{selector}'] = dict(kind=kind, reason=reason)
        self.save()
        record_coverage('release-journeys', 'unavailable', reason, details={'selectors': selectors})

    def defer_denial(self, targets):
        """Drop the declined Ask to Buy case on runtimes whose StoreKit test service mishandles it."""
        targets, deferred = available_ui_selectors(targets, self.identity['profile'], UI_RESULTS.expected_cases)
        self.defer(deferred, 'storekit-denial-unqualified',
                   'The installed runtime lacks qualified StoreKit denial-service behavior.')
        return targets

    def reuse(self, name):
        if name not in self.completed and self.cache:
            proof = self.cache.proof(name)
            if proof:
                self.completed[name] = dict(seconds=0, evidence=dict(local_cache=proof['commit'],
                                                                  input_key=self.cache.inputs.key(name)))
                self.save()
                print(f'Reusing passed inputs: {name} (source {proof["commit"]})', flush=True)

    def ui_batch(self, mode, selectors):
        for selector in selectors:
            self.reuse(f'ui:{selector}')
        pending = [selector for selector in selectors if f'ui:{selector}' not in self.completed]
        if not pending:
            return
        if self.adaptive and self.runtime_unavailable:
            self.defer(pending, 'runner-unavailable', 'The runner simulator failed earlier in this portfolio.')
            return
        root = self.cache.inputs.root if self.cache else ROOT
        expected = {selector: UI_RESULTS.expected_cases([selector], root / 'TrinketUITests') for selector in pending}
        if any(not cases for cases in expected.values()):
            raise ValueError('Cannot establish complete UI coverage for the requested batch.')
        cases = sorted({case for selected in expected.values() for case in selected})
        session = 'release-ui-' + uuid.uuid4().hex
        results = Path(os.environ.get('RESULTS_DIR', '.DerivedData/TestResults')).resolve()
        before = set(results.glob('*-invocation.json'))
        before_times = {path: path.stat().st_mtime_ns for path in results.rglob('*-invocation.json')}
        failures = {selector: self.cache.read(self.cache.path(f'ui:{selector}', '-failed'))
                    for selector in pending} if self.cache else {}
        command = ['./Scripts/test.sh', mode, '--no-build', *pending]
        if self.adaptive:
            command = ['python3', 'Scripts/ci-run-budget.py', '--', *command]
        started = time.monotonic()
        error = None
        passed = set()
        try:
            # test.sh verifies every expected method executed exactly once and
            # passed, including rejecting absent and skipped purchase cases.
            self.execute(command, check=True, env={**os.environ,
                'TRINKET_DIAGNOSTICS_SESSION_ID': session, 'TRINKET_CLEANUP_TEST_ARTIFACTS': '0',
                'TRINKET_DEPLOY_EXPECTED_CASES': json.dumps(cases)})
            passed = set(pending)
        except (OSError, subprocess.SubprocessError) as failure:
            error = failure
            # A failed batch may still prove complete, passed selectors. Only
            # its fresh, complete result bundle can checkpoint those successes.
            manifest_path = UI_RESULTS.new_manifest(results, before, session, mode)
            try:
                manifest = UI_RESULTS.read(manifest_path) if manifest_path else {}
                if manifest.get('result_bundle_complete') is True and manifest.get('action') == 'test-without-building':
                    evidence = UI_RESULTS.parse_xcresult(Path(manifest['result_bundle']), manifest)
                    actual = UI_RESULTS.test_results(evidence)
                    if actual is not None and set(actual) == set(cases):
                        passed = {selector for selector, selected in expected.items()
                                  if all(actual[case] == 'Passed' for case in selected)}
            except (OSError, ValueError, KeyError, TypeError, SystemExit):
                pass
        runtime_devices = None
        if passed and self.identity['profile'].get('build'):
            manifest_path = UI_RESULTS.new_manifest(results, before, session, mode)
            runtime_devices = verify_ui_runtime(manifest_path, self.identity['profile']['build'])
        elapsed = round(time.monotonic() - started, 2)
        for selector in pending:
            name = f'ui:{selector}'
            if selector in passed:
                evidence = {'batch': session, 'mode': mode, 'batch_seconds': elapsed}
                if runtime_devices is not None:
                    evidence['runtime_devices'] = runtime_devices
                self.phase(name, [], evidence)
                if self.cache:
                    self.cache.passed(name, {**self.completed[name], 'evidence': 'local',
                                            'commit': self.identity['build']['commit']},
                                      failures[selector])
            elif self.cache:
                self.cache.failed(name)
        print(f'{mode} batch: {len(passed)}/{len(pending)} selectors passed ({elapsed}s)', flush=True)
        if error is not None:
            if self.adaptive and (reason := unavailable_failure(results, before_times)):
                self.runtime_unavailable = True
                self.defer([selector for selector in pending if selector not in passed], 'runner-unavailable', reason)
                return
            raise error

    def phase(self, name, command, evidence=None):
        self.reuse(name)
        if name in self.completed:
            print(f'Reusing verified phase: {name}', flush=True)
            return
        print(f'=== {name} ===', flush=True)
        started = time.monotonic()
        failure = self.cache.read(self.cache.path(name, '-failed')) if self.cache else None
        if evidence is None:
            try:
                options = dict(check=True)
                if self.cache and name.startswith('ui:'):
                    expected = UI_RESULTS.expected_cases([name.removeprefix('ui:')], self.cache.inputs.root / 'TrinketUITests')
                    if not expected:
                        raise ValueError(f'Cannot establish complete UI case coverage for {name}')
                    options['env'] = {**os.environ, 'TRINKET_DEPLOY_EXPECTED_CASES': json.dumps(expected)}
                self.execute(command, **options)
            except (OSError, subprocess.SubprocessError):
                if self.cache:
                    self.cache.failed(name)
                raise
        # Changed source cannot certify any phase, including a successful process.
        if self.reusable and capture('git', 'status', '--porcelain', '--untracked-files=all'):
            raise ValueError('Source changed during verification; completed phase was not retained.')
        if self.reusable and capture('git', 'rev-parse', 'HEAD') != self.identity['build']['commit']:
            raise ValueError('Source commit changed during verification.')
        self.completed[name] = dict(seconds=round(time.monotonic() - started, 2), evidence=evidence or 'local')
        self.gaps.pop(name, None)
        if self.cache and evidence is None:
            self.cache.passed(name, dict(**self.completed[name], commit=self.identity['build']['commit']), failure)
        self.save()
        print(f'{name}: passed ({self.completed[name]["seconds"]}s)', flush=True)


def hosted_proof(commit):
    try:
        repository = github_repository()
        proof = REUSE.find_proof(repository, commit, origin_default_branch(), '')
        if proof['standard'] == 'true':
            return dict(repository=repository, **proof)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f'Hosted proof unavailable; running local phases: {error}', flush=True)
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('beta', 'hosted-beta', 'ui', 'smoke'), default='ui')
    parser.add_argument('--no-build', action='store_true')
    parser.add_argument('--compile-only', action='store_true')
    parser.add_argument('--require-full-ui', action='store_true')
    parser.add_argument('--preflight', action='store_true')
    phases = parser.add_mutually_exclusive_group()
    phases.add_argument('--focused-only', action='store_true')
    phases.add_argument('--ci-only', action='store_true')
    args = parser.parse_args()
    if args.require_full_ui and (args.mode != 'beta' or args.compile_only or args.focused_only or args.ci_only):
        parser.error('--require-full-ui requires complete --mode beta verification')
    if args.no_build and args.compile_only:
        parser.error('--compile-only cannot be combined with --no-build')
    if (args.focused_only or args.ci_only) and args.mode not in ('beta', 'hosted-beta'):
        parser.error('Phase selection requires --mode beta')
    if args.mode == 'hosted-beta' and os.environ.get('GITHUB_ACTIONS') != 'true':
        raise ValueError('hosted-beta is restricted to GitHub Actions; beta consumes hosted evidence locally.')
    selected = (dict(selection='runner-available') if args.mode == 'beta' else
                dict(selection='runner-available', unavailable=True)
                if args.mode == 'hosted-beta' and os.environ.get('TRINKET_CI_SIMULATOR_AVAILABLE') == 'false' else profile())
    if args.mode == 'hosted-beta' and not selected.get('unavailable'):
        version = str(selected.get('version', '')).split('.')[0]
        if not version.isdigit() or int(version) < MINIMUM_TEST_MAJOR or not selected.get('build'):
            raise ValueError(f'Hosted beta requires an installed iOS {MINIMUM_TEST_MAJOR}+ runtime with build identity.')
    # The beta client does not query or install local simulator runtimes.
    if args.preflight:
        return
    identity = dict(build=BUILD.identity(), profile=selected, root=str(ROOT))
    clean = not capture('git', 'status', '--porcelain', '--untracked-files=all')
    state = Path(os.environ.get('TRINKET_DEPLOY_VERIFICATION_STATE', ROOT / '.DerivedData/deploy-verification.json'))
    verification = Verification(state, identity, clean, adaptive=args.mode in ('beta', 'hosted-beta'))
    if args.mode in ('beta', 'hosted-beta') and not args.compile_only:
        if not clean:
            raise ValueError('Beta verification requires a clean committed checkout.')
        cache = Path(os.environ.get('TRINKET_DEPLOY_CACHE_ROOT',
                     primary_worktree_root(ROOT) / '.DerivedData/testflight/verification-cache'))
        verification.cache = PhaseCache(cache, Inputs(ROOT, identity))
        if args.mode == 'hosted-beta':
            verify_hosted_beta(args, verification, identity)
        else:
            verify_beta(args, verification, identity)
        return
    if args.compile_only:
        verification.phase('gate', ['./Scripts/ci-gate.sh'])
        subprocess.run(['./Scripts/build-for-testing.sh', '--reuse'], check=True)
        return
    # Start local UI while hosted gate/unit/smoke jobs run. Query proof afterwards
    # so an in-progress push does not trigger duplicate local package execution.
    os.environ.pop('SKIP_GENERATE', None)
    if not args.no_build:
        subprocess.run(['./Scripts/build-for-testing.sh', '--reuse', '--app-only'], check=True)
    os.environ['SKIP_GENERATE'] = '1'
    if args.mode == 'ui':
        classes = capture('python3', 'Scripts/check-testplan-sync.py', '--classes', 'FullUI').split()
        if not classes:
            raise ValueError('FullUI registry selected no test classes.')
        for name in sorted(classes):
            verification.phase(f'ui:{name}', ['./Scripts/test.sh', 'ui', '--no-build', name])
    else:
        verification.phase('smoke', ['./Scripts/test.sh', 'smoke', '--no-build'])
    proof = hosted_proof(identity['build']['commit']) if clean else None
    evidence = {'github': proof} if proof else None
    verification.phase('gate', ['./Scripts/ci-gate.sh'], evidence)
    os.environ['SKIP_GENERATE'] = '1'
    if not proof and not args.no_build:
        subprocess.run(['./Scripts/build-for-testing.sh', '--reuse'], check=True)
    packages = capture('bash', '-c',
        'source Scripts/build-inputs.env; printf "%s\\n" "${TRINKET_TEST_PACKAGES[@]}"').splitlines()
    for package in packages:
        verification.phase(f'unit:{package}', ['./Scripts/test-package.sh', '--no-build', package], evidence)
    print('All deploy verification phases passed.', flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(f'Deploy verification stopped: {error}')
