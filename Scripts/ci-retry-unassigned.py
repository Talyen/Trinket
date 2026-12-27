"""Retry a failed main verification once when GitHub never assigned a Mac."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import time

from internal.release_fallback import allocation


def api(path, *, post=False):
    command = ['gh', 'api', '--method', 'POST' if post else 'GET', f'repos/{os.environ["GITHUB_REPOSITORY"]}/{path}']
    response = subprocess.run(command, check=True, text=True, stdout=subprocess.PIPE, timeout=25)
    return None if post else json.loads(response.stdout)


def eligible(run, repository):
    path = f'actions/runs/{run["id"]}'
    live = api(path)
    if not (live['run_attempt'] == run['run_attempt'] == 1 and live['head_sha'] == run['head_sha']
            and live['status'] == 'completed' and live['conclusion'] == 'failure'
            and live['path'] == '.github/workflows/ci.yml' and live['event'] in ('schedule', 'workflow_dispatch')
            and live['head_branch'] == 'main' and live['head_repository']['full_name'] == repository
            and api('git/ref/heads/main')['object']['sha'] == run['head_sha']):
        return False
    data = api(f'{path}/jobs?filter=latest&per_page=100')
    jobs = data['jobs']
    if len(jobs) != data['total_count'] or any(
            job['status'] != 'completed' or job['head_sha'] != run['head_sha'] or job['run_attempt'] != 1
            for job in jobs):
        return False

    def annotations(job_id):
        return api(f'check-runs/{job_id}/annotations?per_page=100')

    # Completed jobs only: the release helper's queued-job timeout cannot qualify.
    try:
        return allocation(jobs, annotations, datetime.now(timezone.utc)) is not None
    except ValueError as error:
        print(f'Skipping recovery: {error}')
        return False


def recover(run, repository):
    if eligible(run, repository):
        print('Confirmed unassigned Mac. Rechecking in 90 seconds.', flush=True)
        time.sleep(90)
        if eligible(run, repository):
            api(f'actions/runs/{run["id"]}/rerun-failed-jobs', post=True)
            print('Requested failed job rerun.')


if __name__ == '__main__':
    recover(json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())['workflow_run'],
            os.environ['GITHUB_REPOSITORY'])
