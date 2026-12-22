#!/usr/bin/env python3
"""Recover unstarted hosted Mac jobs on the current main push only."""

import json
import os
from pathlib import Path
import subprocess
import time

BACKOFF = {1: 90, 2: 240}
ALLOCATION_ERROR = 'The job was not acquired by Runner of type hosted even after multiple attempts'
MAC_JOBS = {'tests / gate / Generate and style', 'tests / Build and smoke UI'} | {
    f'tests / Unit tests ({name})' for name in ('Logic', 'Content', 'Support', 'Battle', 'State', 'Persistence')
}


def api(path, *, post=False):
    command = ['gh', 'api', '--method', 'POST' if post else 'GET', f'repos/{os.environ["GITHUB_REPOSITORY"]}/{path}']
    response = subprocess.run(command, check=True, text=True, stdout=subprocess.PIPE, timeout=25)
    return None if post else json.loads(response.stdout)


def current(run, repository):
    live = api(f'actions/runs/{run["id"]}')
    return (live['run_attempt'] == run['run_attempt'] and live['head_sha'] == run['head_sha']
            and live['status'] == 'completed' and live['conclusion'] == 'failure'
            and live['path'] == '.github/workflows/ci.yml' and live['event'] == 'push'
            and live['head_branch'] == 'main' and live['head_repository']['full_name'] == repository
            and api('git/ref/heads/main')['object']['sha'] == run['head_sha'])


def retry_target(run):
    # Check the latest jobs, including successes retained from previous attempts.
    data = api(f'actions/runs/{run["id"]}/jobs?filter=latest&per_page=100')
    jobs = data['jobs']
    if len(jobs) != data['total_count'] or not jobs:
        return None
    eligible = []
    other_failure = False
    for job in jobs:
        if job['conclusion'] in ('success', 'skipped', 'neutral'):
            continue
        # The final Linux status reporter is expected to fail on missing jobs.
        if job['name'] == 'tests / CI OK' and job['conclusion'] == 'failure':
            continue
        if (job['name'] in MAC_JOBS and job['status'] == 'completed'
                and job['conclusion'] == 'cancelled' and job['labels'] == ['xcode-27']
                and job.get('runner_id') == 0 and not job.get('runner_name') and job.get('steps') == []
                and job['run_attempt'] == run['run_attempt'] and job['head_sha'] == run['head_sha']):
            annotations = api(f'check-runs/{int(job["id"])}/annotations?per_page=100')
            if any(item.get('message') == ALLOCATION_ERROR for item in annotations):
                eligible.append(int(job['id']))
                continue
        other_failure = True
    if not eligible:
        return None
    # One request per attempt. Bulk retry is safe only when every unsuccessful
    # workload failed allocation. Never replay an unrelated failed test.
    if len(eligible) > 1 and not other_failure:
        return f'actions/runs/{run["id"]}/rerun-failed-jobs'
    return f'actions/jobs/{eligible[0]}/rerun'


def recover(run, repository):
    delay = BACKOFF.get(run['run_attempt'])
    if not delay or not current(run, repository):
        return
    target = retry_target(run)
    if not target:
        print('No confirmed unassigned Mac job.')
        return
    print(f'Waiting {delay}s before {target}', flush=True)
    time.sleep(delay)
    if current(run, repository) and retry_target(run) == target:
        api(target, post=True)
        print('Requested retry.')
    else:
        print('Run superseded or evidence changed. Skipping retry.')


if __name__ == '__main__':
    recover(json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())['workflow_run'],
            os.environ['GITHUB_REPOSITORY'])
