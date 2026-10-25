"""Framework equality includes working changes while excluding personal configuration."""
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('framework_check', ROOT/'scripts/check_framework.py')
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class FrameworkCheckTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        old = checker.ROOT
        checker.ROOT = self.root
        self.addCleanup(setattr, checker, 'ROOT', old)
        self.git('init', '-b', 'main')
        (self.root/'src/framecraft').mkdir(parents=True)
        (self.root/'src/framecraft/sample.py').write_text('value = 1\n', encoding='utf-8')
        (self.root/'framecraft.json').write_text('{}', encoding='utf-8')
        self.git('add', '-A')
        self.git('commit', '-m', 'Framework baseline')

    def git(self, *args):
        return subprocess.run(['git', '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                               *args], cwd=self.root, check=True, capture_output=True)

    def test_personal_configuration_and_video_files_do_not_change_equality(self):
        (self.root/'framecraft.json').write_text('{"default_video":"personal"}', encoding='utf-8')
        (self.root/'videos/personal').mkdir(parents=True)
        (self.root/'videos/personal/script.json').write_text('{}', encoding='utf-8')
        self.assertTrue(checker.compare('main')['ok'])

    def test_modified_and_untracked_framework_files_are_detected(self):
        (self.root/'src/framecraft/sample.py').write_text('value = 2\n', encoding='utf-8')
        (self.root/'src/framecraft/extra.py').write_text('extra = True\n', encoding='utf-8')
        report = checker.compare('main')
        self.assertFalse(report['ok'])
        self.assertEqual({item['path'] for item in report['differences']},
                         {'src/framecraft/sample.py', 'src/framecraft/extra.py'})

    def test_deleted_working_file_is_detected(self):
        (self.root/'src/framecraft/sample.py').unlink()
        report = checker.compare('main')
        self.assertFalse(report['ok'])
        self.assertEqual(report['differences'][0]['status'], 'missing working file')
