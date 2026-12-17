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

    def submit(self, kind, url, **extra):
        fields = {
            'Study title': 'Example', 'Authors': 'Author', 'License': 'MIT',
            'Short description': 'A test study', 'Distribution': kind,
            'Distribution URL': url, **extra,
        }
        body = '\n'.join(f'### {key}\n\n{value}\n' for key, value in fields.items())
        entry = submission.prepare({'number': 1, 'body': body})
        submission.add_entry(entry)
        output = self.root / 'studies.json'
        build_feed.build_feed(output)
        feed = json.loads(output.read_text())
        self.assertEqual(feed['schemaVersion'], 2)
        return feed['studies'][0]

    def test_archive_without_versions(self):
        url = 'https://example.org/task.jzip'
        study = self.submit('Archive', url, **{'Minimum JATOS version': '_No response_'})
        self.assertEqual(study['distribution'], {'type': 'archive', 'url': url})
        self.assertNotIn('minJatosVersion', study)
        self.assertNotIn('testedWithJatosVersion', study)

    def test_git_tag_and_versions(self):
        url = 'https://example.org/task.git'
        study = self.submit('Git', url, **{
            'Git branch or tag': 'v1', 'Minimum JATOS version': '3.6.1',
            'Tested with JATOS version': '3.10.1',
        })
        self.assertEqual(study['distribution'], {'type': 'git', 'url': url, 'ref': 'v1'})
        self.assertEqual(study['minJatosVersion'], '3.6.1')
        self.assertEqual(study['testedWithJatosVersion'], '3.10.1')
        with self.assertRaisesRegex(ValueError, 'already listed'):
            self.submit('Git', 'https://example.org/task', **{'Git branch or tag': 'v1'})

    def test_git_default_branch_with_only_tested_version(self):
        study = self.submit('Git', 'https://example.org/task',
                            **{'Tested with JATOS version': '3.10.1'})
        self.assertNotIn('ref', study['distribution'])
        self.assertNotIn('minJatosVersion', study)
        self.assertEqual(study['testedWithJatosVersion'], '3.10.1')

    def test_invalid_submissions_leave_no_entry(self):
        for kind, url, extra in [
            ('Archive', 'https://example.org/task.zip', {}),
            ('Archive', 'https://example.org/task.jzip', {'Git branch or tag': 'main'}),
            ('Git', 'http://example.org/task', {}),
            ('Git', 'https://user@example.org/task', {}),
            ('Git', 'https://example.org/task', {'Tested with JATOS version': '3.1'}),
            ('Git', 'https://example.org/task', {'Git branch or tag': 'a' * 40}),
            ('Git', 'https://example.org/task', {'Git branch or tag': 'main~1'}),
            ('Other', 'https://example.org/task', {}),
        ]:
            with self.subTest(kind=kind, url=url, extra=extra):
                with self.assertRaises(ValueError):
                    self.submit(kind, url, **extra)
                self.assertEqual(build_feed.entry_paths(), [])
