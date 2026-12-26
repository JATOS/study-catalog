import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import build_feed
import prepare_submission as submission


class CatalogTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / 'entries').mkdir()
        (self.root / 'schema').symlink_to(build_feed.ROOT / 'schema', target_is_directory=True)
        for module in (build_feed, submission):
            self.enterContext(patch.object(module, 'ROOT', self.root))

    def submit(self, *, archive='_No response_', git='_No response_', **extra):
        fields = {
            'Study title': 'Example', 'Authors': 'Author', 'License': 'MIT',
            'Short description': 'A test study',
            'Study archive URL': archive, 'Git repository URL': git, **extra,
        }
        body = '\n'.join(f'### {key}\n\n{value}\n' for key, value in fields.items())
        entry = submission.prepare({'number': 1, 'body': body})
        submission.add_entry(entry)
        output = self.root / 'studies.json'
        build_feed.build_feed(output)
        feed = json.loads(output.read_text())
        self.assertEqual(feed['schemaVersion'], 2)
        return feed['studies'][0]

    def test_issue_form_labels_match_parser(self):
        form = build_feed.read_yaml(Path(__file__).parent / '.github/ISSUE_TEMPLATE/submit-study.yml')
        labels = [field['attributes']['label'] for field in form['body'] if 'id' in field]
        self.assertCountEqual(labels, submission.HEADINGS)

    def test_screenshot_url_is_optional(self):
        study = self.submit(git='https://example.org/task', **{'Screenshot URL': '_No response_'})
        self.assertNotIn('screenshot', study)

    def test_screenshot_url_only(self):
        url = 'https://example.org/task.png'
        study = self.submit(archive='https://example.org/task.zip', **{'Screenshot URL': url})
        self.assertEqual(study['screenshot'], {'url': url})

    def test_archive_without_versions(self):
        url = 'https://example.org/task.jzip'
        study = self.submit(archive=url, **{'Minimum JATOS version': '_No response_'})
        self.assertEqual(study['distribution'], {'type': 'archive', 'url': url})
        self.assertNotIn('sourceUrl', study)
        self.assertNotIn('minJatosVersion', study)
        self.assertNotIn('testedWithJatosVersions', study)

    def test_archive_preserves_query_parameters(self):
        url = 'https://example.org/task.jzip?download=1&version=2'
        study = self.submit(archive=url)
        self.assertEqual(study['distribution'], {'type': 'archive', 'url': url})

    def test_legacy_archive(self):
        url = 'https://example.org/task.zip'
        self.assertEqual(self.submit(archive=url)['distribution'], {'type': 'archive', 'url': url})

    def test_custom_archive_suffix(self):
        url = 'https://example.org/task.custom'
        self.assertEqual(self.submit(archive=url)['distribution'], {'type': 'archive', 'url': url})

    def test_extensionless_download_and_separate_archive_record(self):
        url = 'https://example.org/download?id=123'
        record = 'https://example.org/record'
        study = self.submit(archive=url, **{'Archived materials URL': record})
        self.assertEqual(study['distribution'], {'type': 'archive', 'url': url})
        self.assertEqual(study['archiveUrl'], record)

    def test_exactly_one_distribution_url_required(self):
        for fields in [{}, {'archive': '  ', 'git': ''}, {'Archived materials URL': 'https://example.org/record'},
                       {'archive': 'https://example.org/task.zip', 'git': 'https://example.org/task'}]:
            with self.subTest(fields=fields):
                with self.assertRaisesRegex(ValueError, 'exactly one'):
                    self.submit(**fields)
                self.assertEqual(build_feed.entry_paths(), [])

    def test_git_tag_and_versions(self):
        url = 'https://example.org/task.git'
        study = self.submit(git=url, **{
            'Git branch or tag': 'v1', 'Minimum JATOS version': '3.6.1',
            'Tested with JATOS versions': '3.10.1, 3.12.0, 3.10.1',
        })
        self.assertEqual(study['distribution'], {'type': 'git', 'url': url, 'ref': 'v1'})
        self.assertEqual(study['sourceUrl'], 'https://example.org/task')
        self.assertEqual(study['minJatosVersion'], '3.6.1')
        self.assertEqual(study['testedWithJatosVersions'], ['3.10.1', '3.12.0'])
        with self.assertRaisesRegex(ValueError, 'already listed'):
            self.submit(git='https://example.org/task', **{'Git branch or tag': 'v1'})

    def test_hexadecimal_names_keep_their_spelling_and_case(self):
        for ref in ('2026', 'deadBEEF', 'a' * 39, 'a' * 41, 'a' * 64, 'refs/heads/' + 'a' * 40):
            with self.subTest(ref=ref):
                study = self.submit(git='https://example.org/study', **{'Git branch, tag or commit SHA': ref})
                self.assertEqual(study['distribution']['ref'], ref)
                self.assertEqual(submission.distribution_key(study['distribution'])[-1], ref)
                build_feed.entry_paths()[0].unlink()

    def test_git_commit_pin_round_trip_and_duplicate(self):
        url = 'https://example.org/study.git'
        pin = '0123456789abcdef' * 2 + 'abcdef12'
        study = self.submit(git=url, **{'Git branch, tag or commit SHA': pin})
        self.assertEqual(study['distribution'], {'type': 'git', 'url': url, 'ref': pin})
        with self.assertRaisesRegex(ValueError, 'already listed'):
            self.submit(git=url, **{'Git branch, tag or commit SHA': pin.upper()})

    def test_git_revision_cannot_be_submitted_twice(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            self.submit(git='https://example.org/study', **{
                'Git branch or tag': 'main', 'Git branch, tag or commit SHA': 'a' * 40,
            })

    def test_git_default_branch_with_only_tested_version(self):
        study = self.submit(git='https://example.org/task',
                            **{'Tested with JATOS versions': '3.10.1'})
        self.assertEqual(study['distribution'], {'type': 'git', 'url': 'https://example.org/task'})
        self.assertEqual(study['sourceUrl'], 'https://example.org/task')
        self.assertNotIn('minJatosVersion', study)
        self.assertEqual(study['testedWithJatosVersions'], ['3.10.1'])

    def test_explicit_git_source_takes_precedence(self):
        source = 'https://example.org/browse/task'
        study = self.submit(git='https://example.org/task.git', **{'Source code URL': source})
        self.assertEqual(study['sourceUrl'], source)

    def test_archive_source(self):
        source = 'https://example.org/task'
        study = self.submit(archive='https://example.org/task.zip', **{'Source code URL': source})
        self.assertEqual(study['sourceUrl'], source)

    def test_description_at_limit(self):
        description = 'a' * 500
        study = self.submit(git='https://example.org/task', **{'Short description': description})
        self.assertEqual(study['description'], description)

    def test_invalid_submissions_leave_no_entry(self):
        for fields in [
            {'git': 'https://example.org/task', 'Short description': 'a' * 501},
            {'git': 'https://example.org/task', 'Study version': '1.2.3'},
            {'archive': 'https://example.org/task.zip#download'},
            {'archive': 'https://example.org/task.jzip', 'Git branch or tag': 'main'},
            {'archive': 'http://example.org/task.zip'},
            {'git': 'https://example.org/task', 'Screenshot URL': 'http://example.org/task.png'},
            {'git': 'http://example.org/task'},
            {'git': 'https://user@example.org/task'},
            {'git': 'https://example.org/task', 'Tested with JATOS versions': '3.10.1, 3.1'},
            {'git': 'https://example.org/task', 'Git branch, tag or commit SHA': '0' * 40},
            {'git': 'https://example.org/task', 'Git branch or tag': 'main~1'},
        ]:
            with self.subTest(fields=fields):
                with self.assertRaises(ValueError):
                    self.submit(**fields)
                self.assertEqual(build_feed.entry_paths(), [])
