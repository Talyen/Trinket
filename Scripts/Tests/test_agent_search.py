from __future__ import annotations

import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from script_test_support import ROOT, load_script

SEARCH = load_script("agent_search", "agent-search.py")


class AgentSearchTests(unittest.TestCase):


    def test_task_index_validates_live_paths_and_provides_scoped_curated_tests_without_symbol_mentions(self) -> None:
        self.write('Sources/Thing.swift', 'struct Thing {}')
        self.write('Tests/BehaviorTests.swift', 'func testBehavior() {}')
        self.write('Guide.md', '# Guide\n## Rules\nKeep saves\n')
        task = {'id': 'thing', 'label': 'Shop purchase', 'aliases': ['buy item'], 'symbols': ['Thing'],
                'sources': ['Sources/Thing.swift'], 'tests': ['Tests/BehaviorTests.swift'], 'contracts': ['Guide.md#rules']}
        self.write('Scripts/config/agent-tasks.json', json.dumps([task]))
        status, output = self.search('buy item', '--task')
        self.assertEqual(status, 0)
        self.assertIn('Shop purchase (thing): python3 Scripts/agent-brief.py --task thing', output)
        status, output = self.search('Thing', '--related')
        self.assertEqual(status, 0)
        self.assertIn('Tests/BehaviorTests.swift:1: curated concern link', output)
        self.assertNotIn('BehaviorTests.swift', self.search('Thing', '--related', '--scope', 'Sources')[1])
        (self.root / 'Other').mkdir()
        self.assertEqual(self.search('Shop purchase', '--task', '--scope', 'Other')[0], 1)
        (self.root / 'Guide.md').write_text('# Renamed\n')
        with self.assertRaises(ValueError):
            self.search('Shop purchase', '--task')
        # The real index is checked for stale sources, tests and heading anchors.
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(SEARCH.main(['Shop purchase', '--task'], root=ROOT), 0)

    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory(prefix="agent search ")
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        self.write("Scripts/config/generated-paths.tsv", "content|Packages/Game/Sources/Catalog.swift\n")
        self.write(".gitignore", ".DerivedData/\n")

    def write(self, path: str, text: str) -> None:
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)

    def search(self, *args: str) -> tuple[int, str]:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            status = SEARCH.main(list(args), root=self.root)
        return status, output.getvalue()

    def test_unicode_line_separators_preserve_json_records_and_physical_lines(self) -> None:
        name = 'Docs/Guide\u2028extra.md'
        self.write(name, '# First\nneedle\u2028text\n# Second\nneedle again\n')
        status, excerpts = self.search('needle', '--mode', 'docs', '--excerpts', '--context', '0')
        self.assertEqual(status, 0)
        self.assertIn('2: needle\u2028text', excerpts)
        self.assertIn('4: needle again', excerpts)
        status, files = self.search('Guide', '--mode', 'docs', '--files')
        self.assertEqual(status, 0)
        self.assertIn(name, files)
        status, sections = self.search('needle', '--mode', 'docs', '--sections')
        self.assertEqual(status, 0)
        self.assertIn(f'{name}#first [1-2]: 1 matching lines', sections)
        self.assertIn(f'{name}#second [3-4]: 1 matching lines', sections)

    def test_section_search_keeps_scoped_constraints_discoverable_across_pages_and_heading_edits(self) -> None:
        import shlex
        guide = 'needle preamble\n# Guide\n## Purchase\nneedle first\n### Limits\nneedle nested\n## Purchase\n```md\n## Fake needle\n```\nneedle last\n'
        self.write('Docs/Guide.md', guide)
        self.write('Other/Guide.md', '# Outside\nneedle\n')
        self.write('Docs/Generated/Guide.generated.md', '# Generated\nneedle\n')
        status, first = self.search('needle', '--mode', 'docs', '--sections', '--scope', 'Docs', '--limit', '2')
        self.assertEqual(status, 0)
        self.assertIn('navigation only', first)
        self.assertIn('Docs/Guide.md [1-1] (unheaded text; --lines 1:1): 1 matching lines', first)
        self.assertIn('Docs/Guide.md#purchase [3-6]: 1 matching lines', first)
        self.assertIn('4 sections/ranges; omitted 2 sections/ranges', first)
        continuation = shlex.split(next(line.removeprefix('Continue: ') for line in first.splitlines() if line.startswith('Continue: ')))[2:]
        status, second = self.search(*continuation)
        self.assertEqual(status, 0)
        self.assertIn('Docs/Guide.md#limits [5-6]: 1 matching lines', second)
        self.assertIn('Docs/Guide.md#purchase-1 [7-11]: 2 matching lines', second)
        self.assertNotIn('#purchase [', second)
        for output in (first, second):
            for excluded in ('#fake', 'Other/Guide.md', 'Guide.generated.md'):
                self.assertNotIn(excluded, output)
        self.write('Docs/Guide.md', guide.replace('## Purchase\n```', '## Revised\n```'))
        with contextlib.redirect_stderr(io.StringIO()) as error:
            self.assertEqual(self.search(*continuation)[0], 2)
        self.assertIn('results changed', error.getvalue())

    def test_explicit_globs_use_filtered_filenames_and_preserve_pagination(self) -> None:
        self.write('Packages/Game/Sources/One.swift', 'no match needed')
        self.write('Packages/Game/Sources/Two.swift', 'no match needed')
        self.write('Packages/Game/Tests/Hidden.swift', 'test')
        self.write('Other/Three.swift', 'outside scope')
        self.write('Packages/Game/Sources/Literal[1].py', 'literal')
        status, output = self.search('*.SWIFT', '--files', '--glob', '-i', '--scope', 'Packages/Game', '--limit', '1')
        self.assertEqual(status, 0)
        self.assertIn('One.swift', output)
        self.assertNotIn('Hidden.swift', output)
        self.assertNotIn('Three.swift', output)
        import shlex
        command = shlex.split(next(line.removeprefix('Continue: ') for line in output.splitlines() if line.startswith('Continue: ')))
        status, continuation = self.search(*command[2:])
        self.assertEqual(status, 0)
        self.assertIn('Two.swift', continuation)
        self.assertNotIn('One.swift', continuation)
        self.assertEqual(self.search('*Literal[[]1].py', '--files', '--glob')[0], 0)
        for flags in (('--glob',), ('--glob', '--files', '-F')):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                self.search('*', *flags)

    def test_related_lookup_interleaves_all_hints_and_keeps_scope_and_identifier_boundaries(self) -> None:
        self.write('Packages/Game/Sources/Thing.swift', 'struct Thing {}\n// Thing in a comment\n')
        for number in range(5):
            self.write(f'Packages/Game/Sources/Use{number}.swift', 'let value: Thing\n')
        self.write('Packages/Game/Tests/ThingTests.swift', 'let example = Thing()\n')
        self.write('Packages/Game/Sources/NotThing.swift', 'let value: OtherThing\n')
        self.write('Other/Thing.swift', 'struct Thing {}')
        self.write('Packages/Game/Sources/Catalog.swift', 'let example: Thing')
        status, output = self.search('Thing', '--related', '--scope', 'Packages/Game', '--limit', '3')
        self.assertEqual(status, 0)
        self.assertIn('Declaration/Reference hint:', output)
        self.assertIn('Reference hint:', output)
        self.assertIn('Test hint:', output)
        self.assertIn('comments/strings', output)
        import shlex
        hints = []
        while True:
            hints.extend(line for line in output.splitlines() if ' hint: ' in line)
            self.assertNotIn('Other/Thing.swift', output)
            self.assertNotIn('NotThing.swift', output)
            self.assertNotIn('Catalog.swift', output)
            commands = [line.removeprefix('Continue: ') for line in output.splitlines() if line.startswith('Continue: ')]
            if not commands:
                break
            status, output = self.search(*shlex.split(commands[0])[2:])
            self.assertEqual(status, 0)
        self.assertEqual(len(hints), 7)
        self.assertEqual(sum('Sources/Thing.swift:' in hint for hint in hints), 1)
        self.assertEqual(len(hints), len(set(hints)))
        for pattern, flags in (('Thing.*', []), ('Thing', ['--mode', 'tests']), ('Thing', ['--files'])):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                self.search(pattern, '--related', *flags)

    def test_modes_keep_generated_tests_and_ignored_artifacts_out_of_source_discovery(self) -> None:
        files = {
            "Packages/Game/Sources/Rules.swift": "needle\n",
            "Packages/Game/Sources/Catalog.swift": "needle\n",
            "Packages/Game/Sources/New.generated.swift": "needle\n",
            "Packages/Game/Tests/RulesTests.swift": "needle\n",
            "Packages/Game/Sources/GameTestSupport/Fixture.swift": "needle\n",
            "Docs/Rules.md": "needle\n",
            ".DerivedData/Build.swift": "needle\n",
        }
        for path, content in files.items():
            self.write(path, content)
        subprocess.run(["git", "add", "Packages", "Docs", ".gitignore", "Scripts"], cwd=self.root, check=True)
        self.write("Packages/Game/Sources/New Rule.swift", "needle\n")
        (self.root / "Packages/Game/Sources/Link.swift").symlink_to(self.root / "Docs/Rules.md")
        expected = {"source": (2, "New Rule.swift"), "tests": (2, "Fixture.swift"),
                    "docs": (1, "Rules.md"), "generated": (2, "Catalog.swift")}
        for mode, (count, example) in expected.items():
            with self.subTest(mode=mode):
                status, output = self.search("needle", "--mode", mode)
                self.assertEqual(status, 0)
                self.assertIn(f"Matched {count} lines in {count} files", output)
                self.assertIn(example, output)
                self.assertNotIn("Build.swift", output)
                self.assertNotIn("Link.swift", output)
        status, output = self.search("needle", "--scope", "Packages/Game/Sources/New Rule.swift")
        self.assertEqual(status, 0)
        self.assertIn("Matched 1 lines in 1 files", output)

    def test_bounded_results_report_all_omissions_and_allow_complete_narrow_reads(self) -> None:
        self.write("Rules.swift", "needle\n" * 5 + "needle " + "x" * 600 + "\n")
        self.write("Other.swift", "needle\n")
        _, output = self.search("needle", "--limit", "1")
        self.assertIn("Matched 7 lines in 2 files; omitted 1 files", output)
        _, output = self.search("needle", "--scope", "Rules.swift", "--excerpts", "--limit", "2", "--context", "0")
        self.assertIn("Matched 6 lines in 1 files; omitted 4 excerpt lines", output)
        _, output = self.search("needle", "--scope", "Rules.swift", "--excerpts", "--limit", "8")
        self.assertIn("omitted 0 excerpt lines; shortened 1 lines", output)
        self.assertTrue(all(len(line) <= 300 for line in output.splitlines()))
        status, output = self.search("absent", "--scope", "Rules.swift")
        self.assertEqual(status, 1)
        self.assertIn("Matched 0 lines", output)

    def test_patterns_and_paths_are_arguments_not_shell_or_rg_options(self) -> None:
        self.write("Rules.swift", "--help $(touch unwanted) `command`\n")
        status, output = self.search("-F", "--", "--help $(touch unwanted) `command`")
        self.assertEqual(status, 0)
        self.assertIn("Matched 1 lines", output)
        self.assertFalse((self.root / "unwanted").exists())
        for scope in ("../outside", str(self.root)):
            with self.subTest(scope=scope), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    self.search("needle", "--scope", scope)

    def test_documentation_orders_roles_before_file_and_excerpt_limits(self) -> None:
        expected = [
            "Docs/Design/Colors.md", "Docs/Platform/Verification.md", "Scripts/Reference.md",
            ".agents/knowledge/patterns/example.md", ".agents/skills/example/SKILL.md",
            "Docs/Audits/README.md", ".agents/FRICTION_LOG.md", ".agents/evals/example.md",
            "Docs/Audits/Proposals.md", "Docs/Plans/Example.md",
        ]
        for name in reversed(expected):
            self.write(name, "needle first\nneedle second\n")
        for extra, limit, omitted in (([], "3", "7 files"), (["--excerpts", "--context", "0"], "6", "14 excerpt lines")):
            with self.subTest(extra=extra):
                status, output = self.search("needle", "--mode", "docs", "--limit", limit, *extra)
                self.assertEqual(status, 0)
                self.assertIn("Matched 20 lines in 10 files", output)
                self.assertIn(f"omitted {omitted}", output)
                positions = [output.index(name + ":") for name in expected[:3]]
                self.assertEqual(positions, sorted(positions))
                for name in expected[3:]:
                    self.assertNotIn(name + ":", output)
        _, output = self.search("needle", "--mode", "docs", "--limit", "30", "--excerpts", "--context", "0")
        positions = [output.index(name + ":\n1: needle first") for name in expected]
        self.assertEqual(positions, sorted(positions))
        for name in expected:
            self.assertEqual(output.count(name + ":"), 1)
            self.assertIn(name + ":\n1: needle first\n2: needle second", output)
        status, output = self.search("needle", "--mode", "docs", "--scope", "Docs/Plans")
        self.assertEqual(status, 0)
        self.assertIn("Matched 2 lines in 1 files; omitted 0 files", output)
        status, _ = self.search("needle", "--scope", "Docs/Design")
        self.assertEqual(status, 1)

    def test_invalid_search_expression_is_reported_as_an_error(self) -> None:
        self.write("Rules.swift", "needle\n")
        with contextlib.redirect_stderr(io.StringIO()) as errors:
            status, output = self.search("[")
        self.assertEqual(status, 2)
        self.assertIn("regex parse error", errors.getvalue())
        self.assertNotIn("Matched", output)

    def test_identifier_owner_precedes_references_before_file_and_excerpt_limits(self) -> None:
        self.write("AReference.swift", "BattleState caller\n")
        self.write("State/BattleState.swift", "struct BattleState {}\nBattleState second\n")
        for extra in ([], ["--excerpts", "--context", "0"]):
            _, output = self.search("BattleState", "--limit", "1", *extra)
            self.assertIn("State/BattleState.swift", output)
            self.assertNotIn("AReference.swift", output)
        _, output = self.search("BattleState.*", "--limit", "1")
        self.assertIn("AReference.swift", output)
        _, output = self.search("battlestate", "-i", "--limit", "1")
        self.assertIn("State/BattleState.swift", output)
        self.write("Docs/A.md", "BattleState\n")
        self.write("Docs/BattleState.md", "BattleState\n")
        _, output = self.search("BattleState", "--mode", "docs", "--limit", "1")
        self.assertIn("Docs/A.md", output)
        self.assertNotIn("Docs/BattleState.md", output)

    def test_filename_search_uses_filtered_inventory_without_reading_contents(self) -> None:
        for name in ("Sources/Owner.swift", "Sources/Other Owner.swift", "Tests/Owner.swift",
                     "Docs/Owner.md", "Sources/Owner.generated.swift", ".DerivedData/Owner.swift"):
            self.write(name, "no symbol matches\n")
        _, output = self.search("Owner", "--files", "--limit", "1")
        self.assertIn("Sources/Owner.swift", output)
        self.assertIn("Matched 2 files; omitted 1 files", output)
        for mode, expected in (("tests", "Tests/Owner.swift"), ("docs", "Docs/Owner.md"),
                               ("generated", "Sources/Owner.generated.swift")):
            _, output = self.search("Owner", "--files", "--mode", mode)
            self.assertIn(expected, output)
            self.assertIn("Matched 1 files; omitted 0 files", output)
        _, output = self.search("Other Owner.swift", "--files", "-F", "--scope", "Sources")
        self.assertIn("Sources/Other Owner.swift", output)
        self.assertNotIn("Sources/Owner.swift", output)
        status, _ = self.search("Absent", "--files")
        self.assertEqual(status, 1)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(self.search("[", "--files")[0], 2)
            with self.assertRaises(SystemExit):
                self.search("Owner", "--files", "--excerpts")

    def test_identifier_locations_distinguish_declarations_from_references(self) -> None:
        self.write("Owner.swift", "// struct Needle {}\nlet reference: Needle\npublic struct Needle {}\n")
        self.write("Caller.swift", "let value: Needle\n")
        _, output = self.search("Needle")
        self.assertIn("Owner.swift:3: 3 matching lines (declaration hint)", output)
        self.assertNotIn("Caller.swift:1:", output)
        _, output = self.search("needle", "-i")
        self.assertIn("Owner.swift:3: 3 matching lines (declaration hint)", output)
        _, output = self.search("Needle.*")
        self.assertNotIn("declaration hint", output)

    def test_ranked_pages_do_not_repeat_and_reject_changed_results(self) -> None:
        import shlex
        self.write('AReference.swift', 'Talent\n')
        self.write('ZOwner.swift', 'struct Talent {}\n')
        self.write('HeroTalent.swift', 'Talent\n')
        self.write('Talent.swift', 'struct Talent {}\n')
        expected = ['Talent.swift', 'HeroTalent.swift', 'ZOwner.swift', 'AReference.swift']
        args = ['Talent', '--limit', '1']
        for index, name in enumerate(expected):
            status, output = self.search(*args)
            self.assertEqual(status, 0)
            rows = [line for line in output.splitlines() if 'matching lines' in line]
            self.assertEqual(len(rows), 1)
            self.assertTrue(rows[0].startswith(name + ':'), output)
            self.assertIn(f'Results {index}:{index + 1}', output)
            if index < len(expected) - 1:
                args = shlex.split(next(l.removeprefix('Continue: ') for l in output.splitlines() if l.startswith('Continue: ')))[2:]
                if index == 0:
                    continuation = args
        self.write('Talent.swift', 'struct Talent {}\nTalent\n')
        with contextlib.redirect_stderr(io.StringIO()) as error:
            status, _ = self.search(*continuation)
        self.assertEqual(status, 2)
        self.assertIn('results changed', error.getvalue())

    def test_filename_and_excerpt_pagination_preserve_query_flags(self) -> None:
        import shlex
        for name in ['One.swift', 'Two.swift', 'Three.swift']:
            self.write(name, 'a.b\na.b\n')
        for initial in [['swift', '--files', '--limit', '1'],
                         ['a.b', '-F', '--excerpts', '--context', '0', '--limit', '1']]:
            status, first = self.search(*initial)
            command = shlex.split(next(l.removeprefix('Continue: ') for l in first.splitlines() if l.startswith('Continue: ')))[2:]
            status, second = self.search(*command)
            self.assertEqual(status, 0)
            self.assertNotEqual(first, second)
            if '--excerpts' in initial:
                self.assertIn('One.swift:\n1: a.b', first)
                self.assertIn('One.swift:\n2: a.b', second)
                self.write('One.swift', 'changed\n')
                with contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(self.search(*command)[0], 2)
            else:
                self.assertNotIn('\nOne.swift\n', second)

    def test_asset_filenames_include_binary_inputs_and_outputs_without_reading_contents(self) -> None:
        self.write('Raw Assets/Sounds/Needle.WAV', 'not text search content')
        self.write('Trinket/Assets.xcassets/Needle.imageset/Contents.json', '{}')
        self.write('Trinket/Assets.xcassets/Needle.imageset/picture.heic', 'binary')
        self.write('.DerivedData/Needle.png', 'ignored')
        status, output = self.search('Needle', '--mode', 'assets', '--files')
        self.assertEqual(status, 0)
        self.assertIn('Matched 3 files', output)
        self.assertNotIn('not text search content', output)
        self.assertNotIn('.DerivedData', output)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.search('Needle', '--mode', 'assets')

    def test_overview_groups_assets_and_pages_owners(self) -> None:
        import shlex
        for i in range(100):
            self.write(f'Raw Assets/Sounds/clip{i}.wav', 'binary')
        self.write('Packages/Game/README.md', '# Game')
        self.write('Packages/Game/Sources/Rules.swift', 'struct Rules {}')
        status, output = self.search('--overview', '--scope', 'Raw Assets')
        self.assertEqual(status, 0)
        self.assertIn('Raw Assets/Sounds: 100 files', output)
        self.assertNotIn('clip', output)
        status, output = self.search('--overview', '--scope', 'Packages', '--scope', 'Raw Assets', '--limit', '1')
        self.assertIn('Packages/Game/README.md', output)
        command = shlex.split(next(line.removeprefix('Continue: ') for line in output.splitlines()
                                  if line.startswith('Continue: ')))[2:]
        status, next_page = self.search(*command)
        self.assertEqual(status, 0)
        self.assertIn('Raw Assets/Sounds: 100 files', next_page)
        self.assertNotIn('Packages/Game/README.md', next_page)
