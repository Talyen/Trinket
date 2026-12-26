#!/usr/bin/env python3
"""Classifier and formatter tests for player-facing release notes."""

from __future__ import annotations

import io
from contextlib import redirect_stdout
from unittest.mock import patch
import sys
import tempfile
import unittest
from pathlib import Path

from script_test_support import load_script, run_captured, temporary_path

notes = load_script("release_notes_user", "release-notes-user.py")


def commit(
    subject: str,
    *files: str,
    body: str = "",
) -> notes.Commit:
    return notes.Commit(subject=subject, body=body, files=files)


class ReleaseNotesUserTests(unittest.TestCase):

    def test_automatic_baseline_ignores_unmerged_future_release_tags(self) -> None:
        with temporary_path() as root:
            def git(*args):
                return run_captured(["git", "-c", "commit.gpgsign=false", *args], cwd=root, check=True)
            git("init", "-b", "main")
            git("config", "user.name", "Fixture")
            git("config", "user.email", "fixture@example.invalid")
            git("commit", "--allow-empty", "-m", "feat: previous release")
            git("tag", "v1.0.0")
            git("commit", "--allow-empty", "-m", "fix: restore battle rewards")
            git("checkout", "-b", "future-release")
            git("commit", "--allow-empty", "-m", "feat: future release")
            git("tag", "v99.0.0")
            git("checkout", "main")
            with patch.object(notes, "ROOT", root):
                baseline = notes.latest_tag()
                parsed = notes.load_commits(baseline)
            self.assertEqual(baseline, "v1.0.0")
            self.assertEqual([entry.subject for entry in parsed], ["fix: restore battle rewards"])


    def test_git_log_preserves_marker_text_and_unusual_product_filenames(self) -> None:
        with temporary_path() as root:
            def git(*args):
                return run_captured(["git", "-c", "commit.gpgsign=false", *args], cwd=root, check=True)
            git("init")
            git("config", "user.name", "Fixture")
            git("config", "user.email", "fixture@example.invalid")
            name = "ContentManifest/card \n===COMMIT===.tsv"
            path = root / name
            path.parent.mkdir()
            path.write_text("content")
            git("add", "--", name)
            body = "- Restore battle rewards.\n===BODY===\n===FILES===\n===COMMIT==="
            git("commit", "-m", "fix: restore rewards", "-m", body)
            # An empty body must not be confused with the file-list separator.
            path.write_text("changed")
            git("add", "--", name)
            git("commit", "-m", "fix: improve rewards")
            with patch.object(notes, "ROOT", root):
                parsed = notes.load_commits(None)
            self.assertEqual(parsed, [commit("fix: improve rewards", name),
                                      commit("fix: restore rewards", name, body=body)])
            self.assertEqual(notes.build_notes(parsed)[1],
                             ["• Improve rewards", "• Restore battle rewards."])

    def test_release_dry_run_prints_player_draft_without_writing_notes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "notes.txt"
            output.write_text("existing release notes")
            draft = io.StringIO()
            with patch.object(notes, "OUTPUT", output), patch.object(notes, "latest_tag", return_value=None), \
                 patch.object(notes, "load_commits", return_value=[commit("fix: restore battle rewards", "Packages/Rewards.swift")]), \
                 patch.object(sys, "argv", ["release-notes-user.py", "--dry-run", "--version", "0.2.0"]), redirect_stdout(draft):
                notes.main()
            self.assertIn("Restore battle rewards", draft.getvalue())
            self.assertEqual(output.read_text(), "existing release notes")

    def test_release_notes_normalize_and_reject_em_dashes(self) -> None:
        self.assertEqual(notes.simplify_line("fix battle rewards — keep gold"), "Fix battle rewards - keep gold")
        with self.assertRaises(SystemExit):
            notes.validate_notes_text("Update — no em dashes allowed")


if __name__ == "__main__":
    unittest.main()
