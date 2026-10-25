"""The public guard must reject private files even after a later deletion."""
import contextlib
import importlib.util
import io
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('public_guard', ROOT/'scripts/check_public.py')
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


class PublicGuardTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.previous_root = guard.ROOT
        guard.ROOT = self.root
        self.addCleanup(setattr, guard, 'ROOT', self.previous_root)
        self.git('init', '-b', 'main')
        (self.root/'.gitmodules').write_text('', encoding='utf-8')
        (self.root/'README.md').write_text('Public project\n', encoding='utf-8')
        self.commit('Public root')

    def git(self, *args):
        return subprocess.run(['git', '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                               *args], cwd=self.root, check=True, capture_output=True)

    def commit(self, message):
        self.git('add', '-A')
        self.git('commit', '-m', message)

    def check(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            result = guard.main()
        return result, output.getvalue()

    def test_clean_public_root_passes(self):
        self.assertEqual(self.check()[0], 0)

    def test_large_text_token_is_rejected_in_index_and_deleted_history(self):
        document = self.root/'docs/large.txt'
        document.parent.mkdir()
        # Deliberately synthetic; never print the matching value.
        token = 'ghp_'+'A'*36
        document.write_text('x'*(3*1024*1024)+'\n'+token, encoding='utf-8')
        self.git('add', 'docs/large.txt')
        result, output = self.check()
        self.assertEqual(result, 1)
        self.assertIn('Possible token/private key', output)
        self.assertNotIn(token, output)
        self.commit('Large text containing a synthetic credential')
        document.unlink()
        self.commit('Delete the unsafe text')
        result, output = self.check()
        self.assertEqual(result, 1)
        self.assertIn('Possible token/private key', output)
        self.assertNotIn(token, output)

    def test_deleted_personal_content_is_still_rejected_from_history(self):
        video = self.root/'videos/personal/script.json'
        video.parent.mkdir(parents=True)
        video.write_text('{}', encoding='utf-8')
        self.commit('Private content accidentally added')
        video.unlink()
        self.commit('Remove private content from tip')
        result, output = self.check()
        self.assertEqual(result, 1)
        self.assertIn('videos/personal/script.json', output)
