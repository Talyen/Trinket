"""Allow local TestFlight proof only after documented GitHub Mac starvation."""
from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess
import sys

ALLOCATION_ERROR = (
    'The job was not acquired by Runner of type hosted even after multiple attempts'
)
MAC_JOBS = {
    'tests / Build and smoke UI',
    'tests / Device Release compilation',
    'tests / Unit tests (iOS)',
    'Qualified release journeys',
}


class LocalRequired(Exception):
    """A required Mac was unavailable. The same checks must now run locally."""


def allocation(jobs, annotations, now):
    """Return a qualifying job ID. A real or ambiguous failure always wins."""
    eligible = None
    aggregate_failed = False
    cancelled = False
    for job in jobs:
        result = job.get('conclusion')
        if result in ('success', 'skipped', 'neutral'):
            continue
        if job['name'] == 'tests / CI OK' and result == 'failure':
            aggregate_failed = True
            continue
        unassigned = (job['name'] in MAC_JOBS and job.get('labels') == ['xcode-27']
                      and not job.get('runner_id') and not job.get('runner_name') and job.get('steps') == [])
        if result == 'cancelled' and unassigned and any(
                a.get('message') == ALLOCATION_ERROR for a in annotations(job['id'])):
            cancelled = True
        elif result is not None or job['status'] == 'completed':
            raise ValueError(f"Hosted check blocked local release: {job['name']} ({result})")
        elif not unassigned or job['status'] != 'queued':
            continue
        created = datetime.fromisoformat(job['created_at'].replace('Z', '+00:00'))
        if (now - created).total_seconds() >= 600:
            eligible = job['id']
    if aggregate_failed and not cancelled:
        raise ValueError('CI failed without a confirmed Mac allocation failure.')
    return eligible


def check(api, repository, commit, run_id):
    prefix = f'repos/{repository}'
    pages = api(f'{prefix}/actions/runs/{run_id}/jobs?filter=latest&per_page=100')
    jobs = [job for page in pages for job in page['jobs']]
    if not jobs and pages and pages[0].get('total_count') == 0:
        return None
    if not jobs or len(jobs) != pages[0]['total_count'] or any(job['head_sha'] != commit for job in jobs):
        raise ValueError('Incomplete or mismatched job evidence for local release.')
    def annotations(job_id):
        return [a for page in api(f'{prefix}/check-runs/{job_id}/annotations?per_page=100') for a in page]
    return allocation(jobs, annotations, datetime.now(timezone.utc))


def consider(api, repository, commit, status):
    if os.environ.get('TRINKET_RELEASE_FALLBACK') != '1' or not status.get('run_id'):
        return
    if status.get('status') == 'completed' and (status.get('conclusion') == 'success' or status.get('standard_passed')):
        return
    job = check(api, repository, commit, status['run_id'])
    if job:
        raise LocalRequired(f"GitHub Mac job {job} unassigned for at least 10 minutes")


def execute(command, **options):
    helper = os.environ.get('CODEX_HEAVY_LANE_HELPER', str(Path.home() / 'Developer/.coordination/heavy_lane.py'))
    owner = os.environ.get('CODEX_THREAD_ID') or f'trinket-release:{os.getpid()}'
    # Bound each phase independently. Never hold the host lane while waiting on GitHub.
    environment = dict(options.pop('env', os.environ))
    for key in ('TRINKET_DEPLOY_BASE_COMMIT', 'TRINKET_DEPLOY_FEEDBACK_BASE_COMMIT',
                'TRINKET_RELEASE_FALLBACK', 'TRINKET_DEPLOY_VERIFICATION_STATE',
                'RUBYOPT', 'RUBYLIB', 'GEM_HOME', 'GEM_PATH', 'BUNDLE_GEMFILE', 'BUNDLE_PATH', 'BUNDLER_SETUP',
                'TRINKET_DEPLOY_CACHE_ROOT', 'TRINKET_TESTFLIGHT_STATE_ROOT'):
        environment.pop(key, None)
    return subprocess.run([sys.executable, helper, '--owner', owner, '--wait', '900', '--timeout', '900',
                           '--', 'env', 'TRINKET_ALLOW_HEAVY_LOCAL=1', *command], env=environment, **options)
