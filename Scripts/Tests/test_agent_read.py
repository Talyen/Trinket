from __future__ import annotations

import contextlib
import io
import hashlib
import shlex
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from script_test_support import load_script, temporary_path


reader = load_script("agent_read", "agent-read.py")


class AgentReadTests(unittest.TestCase):
    def read(self, root, arguments, *, expected=0):
        with contextlib.redirect_stdout(io.StringIO()) as output, contextlib.redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(reader.main(arguments, root=root), expected, errors.getvalue())
        return output.getvalue(), errors.getvalue()


    def test_unicode_line_separators_do_not_change_physical_line_numbers(self) -> None:
        with temporary_path() as root:
            (root / 'Guide.md').write_text('# First\ntext\u2028more\n# Second\nneedle\n')
            (root / 'Code.py').write_text('# comment\u2028more\ndef work():\n    return 1\n')
            output, _ = self.read(root, ['Guide.md#second'])
            self.assertIn('Guide.md:3-4', output)
            self.assertIn('4: needle', output)
            output, _ = self.read(root, ['Code.py', '--symbol', 'work'])
            self.assertIn('Code.py:1-3', output)
            self.assertIn('2: def work():', output)

    def test_full_batches_keep_anchor_scope_and_continue_after_missing_anchors(self) -> None:
        with temporary_path() as root:
            (root / 'Guide.md').write_text('# Guide\n## Rules\nKeep saves\n## Other\nKeep artwork\n')
            (root / 'code.py').write_text('def work():\n    return 42\n')
            output, _ = self.read(root, ['Guide.md#rules', 'code.py', '--full'])
            self.assertIn('Keep saves', output)
            self.assertIn('return 42', output)
            self.assertNotIn('Keep artwork', output)
            output, _ = self.read(root, ['Guide.md#missing', 'code.py', '--full'], expected=2)
            self.assertIn('return 42', output)
            self.assertNotIn('Keep artwork', output)
            output, _ = self.read(root, ['code.py#work', '--full'], expected=2)
            self.assertEqual(output, '')
            output, errors = self.read(root, ['--request', 'Guide.md --unsupported', '--request', 'code.py --full'], expected=2)
            self.assertIn('return 42', output)
            self.assertIn('unrecognized arguments', errors)
            self.assertNotIn('usage:', errors)

    def test_full_text_reads_accept_config_and_source_without_guidance_receipts(self) -> None:
        with temporary_path() as root:
            (root / 'config.json').write_text('{"value": 1}\n')
            (root / 'Probe.py').write_text('def work():\n    return 1\n')
            for name in ('config.json', 'Probe.py'):
                output, _ = self.read(root, [name, '--full'])
                self.assertIn('complete text file', output)
            output, _ = self.read(root, ['config.json', '--full', 'Probe.py'])
            self.assertEqual(output.count('complete text file'), 2)


    def test_invalid_source_range_reports_bounds_and_returns_a_bounded_read(self) -> None:
        with temporary_path() as root:
            (root / 'Probe.py').write_text('def work():\n    return 1\n')
            _, errors = self.read(root, ['Probe.py', '--lines', '1:100'], expected=2)
            self.assertIn('within 1:2', errors)
            command = shlex.split(errors.split('Try: ', 1)[1].strip())
            output, _ = self.read(root, command[2:])
            self.assertIn('return 1', output)


    def test_batch_reads_deduplicate_targets_and_attempt_later_reads_after_failure(self) -> None:
        with temporary_path() as root:
            (root / 'First.md').write_text('# First\n## Rules\nKeep saves\n')
            (root / 'Last.md').write_text('# Last\nKeep artwork\n')
            with contextlib.redirect_stdout(io.StringIO()) as output, contextlib.redirect_stderr(io.StringIO()) as errors:
                status = reader.main(['First.md#rules', 'Missing.md', 'Last.md', 'First.md#rules'], root=root)
            self.assertEqual(status, 2)
            self.assertEqual(output.getvalue().count('Keep saves'), 1)
            self.assertIn('Keep artwork', output.getvalue())
            self.assertIn('Missing.md', errors.getvalue())
            output, _ = self.read(root, ['First.md', 'Last.md', '--outline'])
            self.assertIn('First.md — headings', output)
            self.assertIn('#rules', output)
            self.assertIn('Last.md — headings', output)
            self.assertIn('#last', output)
            self.assertNotIn('Continue:', output)

    def test_overlapping_reads_reuse_only_complete_text_from_the_current_batch(self) -> None:
        with temporary_path() as root:
            (root / 'Guide.md').write_text('# Guide\n## Rules\nKeep saves\n### Recovery\nKeep failures visible\n## Other\nKeep artwork\n')
            (root / 'code.py').write_text('class Owner:\n    def work(self):\n        return 42\n    value = 7\n')
            requests = ['--request', 'Guide.md#rules', '--request', 'Guide.md#recovery',
                        '--request', 'Guide.md --full', '--request', 'code.py --symbol Owner.work',
                        '--request', 'code.py --symbol Owner']
            output, _ = self.read(root, requests)
            for invariant in ('Keep saves', 'Keep failures visible', 'Keep artwork', 'return 42', 'value = 7'):
                self.assertEqual(output.count(invariant), 1)
            self.assertIn('Reusing', output)
            # Navigation is not a read, and a later invocation has no stale receipt.
            output, _ = self.read(root, ['--request', 'Guide.md --outline', '--request', 'Guide.md#recovery'])
            self.assertIn('Keep failures visible', output)
            self.read(root, ['--request', 'Guide.md --full', '--request', 'Guide.md#missing'], expected=2)

    def test_shell_and_config_ranges_preserve_bytes_identity_and_reject_escape_or_binary(self) -> None:
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as outside:
            root = Path(directory)
            data = b'#!/bin/bash\r\nvalue="$(literal)"\r\nlast\r\n'
            (root / 'script.sh').write_bytes(data)
            (root / 'config.yml').write_text('first: 1\nlast: 2\n')
            output, _ = self.read(root, ['script.sh', 'config.yml', '--lines', '2:2'])
            self.assertIn('2: value="$(literal)"', output)
            self.assertIn('2: last: 2', output)
            (Path(outside) / 'outside.sh').write_text('secret\n')
            (root / 'escape.sh').symlink_to(Path(outside) / 'outside.sh')
            (root / 'binary.json').write_bytes(b'\xff\x00')
            for args in (['script.sh'], ['escape.sh', '--lines', '1:1'], ['binary.json', '--lines', '1:1']):
                output, _ = self.read(root, args, expected=2)
                self.assertEqual(output, '')

    def test_signatures_filters_and_multiple_complete_symbols(self) -> None:
        with temporary_path() as root:
            source = '''struct Owner {
    var stored: Int = 99
    /// Preserve the supplied value.
    @MainActor
    public static func make(
        _ value: String = "{not a body}", transform: (Int) -> Int = { $0 }
    ) throws -> String {
        return "body-secret"
    }
    private func other() -> Int { 7 }
}
'''
            (root / 'Code.swift').write_text(source)
            (root / 'code.py').write_text('class Owner:\n    # Contract\n    def make(self, data: dict = {"key": 1}) -> str:\n        return "body-secret"\n    value: int = 99\n')
            def read(path, *args):
                output, _ = self.read(root, [path, *args])
                return output
            swift = read('Code.swift', '--signatures', '--kind', 'methods', '--match', 'MAKE')
            self.assertIn('public static func make(', swift)
            self.assertIn('throws -> String', swift)
            self.assertIn('{ $0 }', swift)
            self.assertIn('Preserve the supplied value', swift)
            self.assertNotIn('body-secret', swift)
            self.assertNotIn('Owner.stored', swift)
            self.assertNotIn('Owner.other', swift)
            properties = read('Code.swift', '--signatures', '--kind', 'properties')
            self.assertIn('var stored: Int', properties)
            self.assertNotIn('99', properties)
            python = read('code.py', '--signatures', '--kind', 'methods')
            self.assertIn('data: dict = {"key": 1}) -> str', python)
            self.assertIn('# Contract', python)
            self.assertNotIn('body-secret', python)
            multiple = read('Code.swift', '--symbol', 'make', '--symbol', 'other')
            self.assertIn('body-secret', multiple)
            self.assertIn('private func other()', multiple)
            page = read('Code.swift', '--signatures', '--kind', 'methods', '--limit', '1')
            self.assertIn('--signatures --offset 1 --limit 1 --kind methods', page)

    def test_section_reader_preserves_complete_ranges_and_link_anchor_identity(self) -> None:
        links = load_script("section_links", "check-links.py")
        with temporary_path() as root:
            lines = ["# Guide", "Intro", "## Repeat", "Policy", "### Child", "x" * 500,
                     "````markdown", "## Hidden", "```", "[hidden](missing.md)", "~~~~", "````",
                     "Child ending", "## Repeat", "Second", "## Repeat-1", "Third"]
            path = root / "Guide.md"
            path.write_text("\n".join(lines) + "\n")
            def read(target, *flags):
                with contextlib.redirect_stdout(io.StringIO()) as output:
                    status = reader.main([target, *flags], root=root)
                self.assertEqual(status, 0)
                return output.getvalue()
            section = read("Guide.md#repeat")
            self.assertIn("Guide.md:3-13 (complete section)", section)
            self.assertIn("1: # Guide", section)
            self.assertIn("6: " + "x" * 500, section)
            self.assertIn("13: Child ending", section)
            self.assertNotIn("14: ## Repeat", section)
            child = read("Guide.md#child")
            self.assertIn("3: ## Repeat", child)
            self.assertIn("5: ### Child", child)
            self.assertNotIn("4: Policy", child)
            outline = read("Guide.md", "--outline")
            self.assertNotIn("#hidden", outline)
            self.assertEqual(outline.count('Guide.md'), 1)
            self.assertIn("#repeat-1 [14-15]", outline)
            self.assertIn("#repeat-1-1 [16-17]", outline)
            self.assertIn("15: Second", read("Guide.md#repeat-1"))
            self.assertIn("17: Third", read("Guide.md"))
            source = root / "Links.md"
            source.write_text("\n".join(f"[section](Guide.md#{slug})" for slug in links.heading_slugs(path)))
            with patch.object(links, "ROOT", root):
                self.assertEqual(links.broken_links([source, path]), [])
            for target in ("Guide.md#absent", "../outside.md", "Guide.swift"):
                output, error = self.read(root, [target], expected=2)
                self.assertEqual(output, "")
                self.assertIn("Read failed:", error)


    def test_source_outline_and_explicit_reads(self) -> None:
        with temporary_path() as root:
            (root / "code.py").write_text('"def fake(): pass"\nclass Owner:\n    def real(self):\n        return 2\n')
            output, _ = self.read(root, ["code.py", "--outline", "--limit", "1"])
            self.assertIn("2:4 class Owner", output)
            self.assertNotIn("fake", output)
            self.assertIn("omitted 1", output)
            continuation = shlex.split(next(line.removeprefix('Continue: ') for line in output.splitlines()
                                           if line.startswith('Continue: ')))
            output, _ = self.read(root, continuation[2:])
            self.assertIn('  Owner:\n    3:4 def real', output)
            output, _ = self.read(root, ["code.py", "--lines", "3:4"])
            self.assertIn("4:         return 2", output)
            self.read(root, ["code.py", "--lines", "3:9"], expected=2)
            (root / "code.swift").write_text('struct Owner {}\n')
            tokens = [{"type": "keyword", "string": "struct"}, {"type": "space", "string": " "},
                      {"type": "identifier", "string": "Owner"}, {"type": "space", "string": " "},
                      {"type": "startOfScope", "string": "{"}, {"type": "endOfScope", "string": "}"}]
            with patch("internal.swift_policy.formatter_tokens", return_value=tokens):
                self.assertEqual([(d.name, d.start, d.end) for d in reader.source_declarations(root / "code.swift", 'struct Owner {}\n')], [('Owner', 1, 1)])


    def test_swift_member_ranges_attributes_literals_overloads_and_locals(self) -> None:
        source = '''/// Container documentation
@MainActor
struct Owner {
    /// Executes work.
    @available(
        iOS 26, *
    )
    func work(
        _ input: Int
    ) -> Int {
        let text = "not a scope: } func fake() {"
        func nested() -> Int { input }
        return nested()
    }
    func work(_ input: String) {}
    struct Child {
        var value: Int { 3 }
    }
    let values = [
        1, 2
    ]
    class func factory() {}
}
'''
        with temporary_path() as root:
            path = root / 'code.swift'
            path.write_text(source)
            entries = reader.source_declarations(path, source)
            names = [d.name for d in entries]
            self.assertEqual(names, ['Owner', 'Owner.work', 'Owner.work', 'Owner.Child',
                                     'Owner.Child.value', 'Owner.values', 'Owner.factory'])
            works = [d for d in entries if d.name == 'Owner.work']
            self.assertEqual((works[0].start, works[0].end), (4, 14))
            self.assertEqual((entries[0].start, entries[0].end), (1, 23))
            self.assertIn('Owner.work.nested', [d.name for d in reader.source_declarations(path, source, True)])
            output, _ = self.read(root, ['code.swift', '--symbol', 'work'], expected=2)
            self.assertIn('Ambiguous symbol', output)
            self.assertNotIn('return nested()', output)
            output, _ = self.read(root, ['code.swift', '--symbol', 'work', '--limit', '1'], expected=2)
            self.assertIn('Candidates 0:1 of 2; omitted 1', output)
            self.assertIn('--symbol work --offset 1 --limit 1', output)
            output, _ = self.read(root, ['code.swift', '--symbol', 'Owner.values'])
            self.assertIn('1, 2', output)
            self.assertNotIn('factory', output)

    def test_python_qualified_symbols_decorators_and_local_visibility(self) -> None:
        source = '''class Owner:
    # Member documentation
    @decorator(
        1
    )
    def work(self):
        local = 1
        def helper():
            return local
        return helper()
'''
        with temporary_path() as root:
            path = root / 'code.py'
            path.write_text(source)
            entries = reader.source_declarations(path, source)
            self.assertEqual([d.name for d in entries], ['Owner', 'Owner.work'])
            output, _ = self.read(root, ['code.py', '--symbol', 'Owner.work'])
            self.assertIn('# Member documentation', output)
            self.assertIn('return helper()', output)
            self.assertIn('Owner.work.helper', [d.name for d in reader.source_declarations(path, source, True)])

    def test_swift_property_initializer_tail_and_protocol_requirements(self) -> None:
        source = '''protocol Factory {
    associatedtype Value
    func make() -> Value
    var value: Value { get }
}
struct Owner {
    /// Creates values (once)
    var values = {
        [1, 2]
    }()
        .map { $0 + 1 }
    var next = 3
    @State var first = 0
    @State var second = 1
}
'''
        entries = reader.source_declarations(Path('sample.swift'), source)
        by_name = {entry.name: entry for entry in entries}
        self.assertEqual((by_name['Owner.values'].start, by_name['Owner.values'].end), (7, 11))
        self.assertEqual((by_name['Factory.make'].start, by_name['Factory.make'].end), (3, 3))
        self.assertIn('Factory.Value', by_name)
        self.assertEqual(by_name['Owner.next'].end, 12)
        self.assertEqual((by_name['Owner.first'].start, by_name['Owner.first'].end), (13, 13))
        self.assertEqual((by_name['Owner.second'].start, by_name['Owner.second'].end), (14, 14))
        self.assertEqual(by_name['Owner.second'].documentation, '')

    def test_web_outlines_list_landmark_ranges_for_html_css_and_javascript(self) -> None:
        with temporary_path() as root:
            (root / 'page.html').write_text(
                '<html>\n<head>\n<style>\n.hero {\n  color: red;\n}\n</style>\n</head>\n'
                '<body>\n<svg><symbol id="icon"></symbol></svg>\n<section id="facts">\n<p>x</p>\n</section>\n</body>\n</html>\n')
            (root / 'site.css').write_text(
                '/* { */\n.card { content: "}"; }\n@media (max-width: 640px) {\n  .hero {\n    margin: 0;\n  }\n}\n')
            (root / 'site.js').write_text(
                '(() => {\n  // Header sync\n  const header = 1;\n  const sync = () => {\n    const url = "{";\n  };\n})();\n')
            output, _ = self.read(root, ['page.html', '--outline'])
            self.assertIn('4:6 .hero', output)
            self.assertIn('11:13 section#facts', output)
            self.assertNotIn('icon', output)
            output, _ = self.read(root, ['site.css', '--match', 'hero'])
            self.assertIn('4:6 .hero  [in @media (max-width: 640px)]', output)
            self.assertNotIn('.card', output)
            output, _ = self.read(root, ['site.css'])
            self.assertIn('2:2 .card', output)
            output, _ = self.read(root, ['site.js'])
            self.assertIn('2:2 // Header sync', output)
            self.assertIn('4:6 const sync', output)
            _, errors = self.read(root, ['site.js', '--symbol', 'sync'], expected=2)
            self.assertIn('--outline', errors)

    def test_large_documents_require_explicit_read_and_outline_can_be_paged(self) -> None:
        with temporary_path() as root:
            text = '# Guide\n## Rules\n' + 'important rule\n' * 1000 + '## End\nLast rule\n'
            (root / 'Guide.md').write_text(text)
            def read(*args):
                output, _ = self.read(root, ['Guide.md', *args])
                return output
            default = read('--limit', '2')
            self.assertIn('Navigation only', default)
            self.assertIn('NOT been read', default)
            self.assertNotIn('important rule', default)
            self.assertIn('--full', default)
            self.assertIn('Omitted 1 headings', default)
            self.assertIn('--limit 2', default)
            last_page = read('--outline', '--offset', '2')
            self.assertIn('#end', last_page)
            self.assertNotIn('Continue:', last_page)
            self.assertIn('Last rule', read('--full'))
            output, _ = self.read(root, ['Guide.md#rules'])
            self.assertEqual(output.count('important rule'), 1000)
            (root / 'Guide.md').write_text('no headings\n' * 2000)
            self.assertIn('No matching headings', read())
            (root / 'Guide.md').write_text('# Guide\n' + ''.join(f'## Routine {i}\n' for i in range(15))
                                         + '## Simulator leases\nKeep ownership\n## Simulator cleanup\nKeep evidence\n')
            filtered = read('--outline', '--match', 'SIMULATOR', '--limit', '1')
            self.assertIn('#simulator-leases', filtered)
            self.assertNotIn('#routine', filtered)
            retry = shlex.split(next(line.removeprefix('Continue: ') for line in filtered.splitlines()
                                     if line.startswith('Continue: ')))
            self.assertIn('--match', retry)
            output, _ = self.read(root, retry[2:])
            self.assertIn('#simulator-cleanup', output)
            self.assertNotIn('#simulator-leases', output)
            output, errors = self.read(root, ['Guide.md#simulator-budget'], expected=2)
            self.assertEqual(output, '')
            self.assertIn('Guide.md#simulator-leases', errors)
            self.assertIn('Guide.md#simulator-cleanup', errors)
