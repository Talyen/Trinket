#!/usr/bin/env python3
"""Reuse completed exact-commit standard checks with available UI products."""
from __future__ import annotations

import json
import argparse
import os
from pathlib import Path
import re
import subprocess
import time

from internal.cli import load_sibling

SHARDS = load_sibling('reuse_package_scopes', 'ci-path-filter.py').VERIFIED_SHARDS


def api(endpoint: str) -> list[dict]:
    result = subprocess.run(
        ["gh", "api", "--paginate", "--slurp", endpoint],
        check=True, capture_output=True, text=True, timeout=90,
    )
    return json.loads(result.stdout)


def matches_source(run: dict, sha: str, branch: str) -> bool:
    verified_event = run.get('event') == 'push' or (
        run.get('event') == 'workflow_dispatch' and run.get('display_title') in ('Trinket CI (verified)', 'Trinket CI (release)'))
    return verified_event and run.get('head_sha') == sha and run.get('head_branch') == branch


def source_runs(repository: str, sha: str, branch: str) -> list[dict]:
    pages = api(f'repos/{repository}/actions/workflows/ci.yml/runs?head_sha={sha}&per_page=20')
    return [run for page in pages for run in page.get('workflow_runs', [])
            if isinstance(run, dict) and matches_source(run, sha, branch)]


def completed_run(run: dict) -> bool:
    return run.get('status') == 'completed' and run.get('conclusion') in ('success', 'failure')


def only_advisory_ui_failed(jobs: list[dict]) -> bool:
    advisory = {'tests / Exhaustive UI (All)', 'tests / Exhaustive OK (advisory)'}
    failed = [job for job in jobs if job.get('conclusion') not in ('success', 'skipped')]
    return bool(failed) and all(job.get('name') in advisory and job.get('conclusion') == 'failure' for job in failed)


def screenshot_only_failure(repository: str, jobs: list[dict]) -> bool:
    """Accept only fully identified screenshot-journey failures; unknown evidence blocks reuse."""
    if not only_advisory_ui_failed(jobs):
        return False
    ui = [job for job in jobs if job.get('name') == 'tests / Exhaustive UI (All)' and job.get('conclusion') == 'failure']
    if len(ui) != 1 or type(ui[0].get('id')) is not int:
        return False
    try:
        log = subprocess.check_output(['gh', 'api', f'repos/{repository}/actions/jobs/{ui[0]["id"]}/logs'],
                                      text=True, timeout=90)
    except (OSError, subprocess.SubprocessError):
        return False
    classifications = re.findall(r'Classification:\s*(\S+)', log)
    counts = re.findall(r'Issues:\s*(\d+)\s*\(showing at most\s*(\d+)\)', log)
    issues = re.findall(r'\d+\.\s+test-failure:\s+TrinketUITests\s+\((LocalizationUITests/test\w+Screenshots\(\))\)', log)
    return (classifications == ['test-failure'] and len(counts) == 1
            and int(counts[0][0]) > 0 and int(counts[0][0]) <= int(counts[0][1])
            and len(issues) == int(counts[0][0])
            and all(re.fullmatch(r'LocalizationUITests/test\w+Screenshots\(\)', issue) for issue in issues))


def successful_build_step(build: dict, sha: str) -> bool:
    attempt, steps = build.get('run_attempt'), build.get('steps')
    return (type(attempt) is int and attempt > 0 and build.get('head_sha') == sha
            and isinstance(steps, list)
            and any(isinstance(step, dict) and step.get('name') == 'Restore warm cache and build'
                    and step.get('conclusion') == 'success' for step in steps))


def build_artifact(run: dict, build: dict, artifacts: list[dict], sha: str) -> str | None:
    """Bind one available archive to the build step that produced it."""
    attempt, run_id = build.get('run_attempt'), run.get('id')
    if type(run_id) is not int or run_id < 1 or not successful_build_step(build, sha):
        return None
    name = f'build-derived-data-{run_id}-{attempt}'
    matching = [artifact for artifact in artifacts if isinstance(artifact, dict)
                and artifact.get('name') == name and artifact.get('expired') is False]
    return name if len(matching) == 1 else None


def producing_artifact(run: dict, builds: list[dict], artifacts: list[dict], sha: str) -> str | None:
    # Partial reruns can repeat a successful job without republishing its
    # archive. Find an unambiguous original producer, newest attempt first.
    by_attempt: dict[int, list[dict]] = {}
    for build in builds:
        attempt = build.get('run_attempt')
        if type(attempt) is int and attempt > 0:
            by_attempt.setdefault(attempt, []).append(build)
    for attempt in sorted(by_attempt, reverse=True):
        producers = by_attempt[attempt]
        if len(producers) == 1:
            name = build_artifact(run, producers[0], artifacts, sha)
            if name:
                return name
    return None


def product_proof(run: dict, jobs: list[dict], artifacts: list[dict], sha: str, branch: str,
                  *, history: list[dict] | None = None) -> dict[str, str] | None:
    # Transferring exact-revision products never substitutes for another gate.
    # A path-filtered, still-running, or UI-failed workflow can have a valid archive.
    if not matches_source(run, sha, branch):
        return None
    builds = [job for job in jobs if job.get('name') == 'tests / Build and smoke UI']
    if len(builds) != 1 or builds[0].get('head_sha') != sha:
        return None
    producers = [job for job in (history if history is not None else jobs)
                 if job.get('name') == builds[0]['name']]
    name = producing_artifact(run, producers, artifacts, sha)
    if not name:
        return None
    return {'products': 'true', 'standard': 'false', 'assets': 'false',
            'run-id': str(run['id']), 'build-artifact': name}


def complete_packages(successful: dict) -> bool:
    """Require a complete, executed package and gate portfolio for this revision."""
    ios_shards = {shard: packages for shard, packages in SHARDS.items() if shard != "Logic"}
    required = {"tests / CI OK", "tests / gate / Portable checks", "tests / Build and smoke UI"}
    required.update(f"tests / Unit tests ({shard})" for shard in ios_shards)
    if not required.issubset(successful):
        return False
    # A fallback image can provide developer feedback. Only a qualified
    # compiler can supply standard evidence for reuse or release.
    for name in required:
        if name in ("tests / CI OK", "tests / gate / Portable checks"):
            continue
        steps = successful.get(name, {}).get("steps")
        if not isinstance(steps, list) or not any(
                isinstance(step, dict) and step.get("name") == "Record qualified Xcode"
                and step.get("conclusion") == "success" for step in steps):
            return False
    for shard, packages in ios_shards.items():
        steps = successful[f"tests / Unit tests ({shard})"].get("steps", [])
        scope = f"Test packages ({' '.join(packages)})"
        if not isinstance(steps, list) or not all(any(
            isinstance(step, dict) and step.get("name") == scope and step.get("conclusion") == "success"
            for step in steps
        ) for scope in (scope, 'Record completed package execution')):
            return False
    return True


def proof(run: dict, jobs: list[dict], artifacts: list[dict], sha: str, branch: str,
          *, history: list[dict] | None = None, screenshot_failure: bool = False) -> dict[str, str] | None:
    if not matches_source(run, sha, branch) or not completed_run(run):
        return None
    if run.get('conclusion') == 'failure':
        # Only a fully identified screenshot failure may coexist with green standard proof.
        if not screenshot_failure or not only_advisory_ui_failed(jobs):
            return None
    successful = {job.get("name"): job for job in jobs if job.get("conclusion") == "success"}
    if not complete_packages(successful):
        return None
    # A skipped build/unit suite cannot prove product verification. A missing or
    # expired artifact also forces the ordinary build+smoke path, not a false pass.
    build = successful["tests / Build and smoke UI"]
    if not successful_build_step(build, sha):
        return None
    if not any(step.get('name') == 'Record completed Smoke execution' and step.get('conclusion') == 'success'
               for step in successful.get('tests / Build and smoke UI', {}).get('steps', [])):
        return None
    producers = [job for job in (history if history is not None else jobs)
                 if job.get('name') == build['name']]
    artifact = producing_artifact(run, producers, artifacts, sha)
    if not artifact:
        return None
    return {
        "standard": "true",
        "assets": str("tests / Prepared asset integrity" in successful).lower(),
        "run-id": str(run["id"]),
        "build-artifact": artifact,
    }


def find_proof(repository: str, sha: str, branch: str, run_id: str, products_only=False) -> dict[str, str]:
    fallback = {"standard": "false", "assets": "false", "run-id": "", "build-artifact": ""}
    if products_only:
        fallback['products'] = 'false'
    try:
        for run in source_runs(repository, sha, branch):
            if str(run.get('id')) == run_id or (not products_only and not completed_run(run)):
                continue
            try:
                # filter=all retains successful jobs from previous attempts after a
                # failed-job rerun. Select the latest conclusion for each job name.
                pages = api(f"repos/{repository}/actions/runs/{run['id']}/jobs?filter=all&per_page=100")
                jobs = sorted((job for page in pages for job in page.get("jobs", [])),
                              key=lambda job: int(job.get("id", 0)))
                latest = {job["name"]: job for job in jobs}
                pages = api(f"repos/{repository}/actions/runs/{run['id']}/artifacts?per_page=100")
                artifacts = [item for page in pages for item in page.get("artifacts", [])]
                if products_only:
                    candidate = product_proof(run, list(latest.values()), artifacts, sha, branch, history=jobs)
                else:
                    screenshots = run.get('conclusion') == 'failure' and screenshot_only_failure(repository, list(latest.values()))
                    candidate = proof(run, list(latest.values()), artifacts, sha, branch,
                                      history=jobs, screenshot_failure=screenshots)
                if candidate:
                    return candidate
                if not products_only and run.get('conclusion') == 'failure':
                    return fallback
            except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError) as error:
                print(f"Cannot use verification run {run.get('id', 'unknown')}: {error}")
                if not products_only and run.get('conclusion') == 'failure':
                    return fallback
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as error:
        print(f"Cannot establish prior verification; running ordinary checks: {error}")
    return fallback


def wait_for_build(repository: str, sha: str, branch: str) -> None:
    """Wait only for an exact push already producing products, never its tests."""
    try:
        runs = [run for run in source_runs(repository, sha, branch)
                if run.get('event') == 'push' and run.get('status') in ('in_progress', 'queued', 'pending')]
        if not runs:
            return
        endpoint = f"repos/{repository}/actions/runs/{runs[0]['id']}/jobs?per_page=100"
        started = time.monotonic()
        # Superseding a push can leave this workflow pending with no jobs
        # until the previous Mac runners have finished shutting down.
        while time.monotonic() - started < 720:
            builds = [job for page in api(endpoint) for job in page.get('jobs', [])
                      if job.get('name') == 'tests / Build and smoke UI' and job.get('head_sha') == sha]
            if not builds or (len(builds) == 1 and builds[0].get('status') == 'queued'):
                if time.monotonic() - started >= 90:
                    print('No active smoke build after 90s. Requesting the release runner.', flush=True)
                    return
                if not builds:
                    current = api(f"repos/{repository}/actions/runs/{runs[0]['id']}")
                    if not current or current[0].get('status') == 'completed':
                        return
                print('Waiting for the matching push to start its smoke build.', flush=True)
                time.sleep(30)
                continue
            if len(builds) != 1 or builds[0].get('status') != 'in_progress':
                return
            steps = [step for step in builds[0].get('steps', [])
                     if step.get('name') == 'Restore warm cache and build']
            if len(steps) != 1 or steps[0].get('status') == 'completed':
                return
            print('Waiting for the matching smoke build to publish products.', flush=True)
            time.sleep(20)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f'Build progress unavailable, using ordinary product lookup: {error}')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--products-only', action='store_true', help='Transfer products without certifying standard checks')
    parser.add_argument('--wait-for-build', action='store_true', help='Wait briefly on Linux before Mac product lookup')
    args = parser.parse_args()
    # A comparison workflow may explicitly check out an older requested commit.
    source_sha = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    if args.wait_for_build:
        if not args.products_only:
            parser.error('--wait-for-build requires --products-only')
        wait_for_build(os.environ['GITHUB_REPOSITORY'], source_sha, os.environ['GITHUB_REF_NAME'])
        return
    result = find_proof(os.environ["GITHUB_REPOSITORY"], source_sha,
                        os.environ["GITHUB_REF_NAME"], os.environ["GITHUB_RUN_ID"], args.products_only)
    with Path(os.environ["GITHUB_OUTPUT"]).open("a") as output:
        output.write("".join(f"{key}={value}\n" for key, value in result.items()))
    if result["standard"] == "true":
        url = f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{result['run-id']}"
        print(f"Reusing successful standard checks and test products: {url}")
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a") as summary:
            summary.write(f"### Exact-commit verification reuse\n\nStandard checks already passed [this run]({url}) for `{source_sha}`.\n")
    elif result.get('products') == 'true':
        print(f'Using exact-commit test products from run {result["run-id"]}; all requested checks still run.')
    else:
        print("No complete exact-commit proof with available products; running ordinary checks.")


if __name__ == "__main__":
    main()
