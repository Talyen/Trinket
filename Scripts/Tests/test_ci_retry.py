"""Regression coverage for the write-capable allocation recovery workflow."""

import unittest
from unittest.mock import patch

from script_test_support import load_script

retry = load_script('ci_retry_unassigned', 'ci-retry-unassigned.py')


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.run = dict(id=1, head_sha='abc', run_attempt=1, head_branch='main', status='completed',
                        conclusion='failure', path='.github/workflows/ci.yml', event='schedule',
                        head_repository={'full_name': 'owner/repo'})
        self.job = dict(id=20, name='tests / Unit tests (iOS)', run_attempt=1, head_sha='abc',
                        created_at='2026-12-27T14:16:02Z', status='completed', conclusion='cancelled', labels=['xcode-27'], steps=[],
                        runner_id=0, runner_name='')
        self.jobs = [self.job, dict(self.job, id=30, name='tests / CI OK', conclusion='failure')]
        self.posts = []
        self.head = 'abc'
        self.message = "The job was not acquired by Runner of type hosted even after multiple attempts"

    def api(self, path, *, post=False):
        if post:
            self.posts.append(path)
        elif path == 'actions/runs/1':
            return self.run
        elif path == 'git/ref/heads/main':
            return {'object': {'sha': self.head}}
        elif path == 'actions/runs/1/jobs?filter=latest&per_page=100':
            return {'jobs': self.jobs, 'total_count': len(self.jobs)}
        elif path.startswith('check-runs/'):
            return [{'message': self.message}]
        else:
            self.fail(path)

    def recover(self, during_wait=None):
        with patch.object(retry, 'api', side_effect=self.api), patch.object(retry.time, 'sleep', side_effect=during_wait) as wait:
            retry.recover(self.run.copy(), 'owner/repo')
            return wait

    def test_only_first_attempt_on_current_main(self):
        for event in ('schedule', 'workflow_dispatch'):
            self.run.update(event=event)
            self.recover().assert_called_once_with(90)
            self.assertEqual(self.posts.pop(), 'actions/runs/1/rerun-failed-jobs')
        self.recover(lambda _: self.run.update(run_attempt=2))
        self.recover().assert_not_called()
        self.run.update(run_attempt=1, event='push')
        self.recover().assert_not_called()
        self.run.update(event='schedule')
        self.recover(lambda _: setattr(self, 'head', 'new'))
        self.assertFalse(self.posts)

    def test_never_retry_mixed_failures(self):
        self.jobs.append(dict(self.job, id=21, conclusion='failure', steps=[{'name': 'Test'}]))
        self.recover().assert_not_called()
        self.assertFalse(self.posts)

    def test_only_explicit_allocation_failures_are_eligible(self):
        for change in (dict(steps=[{'name': 'checkout'}]), dict(runner_id=4), dict(runner_name='mac'),
                       dict(conclusion='failure'), dict(labels=['ubuntu-latest']), dict(head_sha='other'),
                       dict(name='tests / Other'), dict(run_attempt=2), dict(steps=None)):
            self.jobs = [{**self.job, **change}]
            self.recover().assert_not_called()
        self.jobs = [self.job]
        self.message = 'The job has exceeded the maximum execution time'
        self.recover().assert_not_called()
        self.assertFalse(self.posts)
