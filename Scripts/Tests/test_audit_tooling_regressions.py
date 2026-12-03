"""Focused regressions for documentation, identifier, and hosted routing defects."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from script_test_support import load_script


class AuditToolingRegressions(unittest.TestCase):
    def test_link_labels_accept_nested_and_escaped_brackets_but_not_escaped_openers(self):
        links = load_script('audit_link_labels', 'check-links.py')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'source.md'
            source.write_text('[nested [label]](missing-one.md)\n'
                              '[escaped \\] label](missing-two.md)\n'
                              '\\[example](not-a-link.md)\n')
            with patch.object(links, 'ROOT', root):
                self.assertEqual(links.broken_links([source]), [
                    'source.md:1: missing link target missing-one.md',
                    'source.md:2: missing link target missing-two.md',
                ])

    def test_link_queries_do_not_change_the_file_or_heading_dependency(self):
        links = load_script('audit_link_queries', 'check-links.py')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / 'guide.md'
            target.write_text('# Guide\n')
            source = root / 'source.md'
            source.write_text('[guide](guide.md?view=plain#guide)\n'
                              '[missing](guide.md?view=plain#absent)\n')
            with patch.object(links, 'ROOT', root):
                self.assertEqual(links.broken_links([source]), ['source.md:2: missing heading guide.md#absent'])
                self.assertEqual(links.affected_documents([source], {target.resolve()}), [source])

    def test_root_links_and_network_urls_have_distinct_dependencies(self):
        links = load_script('audit_root_links', 'check-links.py')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            docs = root / 'Docs'
            docs.mkdir()
            target = docs / 'README.md'
            target.write_text('# Guide\n')
            source = docs / 'source.md'
            source.write_text('[guide](/Docs/README.md?view=plain#guide)\n'
                              '[directory](/Docs/)\n'
                              '[network](//example.org/missing.md)\n'
                              '[absent](/Docs/missing.md)\n'
                              '[heading](/Docs/README.md#missing)\n')
            with patch.object(links, 'ROOT', root):
                self.assertEqual(links.broken_links([source]), [
                    'Docs/source.md:4: missing link target /Docs/missing.md',
                    'Docs/source.md:5: missing heading Docs/README.md#missing',
                ])
                self.assertEqual(links.affected_documents([source], {target.resolve()}), [source])
                self.assertEqual(links.affected_documents([source], {(docs / 'missing.md').resolve()}), [source])
                source.write_text('[network](//example.org/missing.md)\n')
                self.assertEqual(links.broken_links([source]), [])
                self.assertEqual(links.affected_documents([source], {(root / 'example.org/missing.md').resolve()}), [])

    def test_heading_anchors_follow_rendered_markup_and_preserve_hyphens(self):
        links = load_script('audit_heading_anchors', 'check-links.py')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / 'guide.md'
            target.write_text('# [Read the guide](other.md)\n## _Quick_ start\n'
                              '## Two  spaces -- and-hyphens\n## <em>Rendered</em> &amp; ready\n'
                              '## source_identifier\n')
            source = root / 'source.md'
            source.write_text('[one](guide.md#read-the-guide)\n[two](guide.md#quick-start)\n'
                              '[three](guide.md#two--spaces----and-hyphens)\n'
                              '[four](guide.md#rendered--ready)\n[five](guide.md#source_identifier)\n')
            with patch.object(links, 'ROOT', root):
                self.assertEqual(links.broken_links([source]), [])

    def test_documentation_code_spans_are_examples_not_link_dependencies(self):
        links = load_script('audit_links_code', 'check-links.py')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'source.md'
            missing = root / 'missing.md'
            source.write_text('Use `[label](missing.md)` as syntax.\n'
                              '``A `backtick` and [label](missing.md)``\n'
                              '`a code span\nwith [label](missing.md)`\n'
                              '```md\n[label](missing.md)\n```\n')
            with patch.object(links, 'ROOT', root):
                self.assertEqual(links.broken_links([source]), [])
                self.assertEqual(links.affected_documents([source], {missing.resolve()}), [])
                source.write_text('[real](missing.md)\n')
                self.assertEqual(links.broken_links([source]), ['source.md:1: missing link target missing.md'])
                self.assertEqual(links.affected_documents([source], {missing.resolve()}), [source])
                source.write_text('An unmatched ` in one paragraph.\n\n'
                                  '[real](missing.md) `another unmatched delimiter\n')
                self.assertEqual(links.broken_links([source]), ['source.md:3: missing link target missing.md'])
                source.write_text('Escaped \\` [real](missing.md) \\`\n')
                self.assertEqual(links.broken_links([source]), ['source.md:1: missing link target missing.md'])

    def test_parenthesized_link_destinations_keep_headings_and_inbound_coverage(self):
        links = load_script('audit_links_parentheses', 'check-links.py')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / 'guide(draft(v2)).md'
            target.write_text('# Guide\n')
            source = root / 'source.md'
            source.write_text('[guide](guide(draft(v2)).md#guide)\n'
                              '[titled](guide(draft(v2)).md "Title")\n'
                              '[escaped](guide\\(draft\\(v2\\)\\).md#guide)\n')
            with patch.object(links, 'ROOT', root):
                self.assertEqual(links.broken_links([source]), [])
                self.assertEqual(links.affected_documents([source], {target.resolve()}), [source])
                source.write_text('[guide](guide(draft(v2)).md#absent)\n')
                self.assertEqual(links.broken_links([source]),
                                 ['source.md:1: missing heading guide(draft(v2)).md#absent'])

    def test_multiline_raw_identifiers_are_checked_without_comment_or_string_decoys(self):
        checker = load_script('audit_identifiers', 'check-accessibility-ids.py')
        source = '''
// app.buttons["comment"]
/* app.buttons[
    "block comment"
] */
let example = #"app.buttons["example"]"#
app.buttons[
    "actual" // retained line attribution
].tap()
app.descendants(matching: .any)[
    #"raw-actual"#
].tap()
app.buttons[AccessibilityID.playButton].tap()
'''
        self.assertEqual(list(checker.raw_queries(source)), [(7, 'actual'), (10, 'raw-actual')])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ids = root / 'AccessibilityID.swift'
            ids.write_text('''public enum AccessibilityID {
public static let play = "play"
// public static let example = "play"
/* public static let otherExample = "play" */
public static let alias =
    "play"
}
''')
            with patch.object(checker, 'ID_FILE', ids):
                self.assertEqual(checker.unique_constants(), ['play'])

    def test_build_helpers_select_their_hosted_consumers(self):
        routing = load_script('audit_hosted_routing', 'ci-path-filter.py')
        app_helpers = ('Scripts/build-source-times.py', 'Scripts/internal/cli.py',
                       'Scripts/internal/path_matching.py', 'Scripts/internal/source_ownership.py',
                       'Scripts/config/generated-paths.tsv')
        for path in (*app_helpers, 'Scripts/native-test-results.py'):
            with self.subTest(path=path):
                self.assertEqual(routing.classify([path]), (True, False, True))
                self.assertEqual(routing.affected_packages([path], lambda: {}), routing.all_packages())
                self.assertEqual(routing.needs_smoke([path]), path in app_helpers)
        self.assertEqual(routing.classify(['Scripts/release-notes-user.py']), (False, False, True))


if __name__ == '__main__':
    unittest.main()
