#!/usr/bin/env python3
"""Behavioral contracts for the pinned formatter, linter, and portable policies."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from script_test_support import ROOT, ScriptRegressionTestCase, load_script, run_captured
from internal.cli import pinned_tool_path


class SwiftStylePolicyTests(ScriptRegressionTestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.policy = load_script("swift_policy", "internal/swift_policy.py")
        cls.formatter = shutil.which('swiftformat', path=pinned_tool_path(ROOT))
        cls.policy.formatter_tokens("let value = 1\n", ROOT)

    def scan(self, source: str, check: str = "api-bans", path: str = "Trinket/Probe.swift"):
        tokens = self.policy.formatter_tokens(source, ROOT)
        return self.policy.violations(check, tokens, Path(path))

    def test_api_bans_distinguish_prose_from_code_and_keep_source_lines(self) -> None:
        source = '''// ObservableObject @Published NavigationView
/// @StateObject NavigationView
/* NavigationView /* ObservableObject */ @ObservedObject */
let ordinary = "NavigationView and @EnvironmentObject"
let raw = #"NavigationView \\(ObservableObject)"#
let multiline = """
NavigationView
@StateObject
"""
let interpolated = "result: \\(NavigationView { Text("probe") })"
let rawInterpolated = #"result: \\#(NavigationView { Text("probe") })"#
class Model: ObservableObject {
    @Published var count = 0
}
@StateObject var model = Model()
@ObservedObject var observed = Model()
@EnvironmentObject var environment: Model
let namesake = NavigationViewModel()
let escaped = `NavigationView` { Text("probe") }
'''
        self.assertEqual(
            self.scan(source),
            [(10, self.policy.API_BANS["NavigationView"]),
             (11, self.policy.API_BANS["NavigationView"]),
             (12, self.policy.API_BANS["ObservableObject"]),
             (13, self.policy.API_BANS["@Published"]),
             (15, self.policy.API_BANS["@StateObject"]),
             (16, self.policy.API_BANS["@ObservedObject"]),
             (17, self.policy.API_BANS["@EnvironmentObject"]),
             (19, self.policy.API_BANS["NavigationView"])],
        )

    def test_api_bans_enforce_tab_modifiers_and_two_parameter_on_change(self) -> None:
        source = '''struct Probe: View {
    var tabItem = 1
    var body: some View {
        Text("ok")
            .tabItem { Label("Play", systemImage: "play") }
            .tabBarMinimizeBehavior(.onScrollDown)
            .onChange(of: tabItem, perform: handle)
            .onChange(of: tabItem) { newValue in handle(newValue) }
            .onChange(of: tabItem) { _, newValue in handle(newValue) }
            .onChange(of: tabItem) { handle(0) }
    }
}
'''
        self.assertEqual(
            self.scan(source),
            [(5, self.policy.MODIFIER_BANS["tabItem"]),
             (6, self.policy.MODIFIER_BANS["tabBarMinimizeBehavior"]),
             (7, self.policy.ON_CHANGE_SINGLE_PARAM_MESSAGE),
             (8, self.policy.ON_CHANGE_SINGLE_PARAM_MESSAGE)],
        )

    def test_xctest_policy_stays_scoped_to_package_tests(self) -> None:
        source = '''// import XCTest; XCTAssertTrue is discussed here.
let sample = "XCTFail"
import XCTest
class Probe: XCTestCase {
    func testProbe() { XCTAssertEqual(1, 1) }
}
'''
        self.assertEqual(self.scan(source, path="TrinketUITests/Probe.swift"), [])
        self.assertEqual(self.scan(source, path="Packages/Probe/Sources/Probe.swift"), [])
        self.assertEqual(
            self.scan(source, path="Packages/Probe/Tests/ProbeTests/Probe.swift"),
            [(line, self.policy.XCTEST_MESSAGE) for line in (3, 4, 5)],
        )
        self.assertEqual(
            self.scan(source, path="Packages/Probe/Tests/Generated/Probe.swift"),
            [(line, self.policy.XCTEST_MESSAGE) for line in (3, 4, 5)],
        )

    def test_disable_reasons_belong_to_the_actual_directive(self) -> None:
        cases = (
            ("// swiftlint:disable:next force_try\nlet value = try! load()\n", [1]),
            ("// swiftlint:disable:next force_try - \nlet value = try! load()\n", [1]),
            ("let note = \" - explanation\" // swiftlint:disable:this force_try\n", [1]),
            ("// swiftlint:disable force_try -\t  \n// rationale on another line\n", [1]),
            ("// swiftlint:disable force_try - fixture owns the invariant", []),
            ("let value = try! load() // swiftlint:disable:this force_try - fixture\n", []),
            ("// swiftlint:disable:previous force_try - fixture\n", []),
            ("let sample = \"// swiftlint:disable force_try\"\n", []),
            ("/// swiftlint:disable force_try\n", []),
            ("/* // swiftlint:disable force_try */\n", []),
            ("// This describes swiftlint:disable force_try.\n", []),
            ("// swiftlint:disable force_try", [1]),
        )
        for source, lines in cases:
            with self.subTest(source=source):
                self.assertEqual(
                    self.scan(source, "swiftlint-reasons"),
                    [(line, self.policy.REASON_MESSAGE) for line in lines],
                )

    def test_api_entrypoint_enforces_tokens_exclusions_and_diagnostics(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = self.make_repo_fixture(directory, ("Scripts/check-api-bans.sh", "Scripts/tool-versions.env"))
            (root / ".tools").symlink_to(ROOT / ".tools", target_is_directory=True)
            for name in ("Trinket", "TrinketUITests", "Packages/Probe/Sources/Generated", "Packages/Probe/Tests"):
                (root / name).mkdir(parents=True)
            (root / "Packages/Probe/Sources/Generated/Probe.swift").write_text("let probe = NavigationView {}\n")
            (root / "TrinketUITests/Probe.swift").write_text("import XCTest\n")
            fixture = root / "Trinket/Probe.swift"
            fixture.write_text('// NavigationView\nlet text = "NavigationView"\n')
            command = [str(root / "Scripts/check-api-bans.sh")]
            run_captured(command, cwd=root, expected=0)
            fixture.write_text('// NavigationView\nlet probe = NavigationView {}\n')
            failed = run_captured(command, cwd=root, env={**os.environ, "GITHUB_ACTIONS": "true"}, expected=1)
            self.assertIn("Trinket/Probe.swift:2:", failed.stderr)
            self.assertIn("::error file=Trinket/Probe.swift,line=2,title=API Ban::", failed.stdout)
            fixture.write_text("struct Probe {}\n")
            generated_test = root / "Packages/Probe/Tests/Generated/Probe.swift"
            generated_test.parent.mkdir()
            generated_test.write_text("import XCTest\n")
            failed = run_captured(command, cwd=root, expected=1)
            self.assertIn("Packages/Probe/Tests/Generated/Probe.swift:1:", failed.stderr)

    def test_search_and_tokenizer_failures_do_not_pass(self) -> None:
        for status in (1, 2):
            result = subprocess.CompletedProcess([], status, "", "search error")
            with self.subTest(status=status), patch.object(self.policy.subprocess, "run", return_value=result):
                if status == 1:
                    self.assertEqual(self.policy.candidate_paths("api-bans", ["Trinket"], ROOT), [])
                else:
                    with self.assertRaisesRegex(RuntimeError, "Policy search failed"):
                        self.policy.candidate_paths("api-bans", ["Trinket"], ROOT)
        valid = self.policy.formatter_tokens("let value = 1\n", ROOT)
        version = subprocess.check_output([self.formatter, "--version"], text=True).strip()
        exports = (
            (1, "", "tokenizer failed"),
            (0, "not json", ""),
            (0, json.dumps({"version": "0.0.0", "tokens": valid}), ""),
            (0, json.dumps({"version": version, "tokens": []}), ""),
        )
        for status, output, error in exports:
            with self.subTest(status=status, output=output), patch.object(
                self.policy.subprocess, "run", return_value=subprocess.CompletedProcess([], status, output, error)
            ), self.assertRaises(RuntimeError):
                self.policy.formatter_tokens("let value = 1\n", ROOT)

    def test_formatter_preserves_explicit_persisted_raw_values(self) -> None:
        source = ('// swiftformat:disable redundantRawValues - persisted identifiers\n'
                  'enum Persisted: String { case sample = "sample" }\n'
                  '// swiftformat:enable redundantRawValues\n')
        result = run_captured([self.formatter, "stdin", "--config", str(ROOT / ".swiftformat"), "--cache", "ignore", "--quiet"], input=source, expected=0)
        self.assertIn('case sample = "sample"', result.stdout)


if __name__ == "__main__":
    unittest.main()
