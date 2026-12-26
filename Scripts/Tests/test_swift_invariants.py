from __future__ import annotations

import subprocess
import tempfile
from script_test_support import ROOT, ScriptRegressionTestCase, run_captured


class SwiftInvariantsTests(ScriptRegressionTestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = self.make_repo_fixture(temporary.name, (
            "Scripts/check-agent-invariants.sh", "Scripts/check-exclusivity-footguns.sh",
            "Scripts/build-inputs.env", "Scripts/tool-versions.env",
        ))
        (self.root / ".tools").symlink_to(ROOT / ".tools", target_is_directory=True)
        for package in (ROOT / "Packages").iterdir():
            if package.is_dir() and not package.name.startswith('.'):
                (self.root / "Packages" / package.name / "Sources" / package.name).mkdir(parents=True)
                (self.root / "Packages" / package.name / "Tests").mkdir()
        (self.root / "Trinket/App").mkdir(parents=True)
        (self.root / "Trinket/Features/Play").mkdir(parents=True)
        (self.root / "TrinketUITests").mkdir()
        (self.root / "Trinket/App/TrinketApp.swift").write_text("import SwiftUI\n")
        (self.root / "Trinket/Features/Play/PlayBrowsingStack.swift").write_text("import SwiftUI\nstruct PlayBrowsingStack {}\n")

    def test_comment_rationale_preserves_suppression_and_concurrency_checks(self) -> None:
        root = self.root
        fixture = root / "Trinket/Probe.swift"
        cases = (
            ("// Preserve ordering across suspension.\n/* The callback owns its lifetime. */\nstruct Probe {}\n", None),
            ("// swiftlint:disable type_body_length\nstruct Probe {}\n", "swiftlint:disable must include"),
            ("// swiftlint:disable type_body_length - cohesive fixture\nstruct Probe {}\n", None),
            ("final class Probe: @unchecked Sendable {}\n", "needs a nearby Concurrency-Safety"),
            ("// Concurrency-Safety: immutable fields never change after initialization\n"
             "final class Probe: @unchecked Sendable {}\n", None),
        )
        for source, failure in cases:
            with self.subTest(source=source):
                fixture.write_text(source)
                result = run_captured([str(root / "Scripts/check-agent-invariants.sh")], cwd=root)
                self.assertEqual(result.returncode, 1 if failure else 0, result.stdout + result.stderr)
                if failure:
                    self.assertIn(failure, result.stderr)

    def test_agent_invariants_reject_unseeded_entropy_sleep_try_and_pin_release(self) -> None:
        root = self.root
        engine_probe = root / "Packages/BattleEngine/Sources/BattleEngine/Probe.swift"
        sleep_probe = root / "Packages/BattleEngine/Tests/ProbeTests.swift"
        persistence_probe = root / "Packages/TrinketPersistence/Sources/TrinketPersistence/Probe.swift"
        app_main = root / "Trinket/App/TrinketApp.swift"

        def run_checker() -> subprocess.CompletedProcess[str]:
            return run_captured([str(root / "Scripts/check-agent-invariants.sh")], cwd=root)

        clean = (
            (engine_probe, "struct Probe {}\n"),
            (sleep_probe, "import Testing\nstruct ProbeTests {}\n"),
            (persistence_probe, "struct Probe {}\n"),
            (app_main, "import SwiftUI\nstruct TrinketApp {}\n"),
            (root / "Trinket/Features/Play/PlayBrowsingStack.swift", "import SwiftUI\nstruct PlayBrowsingStack {}\n"),
        )
        cases = (
            ("unseeded Date",
             ((engine_probe, "struct Probe { let now = Date() }\n"),), "unseeded Date()/UUID()"),
            ("allowed Date",
             ((engine_probe, "// EntropyCheck: allow - deterministic fixture\nstruct Probe { let now = Date() }\n"),), None),
            ("unseeded random",
             ((engine_probe, "struct Probe { let roll = Int.random(in: 1...6) }\n"),), "unseeded .random("),
            ("injected random",
             ((engine_probe, "struct Probe { let roll = rng.random(in: 1...6, using: &generator) }\n"),), None),
            ("blocking Task.sleep",
             ((sleep_probe, "import Testing\nstruct ProbeTests { func run() async { try? await Task.sleep(nanoseconds: 1_000) } }\n"),), "Task.sleep"),
            ("millisecond Task.sleep",
             ((sleep_probe, "import Testing\nstruct ProbeTests { func run() async { try? await Task.sleep(.milliseconds(10)) } }\n"),), None),
            ("silent persistence try",
             ((persistence_probe, "struct Probe { func load() { try? store.load() } }\n"),), "try? on persistence"),
            ("allowed persistence try",
             ((persistence_probe, "// PersistenceCheck: allow - best-effort cache warm\nstruct Probe { func load() { try? store.load() } }\n"),), None),
            ("released artwork pins",
             ((app_main, "import SwiftUI\nstruct TrinketApp { func reset() { view.releasePins() } }\n"),), "do not release launch artwork pins"),
            ("authored alert",
             ((app_main, "import SwiftUI\nstruct Probe { var body: some View { Text(\"x\").alert(\"A\", isPresented: $show) {} } }\n"),), "no authored alerts or confirmation dialogs"),
            ("allowed alert",
             ((app_main, "import SwiftUI\nstruct Probe { var body: some View {\n// FailurePresentationCheck: allow - Reset Game Progress\nText(\"x\").alert(\"A\", isPresented: $show) {} } }\n"),), None),
            ("misnamed PlayerSaveStore env",
             ((app_main, "import SwiftUI\nstruct Probe { @Environment(PlayerSaveStore.self) private var appState }\n"),), "name @Environment(PlayerSaveStore.self) bindings playerSave"),
            ("properly named PlayerSaveStore env",
             ((app_main, "import SwiftUI\nstruct Probe { @Environment(PlayerSaveStore.self) private var playerSave }\n"),), None),
            ("PlayBrowsingStack BattleSession leak",
             ((root / "Trinket/Features/Play/PlayBrowsingStack.swift", "import SwiftUI\nstruct PlayBrowsingStack { @Environment(BattleSession.self) private var battle }\n"),), "PlayBrowsingStack must not observe BattleSession"),
        )
        for label, overwrites, failure in cases:
            with self.subTest(label=label):
                for path, source in clean:
                    path.write_text(source)
                for path, source in overwrites:
                    path.write_text(source)
                result = run_checker()
                self.assertEqual(result.returncode, 1 if failure else 0, result.stdout + result.stderr)
                if failure:
                    self.assertIn(failure, result.stderr)


    def test_package_husks_exclude_hidden_build_state_but_reject_folded_packages(self) -> None:
        packages = self.root / 'Packages'
        # SwiftPM caches are legitimate ignored state, not a former package tenant.
        (packages / '.build').mkdir(exist_ok=True)
        result = run_captured([str(self.root / 'Scripts/check-agent-invariants.sh')], cwd=self.root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

        (packages / 'FoldedPackage/.build').mkdir(parents=True)
        result = run_captured([str(self.root / 'Scripts/check-agent-invariants.sh')], cwd=self.root)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn('Packages/FoldedPackage/: package husk', result.stderr)
        self.assertNotIn('Packages/.build/: package husk', result.stderr)

    def test_exclusivity_footguns_reject_self_inout_and_honor_allow(self) -> None:
        root = self.root
        fixture = root / "Trinket/Probe.swift"
        cases = (
            ("explicit self inout",
             "struct Holder {\n  var count = 0\n  func bump() {\n    take(&self.count)\n  }\n}\n",
             "&self.count"),
            ("allowed self inout",
             "struct Holder {\n  var count = 0\n  func bump() {\n    // ExclusivityCheck: allow - copied to a local before the call\n    take(&self.count)\n  }\n}\n",
             None),
            ("stored into without local",
             "struct Runner {\n  var stored = 0\n  func run() {\n    apply(into: &stored)\n  }\n}\n",
             "into: &stored"),
            ("into with function-local var",
             "struct Runner {\n  func run() {\n    var stored = 0\n    apply(into: &stored)\n  }\n}\n",
             None),
        )
        for label, source, failure in cases:
            with self.subTest(label=label):
                fixture.write_text(source)
                result = run_captured([str(root / "Scripts/check-exclusivity-footguns.sh")], cwd=root)
                self.assertEqual(result.returncode, 1 if failure else 0, result.stdout + result.stderr)
                if failure:
                    self.assertIn(failure, result.stderr)
