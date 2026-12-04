from __future__ import annotations

import contextlib
import io
import json
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from script_test_support import ROOT, ScriptRegressionTestCase, load_script, run_captured


class DocumentationTests(ScriptRegressionTestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.check_docs = load_script("check_docs", "check-docs.py")

    def test_new_plan_scaffold_creates_lifecycle_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "Scripts").mkdir()
            (root / "Docs/Plans").mkdir(parents=True)
            script = root / "Scripts/new-plan.sh"
            shutil.copy2(ROOT / "Scripts/new-plan.sh", script)
            run_captured([str(script), "Fixture"], cwd=root, expected=0)
            text = (root / "Docs/Plans/Fixture.md").read_text(encoding="utf-8")
            self.assertIn("type: execution-plan", text)
            self.assertIn("status: active", text)
            self.assertIn("expires:", text)
            self.assertNotIn("Archived", text)
            self.assertIn("delete this plan", text)

    def test_plan_metadata_requires_lifecycle_fields_and_blocked_reason(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            valid = root / "valid.md"
            valid.write_text(
                "---\n"
                "type: execution-plan\n"
                "status: active\n"
                "created: 2026-08-20\n"
                "updated: 2026-08-20\n"
                "expires: 2026-09-03\n"
                "---\n\n# Plan\n",
                encoding="utf-8",
            )
            metadata, errors = self.check_docs._check_plans.plan_metadata(valid)
            self.assertEqual(errors, [])
            self.assertEqual(metadata["status"], "active")

            blocked = root / "blocked.md"
            blocked.write_text(valid.read_text(encoding="utf-8").replace("status: active", "status: blocked"), encoding="utf-8")
            _, errors = self.check_docs._check_plans.plan_metadata(blocked)
            self.assertIn("blocked plans require reason", errors)
            blocked.write_text(valid.read_text().replace("status: active", "status: active\nstatus: blocked\nreason: pending"))
            _, errors = self.check_docs._check_plans.plan_metadata(blocked)
            self.assertIn("duplicate status", errors)

    def test_local_document_checks_scope_dependencies_and_full_gate_retains_global_validation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            subprocess.run(["git", "init", "-q", str(parent)], check=True)
            (parent / ".gitignore").write_text("export/\n")
            root = parent / "export"
            root.mkdir()
            scripts = root / "Scripts"
            scripts.mkdir()
            for name in ("check-docs.py", "check-plans.py", "check-links.py", "check-testplan-sync.py", "internal/ui_registration.py", "internal/markdown.py", "internal/cli.py", "internal/doc_diagnostics.py", "internal/output_retention.py"):
                (scripts / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / "Scripts" / name, scripts / name)
            for name, content in {
                "Scripts/internal/change_routing.py": "def guidance_references(): return set()\n",
                "Scripts/internal/agent_tasks.py": "def load_tasks(root): return []\ndef validate_reference(root, reference): pass\n",
                "Scripts/config/ui-tests.tsv": "Smoke|SHELL|SmokeFixture\nFullUI||FullFixture\n",
                "TrinketUITests/Smoke/Fixture.swift": "class SmokeFixture: TrinketUITestCase {}",
                "TrinketUITests/Fixture.swift": "class FullFixture: TrinketUITestCase {}",
                "Smoke.xctestplan": json.dumps({"testTargets": [{"automaticallyIncludesTests": False, "selectedTests": ["SmokeFixture"], "target": {"name": "TrinketUITests"}}]}),
                "FullUI.xctestplan": json.dumps({"testTargets": [{"automaticallyIncludesTests": False, "selectedTests": ["FullFixture"], "target": {"name": "TrinketUITests"}}]}),
                ".github/workflows/tests.yml": "  build:\n      run: check-testplan-sync.py --classes Smoke\n      command: ./Scripts/test.sh smoke --no-build ${{ steps.ui-matrices.outputs.smoke-targets }}\n  exhaustive-ui:\n      run: check-testplan-sync.py --classes FullUI\n      command: python3 Scripts/ci-exhaustive-ui.py ${{ steps.ui-targets.outputs.targets }}\n",
                "Docs/AgentContext/README.md": "# Context",
                "Docs/Audits/Proposals.md": "# Proposals",
                "README.md": "# Fixture\nA clean pass is valid. Historical label: QuickSmoke.\n",
            }.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content)
            plan = root / "Docs/Plans/Pending work.md"
            plan.parent.mkdir()
            original = (
                "---\ntype: execution-plan\nstatus: active\n"
                "created: 2000-01-01\nupdated: 2000-01-03\nexpires: 2000-01-02\n"
                "---\n\n# Pending decision\n"
            )
            plan.write_text(original)

            def run(name, *args, status=0, message="", hosted=False):
                result = run_captured([sys.executable, str(scripts / name), *args], cwd=root,
                                      env=self.verification_environment(hosted=hosted))
                self.assertEqual(result.returncode, status, result.stdout + result.stderr)
                self.assertIn(message, result.stdout + result.stderr)
                return result

            for name in ("check-plans.py",):
                with self.subTest(checker=name):
                    run(name, message="Warning:")
                    run(name, "--final", status=1, message="active plan remains")
                    run(name, "--final", "--paths", "README.md", message="Warning:")
                    run(name, "--final", "--paths", str(plan), status=1, message="active plan remains")
                    run(name, "--final", "--keep-plan", "--paths", "Docs/Plans/Pending work.md")
                    run(name, "--final", "--paths", "Docs/Plans/Deleted.md")
                    for args in (("--paths",), ("--paths", "Docs"), ("--paths", "../outside.md")):
                        run(name, *args, status=2)
                    plan.write_text(original.replace("status: active", "status: blocked\nreason: Pending decision"))
                    run(name, "--final")
                    plan.write_text(original.replace("status: active", "status: blocked"))
                    run(name, "--paths", "README.md", status=1, message="blocked plans require reason")
                    plan.write_text(original.replace("expires: 2000-01-02\n", ""))
                    run(name, "--paths", "README.md", status=1, message="missing expires")
                    plan.write_text(original.replace("status: active", "status: complete"))
                    run(name, "--paths", "README.md", status=1, message="must be deleted")
                    archive = plan.parent / "Archived" / plan.name
                    archive.parent.mkdir(exist_ok=True)
                    plan.rename(archive)
                    run(name, "--paths", "README.md", status=1, message="execution plans are allowed only directly")
                    archive.unlink()
                    parallel = root / ".agents/plans/Parallel.md"
                    parallel.parent.mkdir(parents=True, exist_ok=True)
                    parallel.write_text("# Parallel plan")
                    run(name, "--paths", "README.md", status=1, message="execution plans are allowed only directly")
                    parallel.unlink()
                    plan.write_text(original)

            (root / "Docs/Broken.md").write_text("[missing](missing.md)")
            run("check-docs.py", "--final", "--paths", "README.md")
            run("check-docs.py", "--paths", "Docs/Broken.md", status=1, message="missing.md")
            run('check-docs.py', '--paths', 'README.md', status=1, message='missing.md', hosted=True)
            run("check-docs.py", status=1, message="missing.md")
            (root / "Docs/Broken.md").unlink()
            # Inbound links remain in scope when their target is deleted or an
            # anchor disappears, even if the linking document is unchanged.
            (root / 'Docs/Target.md').write_text('# Changed heading\n')
            (root / 'Docs/Incoming.md').write_text('[target](Target.md#old-heading)\n')
            run('check-docs.py', '--paths', 'Docs/Target.md', status=1, message='missing heading')
            (root / 'Docs/Target.md').unlink()
            run('check-docs.py', '--paths', 'Docs/Target.md', status=1, message='missing link target')
            (root / 'Docs/Incoming.md').unlink()
            (root / 'Docs/Folder').mkdir()
            (root / 'Docs/Folder/README.md').write_text('# Changed heading\n')
            (root / 'Docs/Incoming.md').write_text('[target](Folder/#old-heading)\n')
            run('check-docs.py', '--paths', 'Docs/Folder/README.md', status=1, message='missing heading')
            (root / 'Docs/Folder/README.md').unlink()
            run('check-docs.py', '--paths', 'Docs/Folder/README.md', status=1, message='missing heading target')
            (root / 'Docs/Incoming.md').write_text('[directory](Folder/)\n')
            run('check-docs.py', '--paths', 'Docs/Folder/README.md')
            (root / 'Docs/Folder').rmdir()
            run('check-docs.py', '--paths', 'Docs/Folder/README.md', status=1, message='missing link target Folder/')
            (root / 'Docs/Incoming.md').unlink()
            guide = root / "Packages/First/Tests/README.md"
            suite = root / "Packages/Second/Tests/SecondTests/Feature.swift"
            guide.parent.mkdir(parents=True)
            suite.parent.mkdir(parents=True)
            guide.write_text("Covered by `FeatureTests`.")
            suite.write_text("struct FeatureTests {}")
            run("check-docs.py", "--paths", str(guide))
            suite.unlink()
            run("check-docs.py", "--paths", str(suite), status=1, message="FeatureTests does not exist")
            run("check-docs.py", "--paths", "README.md")
            guide.unlink()
            # Changing checker implementation broadens structural validation,
            # but final closure still belongs to this task's supplied scope.
            run('check-docs.py', '--final', '--paths', 'Scripts/check-docs.py')
            plan.write_text(original.replace('status: active', 'status: blocked'))
            run('check-docs.py', '--paths', 'README.md')
            run('check-docs.py', '--paths', str(plan), status=1, message='blocked plans require reason')
            plan.write_text(original)
            # Removing the final class from a profile leaves the plan and its settings in place.
            for name in ('Profiles.xctestplan', 'Soak.xctestplan'):
                path = root / name
                stale = json.loads((root / 'FullUI.xctestplan').read_text())
                stale['configurations'] = [{'name': 'Preserve'}]
                path.write_text(json.dumps(stale))
                run('check-docs.py', '--paths', name, status=1, message=f'{name} selectedTests')
            checker = ROOT / 'Scripts/check-testplan-sync.py'
            run(checker, '--root', str(root), status=1, message='Soak.xctestplan selectedTests')
            run(checker, '--root', str(root), '--generate')
            run(checker, '--root', str(root))
            for name in ('Profiles.xctestplan', 'Soak.xctestplan'):
                repaired = json.loads((root / name).read_text())
                self.assertEqual(repaired['testTargets'][0]['selectedTests'], [])
                self.assertEqual(repaired['configurations'], [{'name': 'Preserve'}])
            (scripts / "config/ui-tests.tsv").write_text("SHELL=MissingTests")
            run('check-docs.py', '--final', '--paths', 'README.md')
            run('check-docs.py', '--paths', 'Scripts/config/ui-tests.tsv', status=1, message='expected suite|key|class')
            run('check-docs.py', status=1, message='expected suite|key|class')
            self.assertEqual(plan.read_text(), original)

    def test_proposal_evidence_resolves_in_the_linked_authored_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            owner = root / "owner.py"
            owner.write_text("def settle(): pass")
            proposals = root / "Proposals.md"
            proposals.write_text("| 02 | Settlement | [`settle`](owner.py) | Review |")
            with patch.object(self.check_docs, "ROOT", root):
                def failures():
                    return self.check_docs.proposal_evidence_failures(proposals)

                self.assertEqual(failures(), [])
                (root / ".gitignore").write_text("owner.py\n")
                self.assertIn("nonignored source", failures()[0])
                (root / ".gitignore").unlink()
                subprocess.run(["git", "add", "owner.py"], cwd=root, check=True)
                self.assertEqual(failures(), [])
                (root / "decoy.py").write_text(owner.read_text())
                owner.write_text("def settle_later(): pass")
                self.assertIn("owner.py does not contain 'settle'", failures()[0])
                proposals.write_text("| 02 | Settlement | `owner.py:1` | Review |")
                self.assertIn("must link a code identifier", failures()[0])

    def test_audit_inventory_matches_ownership_table(self) -> None:
        self.assertEqual(self.check_docs.audit_inventory_failures(), [])

    def test_audit_inventory_catches_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            audits = root / "Docs/Audits"
            audits.mkdir(parents=True)
            (audits / "README.md").write_text(
                "# Audits\n\n"
                "## Ownership\n\n"
                "| 01 | [01_PresentAudit.md](01_PresentAudit.md) | Present |\n"
                "| 03 | [03_MissingAudit.md](03_MissingAudit.md) | Missing |\n"
                "| 05 | [05_RetiredAudit.md](05_RetiredAudit.md) | Retired |\n"
                "\n"
                "### Confusable pairs\n\n"
                "| Unlisted elsewhere | [02_UnlistedAudit.md](02_UnlistedAudit.md) |\n"
            )
            (audits / "01_PresentAudit.md").write_text("# 01. Present Audit\n")
            (audits / "02_UnlistedAudit.md").write_text("# Wrong heading\n")
            (audits / "05_RetiredAudit.md").write_text("# 05. Retired Audit\n")
            with patch.object(self.check_docs, "ROOT", root):
                failures = self.check_docs.audit_inventory_failures()
            joined = "\n".join(failures)
            self.assertIn("02_UnlistedAudit.md: guide is not listed", joined)
            self.assertIn("03_MissingAudit.md, which does not exist", joined)
            self.assertIn("reuses retired audit number 05", joined)
            self.assertIn("does not start with '# 02.'", joined)

    def test_plan_marker_detection_reads_front_matter_only(self) -> None:
        check_plans = self.check_docs._check_plans
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plan = root / "plan.md"
            plan.write_text("---\ntype: execution-plan\nstatus: active\n---\n\n# Plan\n")
            self.assertTrue(check_plans.declares_execution_plan(plan))
            prose = root / "prose.md"
            prose.write_text("# Guide\n\nFront matter uses `type: execution-plan`.\n")
            self.assertFalse(check_plans.declares_execution_plan(prose))
            unfenced = root / "unfenced.md"
            unfenced.write_text("---\nA document starting with a rule.\n")
            self.assertFalse(check_plans.declares_execution_plan(unfenced))
            self.assertFalse(check_plans.declares_execution_plan(root / "missing.md"))


    def test_links_preserve_encoded_filenames_and_check_heading_destinations(self) -> None:
        links = load_script("review_links", "check-links.py")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "target #1.md"
            target.write_text("# Target\n")
            source = root / "source.md"
            source.write_text('[one](target%20%231.md#target) [two](<target %231.md>)\n'
                              '[three](<target %231.md#target> "title") [empty]()\n'
                              '[external](codex://threads/fixture)\n')
            with patch.object(links, "ROOT", root):
                self.assertEqual(links.broken_links([source]), [])
                (root / 'other.md').write_text('# Other\n')
                source.write_text('[missing](target%20%231.md#absent)\n[other](other.md#absent)\n')
                failures = links.broken_links([source])
                self.assertEqual(failures, ['source.md:1: missing heading target #1.md#absent',
                                            'source.md:2: missing heading other.md#absent'])
                from internal.doc_diagnostics import group_failures
                self.assertEqual(len(group_failures(failures)), 2)

    def test_markdown_inventory_preserves_git_filenames_and_excludes_ignored_reports(self) -> None:
        links = load_script("documentation_inventory", "check-links.py")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            (root / ".gitignore").write_text("ignored/\n")
            tracked = root / "règles.md"
            tracked.write_text("# Rules\n")
            subprocess.run(["git", "-C", str(root), "add", tracked.name], check=True)
            untracked = root / "notes with spaces.md"
            untracked.write_text("# Notes\n")
            (root / "ignored").mkdir()
            (root / "ignored/report.md").write_text("# Ignored\n")
            with patch.object(links, "ROOT", root):
                self.assertEqual(set(links.markdown_files()), {tracked, untracked})
                with patch.object(links.subprocess, "run", side_effect=subprocess.CalledProcessError(1, "git")):
                    with self.assertRaises(subprocess.CalledProcessError):
                        links.markdown_files()


    def test_markdown_under_executable_and_manifest_roots_selects_only_docs(self) -> None:
        for path in ("Scripts/README.md", "ContentManifest/README.md", "ArtManifest/README.md"):
            with self.subTest(path=path):
                output = subprocess.check_output(
                    [str(ROOT / "Scripts/handoff.sh"), "--dry-run", "--paths", path], cwd=ROOT, text=True,
                )
                self.assertIn("python3 ./Scripts/check-docs.py", output)
                self.assertNotIn("./Scripts/test-scripts.sh", output)
                self.assertNotIn("./Scripts/generate.sh", output)

    def test_handoff_dry_run_and_execution_share_cheap_slice_registry(self) -> None:
        config = (ROOT / "Scripts" / "config" / "cheap-slices.txt").read_text(encoding="utf-8")
        registry = [
            line.split("#", 1)[0].strip()
            for line in config.splitlines()
            if line.split("#", 1)[0].strip()
        ]
        self.assertEqual(
            registry,
            [
                "./Scripts/check-module-boundaries.sh",
                "python3 Scripts/localization.py check",
                "./Scripts/check-api-bans.sh",
                "./Scripts/release-notes.sh validate",
            ],
        )
        # Script infrastructure keeps the full registry; pure docs have no local slices.
        result = run_captured([str(ROOT / "Scripts" / "handoff.sh"), "--dry-run", "--paths", "Scripts/check-docs.py"],
                              cwd=ROOT, env=self.verification_environment(), expected=0)
        planned = [line.strip() for line in result.stdout.split("Deferred to CI:", 1)[0].splitlines() if line.startswith("  ")]
        self.assertIn('python3 ./Scripts/check-docs.py --paths Scripts/check-docs.py', planned)
        planned = [command.partition(' --paths ')[0] for command in planned]
        # Infrastructure scope includes docs plus cheap slices in registry order.
        self.assertIn("python3 ./Scripts/check-docs.py", planned)
        cheap_positions = [planned.index(cmd) for cmd in registry]
        self.assertEqual(cheap_positions, sorted(cheap_positions))
        self.assertEqual(planned[-len(registry):], registry)
        docs = run_captured([str(ROOT / "Scripts/handoff.sh"), '--dry-run', '--paths', 'Docs/Platform/Verification.md'],
                            cwd=ROOT, env=self.verification_environment(), expected=0)
        self.assertFalse(any(command in docs.stdout for command in registry))

    def test_mixed_script_and_docs_runs_docs_once(self) -> None:
        for hosted in (False, True):
            with self.subTest(hosted=hosted):
                result = run_captured(
                    [str(ROOT / "Scripts/handoff.sh"), "--dry-run", "--paths", "Scripts/build.sh", "Docs/Platform/Verification.md"],
                    cwd=ROOT,
                    env=self.verification_environment(hosted=hosted),
                    expected=0,
                )
                planned = [line.strip() for line in result.stdout.splitlines() if line.startswith("  ")]
                docs = [command for command in planned if command.startswith('python3 ./Scripts/check-docs.py')]
                self.assertEqual(docs, ['python3 ./Scripts/check-docs.py' + (
                    '' if hosted else ' --paths Docs/Platform/Verification.md Scripts/build.sh')])
                script_commands = [p for p in planned if p.startswith("./Scripts/test-scripts.sh")]
                paths = "--paths Docs/Platform/Verification.md Scripts/build.sh"
                self.assertEqual(script_commands, (
                    [f"./Scripts/test-scripts.sh --skip-docs {paths}"] if hosted else
                    [f"./Scripts/test-scripts.sh --syntax-only {paths}", f"./Scripts/test-scripts.sh --skip-docs {paths}"]
                ))

    def test_plain_script_scope_still_validates_docs(self) -> None:
        for hosted in (False, True):
            with self.subTest(hosted=hosted):
                result = run_captured(
                    [str(ROOT / "Scripts/handoff.sh"), "--dry-run", "--paths", "Scripts/build.sh"], cwd=ROOT, env=self.verification_environment(hosted=hosted), expected=0
                )
                planned = [line.strip() for line in result.stdout.splitlines() if line.startswith("  ")]
                self.assertIn("./Scripts/test-scripts.sh --paths Scripts/build.sh", planned)
                if not hosted:
                    self.assertIn("./Scripts/test-scripts.sh --syntax-only --paths Scripts/build.sh", planned)
                self.assertFalse(any("--skip-docs" in command for command in planned))
                # Hosted scripts own docs; local syntax checks need one separate docs check.
                self.assertEqual([command for command in planned if command.startswith('python3 ./Scripts/check-docs.py')],
                                 [] if hosted else ['python3 ./Scripts/check-docs.py --paths Scripts/build.sh'])

    def test_final_handoff_preview_matches_execution_scope_without_running_docs(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scripts = root / "Scripts"
            shutil.copytree(ROOT / "Scripts", scripts)
            captured = root / "docs-args.json"
            (scripts / "check-docs.py").write_text(
                'import json, pathlib, sys\n'
                'pathlib.Path("docs-args.json").write_text(json.dumps(sys.argv[1:]))\n'
                'raise SystemExit(91)\n'
            )
            for flags in (["--final"], ["--final", "--keep-plan"]):
                with self.subTest(flags=flags):
                    args = [*flags, "--paths", "Scripts/build.sh", "Docs/Plans/Pending work.md"]
                    preview = run_captured([str(scripts / "handoff.sh"), "--dry-run", *args], expected=0)
                    self.assertFalse(captured.exists())
                    command = next(line.strip() for line in preview.stdout.splitlines()
                                   if "python3 ./Scripts/check-docs.py" in line)
                    run_captured([str(scripts / "handoff.sh"), *args], expected=91)
                    expected = [*flags, "--paths", "Docs/Plans/Pending work.md", "Scripts/build.sh"]
                    self.assertEqual(json.loads(captured.read_text()), expected)
                    self.assertEqual(shlex.split(command)[2:], expected)
                    captured.unlink()


    def test_documentation_failures_retain_complete_bounded_report(self) -> None:
        from internal.doc_diagnostics import group_failures, report_failures, render
        failures = [f"Docs/File{i}.md:3: missing link target ../Missing.md" for i in range(100)]
        failures += [f"Other{i}.md: distinct issue {i}" for i in range(25)]
        self.assertEqual(len(group_failures(failures)), 26)
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict("os.environ", {"RESULTS_DIR": directory}), contextlib.redirect_stderr(io.StringIO()) as output:
                report_failures("Failed", failures)
            self.assertLess(len(output.getvalue()), 12000)
            self.assertIn("98 additional locations", output.getvalue())
            self.assertIn("Omitted 6 groups", output.getvalue())
            reports = list(Path(directory).glob("*.json"))
            self.assertEqual(len(reports), 1)
            self.assertEqual(json.loads(reports[0].read_text())["failures"], failures)
            with contextlib.redirect_stderr(io.StringIO()) as expanded:
                self.assertEqual(render(group_failures(failures), offset=20, full=True), 26)
            self.assertIn("distinct issue 24", expanded.getvalue())
