#!/usr/bin/env python3
from __future__ import annotations

import ast
import base64
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from script_test_support import ROOT, load_script


class CIPathFilterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.filter = load_script("ci_path_filter", "ci-path-filter.py")

    def test_staged_matrices_conserve_every_selected_package_without_overlap(self) -> None:
        packages = sorted(self.filter.all_packages())
        for mask in range(1 << len(packages)):
            selected = {package for index, package in enumerate(packages) if mask & (1 << index)}
            with patch.dict(os.environ, {'GITHUB_OUTPUT': ''}), patch('sys.stdout', new=io.StringIO()) as output:
                self.filter.write_output(True, False, False, packages=selected)
            fields = dict(line.split('=', 1) for line in output.getvalue().splitlines())
            stages = json.loads(fields['unit-stages'])
            self.assertEqual(len(stages['logic']['matrix']['include']), 1)
            if stages['logic']['enabled']:
                row = stages['logic']['matrix']['include'][0]
                self.assertEqual(row['name'], 'Logic')
                self.assertEqual(set(row['packages'].split()), selected & {'BattleEngine', 'TrinketCore', 'TrinketContent'})
            if selected == self.filter.all_packages():
                rows = stages['remaining']['matrix']['include']
                self.assertEqual(len(rows), 1)
                self.assertEqual({row['name']: row['packages'].split() for row in rows},
                                 {k: v for k, v in self.filter.VERIFIED_SHARDS.items() if k != 'Logic'})
            admitted = []
            for stage in stages.values():
                # Disabled stages retain only an inert GitHub matrix placeholder.
                if stage['enabled']:
                    admitted += [package for row in stage['matrix']['include'] for package in row['packages'].split()]
            self.assertEqual(set(admitted), selected)
            self.assertEqual(len(admitted), len(selected))

    def test_only_portable_python_tests_can_skip_the_mac_gate(self):
        environment = {'BEFORE': 'before', 'SHA': 'after', 'GITHUB_REPOSITORY': 'fixture/repo', 'GH_TOKEN': 'fixture'}
        tests = ['Scripts/Tests/test_ci_effort.py', 'Scripts/Tests/test_ci_path_filter.py']
        for extra in ([], ['Scripts/Tests/test_evidence_compaction.py'], ['Scripts/script_test_selection.py'], ['project.yml']):
            with patch.dict(os.environ, environment, clear=True), \
                 patch.object(self.filter, 'compare_filenames', return_value=tests + extra), \
                 patch.object(self.filter, 'dependency_graph', return_value={}), \
                 patch('sys.stdout', new=io.StringIO()) as output:
                self.filter.main()
            self.assertIn('linux-only=' + ('false' if extra else 'true'), output.getvalue())

    def test_portable_transfer_rejects_mixed_or_unknown_inputs(self):
        path = 'Packages/TrinketCore/Tests/TrinketCoreTests/EnemyPowerCurveTests.swift'
        self.assertTrue(self.filter.portable_tests_only([path, 'Docs/README.md']))
        for other in ('Packages/TrinketCore/Sources/TrinketCore/EnemyPowerCurve.swift',
                      path.replace('EnemyPowerCurve', 'LocalizedGameText'), 'Scripts/test.sh'):
            self.assertFalse(self.filter.portable_tests_only([path, other]))

    def test_portable_transfer_requires_reviewed_inputs_and_enables_linux_gate(self):
        environment = {'BEFORE': 'before', 'SHA': 'after', 'GITHUB_REPOSITORY': 'fixture/repo', 'GH_TOKEN': 'fixture'}
        paths = ['Packages/TrinketCore/Tests/TrinketCoreTests/EnemyPowerCurveTests.swift']
        owners = self.filter.all_packages()
        for graph in ({name: set() for name in owners}, {}):
            with patch.dict(os.environ, environment, clear=True), \
                 patch.object(self.filter, 'compare_filenames', return_value=paths), \
                 patch.object(self.filter, 'dependency_graph', return_value=graph), \
                 patch('sys.stdout', new=io.StringIO()) as output:
                self.filter.main()
            fields = dict(line.split('=', 1) for line in output.getvalue().splitlines() if '=' in line)
            self.assertEqual(fields['portable-core'], 'true')
            self.assertEqual(fields['code'], 'true')
            self.assertEqual(fields['units'], 'false' if graph else 'true')

    def test_shards_cannot_omit_or_duplicate_a_configured_package(self) -> None:
        for shards in ({"Engine": ["BattleEngine"]},
                       {**self.filter.SHARDS, "Duplicate": ["BattleEngine"]}):
            with self.subTest(shards=shards), patch.object(self.filter, 'SHARDS', shards):
                with self.assertRaisesRegex(ValueError, "exactly once"):
                    self.filter.package_matrix(self.filter.all_packages())

    def test_matching_dialects_preserve_component_and_recursive_boundaries(self) -> None:
        from internal.path_matching import glob_match, matches
        cases = [
            ('Scripts/build.sh', 'Scripts/*.sh', True, True),
            ('Scripts/lib/build.sh', 'Scripts/*.sh', True, False),
            ('Scripts/lib/build.sh', 'Scripts/**/*.sh', True, True),
            ('Scripts/build.sh', 'Scripts/**/*.sh', False, True),
            ('Scripts/lib/build.sh', 'Scripts/**', True, True),
            ('Scripts', 'Scripts/**', False, False),
        ]
        for path, pattern, local, hosted in cases:
            with self.subTest(path=path, pattern=pattern):
                self.assertEqual(matches(path, pattern), local)
                self.assertEqual(glob_match(path, pattern), hosted)

    def test_compare_includes_rename_source_and_fails_closed_at_file_limit(self) -> None:
        cases = [
            ({"status": "ahead", "files": [{"filename": "Docs/archived.swift", "previous_filename": "Trinket/App.swift"}]},
             ["Docs/archived.swift", "Trinket/App.swift"]),
            ({"status": "ahead", "files": [{"filename": f"Docs/{index}.md"} for index in range(299)]},
             [f"Docs/{index}.md" for index in range(299)]),
            ({"status": "ahead", "files": [{"filename": f"Docs/{index}.md"} for index in range(300)]}, None),
            ({"status": "identical", "files": []}, []),
            ({"status": "ahead", "files": []}, []),
            # Rewritten history can remove product changes while the merge-base
            # comparison contains only docs (or no files). Never narrow CI then.
            ({"status": "behind", "files": []}, None),
            ({"status": "diverged", "files": [{"filename": "Docs/README.md"}]}, None),
            ({"status": "unknown", "files": []}, None),
            ({"files": []}, None),
            ({}, None),
            ([], None),
            ({"status": "ahead", "files": [None]}, None),
            ({"status": "ahead", "files": [{"filename": "Docs/a.md", "status": "renamed"}]}, None),
            ({"status": "ahead", "files": [{"filename": "Docs/a.md", "previous_filename": 1}]}, None),
            ({"status": "ahead", "files": [], "truncated": True}, None),
        ]
        for payload, expected in cases:
            with self.subTest(payload=payload), patch.object(self.filter.urllib.request, "urlopen") as request:
                request.return_value = io.StringIO(json.dumps(payload))
                self.assertEqual(self.filter.compare_filenames("owner/repo", "before", "after", "token"), expected)
                request.assert_called_once()

    def test_package_selection_preserves_consumers_and_full_fallback(self):
        self.assertEqual(self.filter.all_packages(),
                         {path.parent.name for path in (ROOT / 'Packages').glob('*/Package.swift')})
        graph = {
            'TrinketCore': set(), 'TrinketContent': {'TrinketCore'},
            'BattleEngine': {'TrinketCore', 'TrinketContent'},
            'TrinketPersistence': {'TrinketCore', 'TrinketContent'},
            'TrinketDesignSystem': {'TrinketCore'},
            'TrinketFeatureSupport': {'TrinketCore', 'TrinketDesignSystem', 'BattleEngine'},
            'TrinketBattleFeature': {'TrinketFeatureSupport', 'BattleEngine'},
            'TrinketAppState': {'TrinketPersistence', 'TrinketBattleFeature'},
        }
        def select(paths, dependencies):
            return self.filter.affected_packages(paths, lambda: dependencies)
        self.assertEqual(select(['Trinket/App/TrinketApp.swift'], graph), set())
        self.assertEqual(select(['Trinket/App/TrinketApp.swift', 'Packages/TrinketPersistence/Sources/Store.swift'],
                                graph), {'TrinketPersistence', 'TrinketAppState'})
        self.assertEqual(select(['TrinketUITests/Example.swift'], graph), set())
        self.assertEqual(select(['Packages/TrinketPersistence/Sources/Store.swift'], graph),
                         {'TrinketPersistence', 'TrinketAppState'})
        self.assertEqual(select(['Packages/TrinketCore/Sources/Card.swift'], graph), self.filter.all_packages())
        self.assertEqual(select(['Packages/TrinketCore/Tests/TrinketCoreTests/RulesTests.swift'], graph), {'TrinketCore'})
        self.assertEqual(select([
            'Packages/TrinketCore/Tests/TrinketCoreTests/RulesTests.swift',
            'Packages/TrinketPersistence/Sources/Store.swift',
        ], graph), {'TrinketCore', 'TrinketPersistence', 'TrinketAppState'})
        self.assertEqual(select(['Packages/TrinketContent/Sources/TrinketContentTestSupport/Fixture.swift'], graph),
                         self.filter.all_packages() - {'TrinketCore', 'TrinketDesignSystem'})
        for path in ('Scripts/test.sh', 'Scripts/setup-ci-xcode.py', 'Scripts/config/ci-xcode.json',
                     'Scripts/internal/ci_capabilities.py', 'Scripts/ci-test-capability.py',
                     'Packages/Unknown/Sources/Rule.swift', 'Packages/BattleEngine/Package.swift'):
            self.assertEqual(select([path], graph), self.filter.all_packages())
        self.assertEqual(select(['Packages/TrinketPersistence/Sources/Store.swift'], {}), self.filter.all_packages())

    def test_unreadable_dependency_manifests_select_the_full_portfolio(self) -> None:
        environment = {'BEFORE': 'before', 'SHA': 'after', 'GITHUB_REPOSITORY': 'fixture/repo', 'GH_TOKEN': 'fixture'}
        for path in ('Packages/TrinketPersistence/Sources/Store.swift',
                     'Packages/TrinketPersistence/Tests/TrinketPersistenceTests/StoreTests.swift'):
            for content in (None, ''):
                with self.subTest(path=path, content=content), patch.dict(os.environ, environment, clear=True), \
                     patch.object(self.filter, 'compare_filenames', return_value=[path]), \
                     patch.object(self.filter, 'github_json', return_value={'content': content}), \
                     patch.object(self.filter, 'write_output') as output, patch('sys.stdout', new=io.StringIO()):
                    self.filter.main()
                self.assertEqual(output.call_args.args[-1], self.filter.all_packages())

    def test_narrow_selection_requires_every_manifest_to_match_its_reviewed_bytes(self):
        manifests = {name: (ROOT / 'Packages' / name / 'Package.swift').read_bytes()
                     for name in self.filter.all_packages()}
        reviewed = all(self.filter.hashlib.sha256(data).hexdigest() == self.filter.REVIEWED_MANIFESTS.get(name)
                       for name, data in manifests.items())
        mutation = b'''import PackageDescription
let library = Target.target(name: "TrinketCore")
library.path = ["Tests", "Shared"].joined(separator: "/")
let package = Package(name: "TrinketCore",
    products: [.library(name: "TrinketCore", targets: ["TrinketCore"])],
    targets: [library, .testTarget(name: "TrinketCoreTests", dependencies: ["TrinketCore"])])
'''
        environment = {'BEFORE': 'before', 'SHA': 'after', 'GITHUB_REPOSITORY': 'fixture/repo', 'GH_TOKEN': 'fixture'}
        for changed in (None, 'TrinketCore', 'TrinketDesignSystem'):
            def fetch(url, token):
                name = url.split('/contents/Packages/')[1].split('/')[0]
                data = manifests[name]
                if name == changed:
                    data = mutation if name == 'TrinketCore' else data + b'\n// Unreviewed revision\n'
                return {'content': base64.encodebytes(data).decode()}
            with self.subTest(changed=changed), patch.dict(os.environ, environment, clear=True), \
                 patch.object(self.filter, 'compare_filenames', return_value=['Packages/TrinketCore/Tests/Shared/Rule.swift']), \
                 patch.object(self.filter, 'github_json', side_effect=fetch), \
                 patch.object(self.filter, 'write_output') as output, patch('sys.stdout', new=io.StringIO()):
                self.filter.main()
            expected = {'TrinketCore'} if reviewed and changed is None else self.filter.all_packages()
            self.assertEqual(output.call_args.args[-1], expected)

    def test_asset_globs_match_prepare_scripts(self) -> None:
        match = self.filter.is_asset_path
        self.assertTrue(match("ArtManifest/curated-assets.tsv"))
        self.assertTrue(match("ArtManifest/app-icon.tsv"))
        self.assertTrue(match("AssetSources/Art/selected.png"))
        for path in ('Trinket/Media/SFX/sfx_hit.m4a', 'Trinket/Assets.xcassets/hero_knight_card.imageset/Contents.json',
                     'Trinket/AppIcon.icon/icon.json',
                     'Packages/TrinketContent/Sources/TrinketContent/Generated/SFXCatalog.generated.swift'):
            with self.subTest(path=path):
                self.assertTrue(match(path))
        prepare_scripts = sorted((ROOT / "Scripts").glob("prepare-*.sh"))
        self.assertGreater(len(prepare_scripts), 0)
        for script in prepare_scripts:
            with self.subTest(script=script.name):
                self.assertTrue(match(str(script.relative_to(ROOT))))
        self.assertTrue(match("Scripts/prepare-app-icon.sh"))
        self.assertFalse(match("Scripts/lint-analyze.sh"))
        self.assertFalse(match("Trinket/App/TrinketApp.swift"))

    def test_generation_helpers_route_local_and_ci_verification(self) -> None:
        cases = (("internal/content/content_codegen_modifiers.py", False), ("internal/content/content_codegen_triggers.py", False),
                 ("internal/content/trigger_families/index.json", False), ("prepare-assets.sh", True),
                 ("prepare-media.py", True), ("config/full-only-art-kinds.txt", True))
        for name, assets in cases:
            with self.subTest(path=name):
                path = "Scripts/" + name
                self.assertEqual(self.filter.classify([path]), (True, assets, True))
                output = subprocess.check_output(
                    [str(ROOT / "Scripts/handoff.sh"), "--dry-run", "--paths", path], cwd=ROOT, text=True,
                    env={key: value for key, value in os.environ.items()
                         if key not in {'CI', 'GITHUB_ACTIONS', 'TRINKET_ALLOW_HEAVY_LOCAL'}},
                )
                planned = [line.strip() for line in output.splitlines() if line.startswith("  ")]
                self.assertIn("./Scripts/generate.sh", planned)
                self.assertIn("./Scripts/assert-generated-output.sh --idempotent", planned)
                if assets:
                    self.assertIn("./Scripts/ci-assets-gate.sh", planned)

    def test_build_contract_inputs_and_documentation(self) -> None:
        cases = {
            "Trinket/App/TrinketApp.swift": (True, False, False),
            "Packages/BattleEngine/Sources/BattleEngine/Foo.swift": (True, False, False),
            "project.yml": (True, False, False),
            "Smoke.xctestplan": (True, False, False),
            "Scripts/generate.sh": (True, False, True),
            "Scripts/setup-ci-xcode.py": (True, False, True),
            "Scripts/config/ci-xcode.json": (True, False, True),
            "Scripts/ensure-simulator.sh": (True, False, True),
            "Scripts/stage-ci-test-artifact.sh": (True, False, True),
            "Scripts/release-notes-user.py": (False, False, True),
            "CHANGELOG.md": (False, False, False),
            ".swiftlint.yml": (False, False, True),
            "Scripts/prepare-assets.sh": (True, True, True),
            "Scripts/lint-analyze.sh": (False, False, True),
            "Scripts/build-for-testing.sh": (True, False, True),
            "StoreKit/Trinket.storekit": (True, False, False),
            "Scripts/tool-versions.env": (True, False, True),
            "Scripts/build-inputs.env": (True, False, True),
            "Scripts/xcode-runner.sh": (True, False, True),
            "Scripts/build-metadata.py": (True, False, True),
            "Scripts/restore-ci-test-products.sh": (True, False, True),
            ".github/actions/restore-and-build/action.yml": (True, False, True),
            ".github/actions/test-job/action.yml": (True, False, True),
            ".github/actions/setup-trinket/action.yml": (True, False, True),
            ".github/workflows/ci.yml": (True, False, True),
            "Packages/TrinketCore/Package.swift": (True, False, False),
            "Packages/TrinketCore/README.md": (False, False, False),
            "ArtManifest/README.md": (False, False, False),
            "Docs/Platform/Verification.md": (False, False, False),
            "Scripts/README.md": (False, False, False),
        }
        for path, expected in cases.items():
            with self.subTest(path=path):
                self.assertEqual(self.filter.classify([path]), expected)

    def test_git_hook_changes_select_the_script_gate(self) -> None:
        for hook in ("pre-commit", "pre-push", "commit-msg"):
            with self.subTest(hook=hook):
                self.assertEqual(self.filter.classify([f".githooks/{hook}"]), (hook == "pre-commit", False, True))

    def test_smoke_path_classification(self) -> None:
        smoke_cases = {
            "Trinket/App/TrinketApp.swift": True,
            "TrinketUITests/Smoke/SmokePlayTests.swift": True,
            "TrinketUITests/Support/TrinketUITestCase.swift": True,
            "TrinketUITests/Unknown/FutureUITests.swift": True,
            "TrinketUITests/Performance/BattlePerformanceUITests.swift": False,
            "TrinketUITests/Profiles/CriticalAccessibilityUITests.swift": False,
            "TrinketUITests/Soak/RepeatedPlayUITests.swift": False,
            "Packages/TrinketBattleFeature/Sources/TrinketBattleFeature/BattleView.swift": True,
            "Packages/TrinketFeatureSupport/Sources/TrinketFeatureSupport/Shine.swift": True,
            "Packages/TrinketDesignSystem/Sources/TrinketDesignSystem/Colors.swift": True,
            "StoreKit/Trinket.storekit": True,
            "Smoke.xctestplan": True,
            "Scripts/test.sh": True,
            "Scripts/setup-ci-xcode.py": True,
            "Scripts/internal/ci_capabilities.py": True,
            "Scripts/ci-test-capability.py": True,
            "Scripts/config/ci-xcode.json": True,
            "Scripts/build-freshness.sh": True,
            "Scripts/build-metadata.py": True,
            "Scripts/build-inputs.env": True,
            "Scripts/stage-ci-test-artifact.sh": True,
            "Scripts/prune-derived-data-cache.sh": True,
            ".github/actions/build-cache-key/action.yml": True,
            "Packages/BattleEngine/Sources/BattleEngine/Combatant.swift": False,
            "Packages/TrinketCore/Sources/TrinketCore/Effect.swift": False,
            "Packages/TrinketPersistence/Sources/TrinketPersistence/Save.swift": False,
            "ContentManifest/README.md": False,
            "Docs/Platform/Verification.md": False,
        }
        for path, expected in smoke_cases.items():
            with self.subTest(path=path):
                self.assertEqual(self.filter.is_smoke_path(path), expected)
        self.assertTrue(self.filter.needs_smoke(["Trinket/App/App.swift", "Packages/BattleEngine/Foo.swift"]))
        self.assertFalse(self.filter.needs_smoke(["Packages/BattleEngine/Foo.swift", "Packages/TrinketCore/Bar.swift"]))

    def test_changes_yml_has_no_full_checkout(self) -> None:
        text = (ROOT / ".github" / "workflows" / "changes.yml").read_text(encoding="utf-8")
        self.assertIn("ci-path-filter.py", text)
        self.assertIn("outputs.infra", text)
        self.assertNotIn("actions/checkout@", text)
        self.assertNotIn("dorny/paths-filter@", text)

    def test_tests_yml_sparse_checkout_asserts_root_build_inputs(self) -> None:
        checkout = (
            ROOT / ".github" / "actions" / "checkout-trinket" / "action.yml"
        ).read_text(encoding="utf-8")
        self.assertIn("sparse-checkout-cone-mode: true", checkout)
        self.assertIn("test -f project.yml", checkout)
        self.assertIn("test -f Smoke.xctestplan", checkout)
        self.assertIn("test -f FullUI.xctestplan", checkout)
        self.assertIn("test -f BattlePerformance.xctestplan", checkout)
        self.assertNotIn("checkout-ci", checkout)
        workflow = (ROOT / ".github" / "workflows" / "tests.yml").read_text(
            encoding="utf-8"
        )
        sparse_blocks = re.findall(r"sparse-checkout: \|\n((?:            \S.*\n)+)", workflow)
        self.assertGreater(len(sparse_blocks), 0)
        for block in sparse_blocks:
            roots = block.split()
            self.assertTrue({"Scripts", "Packages", "Trinket", "StoreKit", ".github"}.issubset(roots))
            self.assertNotIn("Raw Assets", block)
        self.assertNotIn("checkout-ci", workflow)

    def test_minimal_ci_layout_uses_shared_parser_without_checkout(self) -> None:
        from internal.cli import read_env_arrays

        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(ROOT / "Scripts" / "ci-path-filter.py", Path(tmp) / "ci-path-filter.py")
            shutil.copy(ROOT / "Scripts" / "build-inputs.env", Path(tmp) / "build-inputs.env")
            internal = Path(tmp) / "internal"
            internal.mkdir()
            for helper in ("cli.py", "path_matching.py", "source_ownership.py"):
                shutil.copy(ROOT / "Scripts/internal" / helper, internal / helper)
            child = (
                "import importlib.util, sys;"
                "spec = importlib.util.spec_from_file_location('ci_standalone', 'ci-path-filter.py');"
                "mod = importlib.util.module_from_spec(spec);"
                "sys.modules['ci_standalone'] = mod;"
                "spec.loader.exec_module(mod);"
                "print(repr(mod.generation_inputs()))"
            )
            output = subprocess.check_output(
                [sys.executable, "-c", child],
                cwd=tmp,
                env={"PATH": "/usr/bin:/bin", "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")}
                if os.name == "nt"
                else {"PATH": "/usr/bin:/bin"},
                text=True,
            )
            standalone = ast.literal_eval(output.strip())
            names = [
                "TRINKET_CONTENT_GENERATION_INPUTS",
                "TRINKET_ASSET_GENERATION_INPUTS",
                "TRINKET_PROJECT_GENERATION_INPUTS",
            ]
            parsed = read_env_arrays(ROOT / "Scripts" / "build-inputs.env", names)
            self.assertEqual(
                standalone,
                (
                    parsed[names[0]],
                    parsed[names[1]],
                    parsed[names[2]],
                ),
            )


if __name__ == "__main__":
    unittest.main()
