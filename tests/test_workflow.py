"""Regression tests for shared narration cache and offline refusal, without online services."""
import asyncio
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from framecraft import audio

ROOT = Path(__file__).resolve().parents[1]


def base_config():
    return {'title': '测试工程', 'voice': 'zh-CN-XiaoxiaoNeural', 'rate': '+3%', 'pitch': '+0Hz',
            'fps': 24, 'width': 1280, 'height': 720, 'lead': 0.6, 'gap': 0.22, 'tail': 1.0,
            'narration': True, 'lines': ['第一句。', '第二句。', '第三句。']}


class WorkflowTests(unittest.TestCase):
    def test_edited_narration_or_voice_invalidates_cache(self):
        config = {'voice': 'zh-CN-XiaoxiaoNeural', 'rate': '+3%', 'pitch': '+0Hz'}
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'voice.mp3'
            path.write_bytes(b'original-audio')
            entry = {'signature': audio.signature('原文', config), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
            self.assertTrue(audio.cache_valid(path, entry, audio.signature('原文', config)))
            self.assertFalse(audio.cache_valid(path, entry, audio.signature('修改后的文稿', config)))
            self.assertFalse(audio.cache_valid(path, entry, audio.signature('原文', {**config, 'voice': 'another-voice'})))
            path.write_bytes(b'corrupt')
            self.assertFalse(audio.cache_valid(path, entry, audio.signature('原文', config)))

    def test_offline_edit_fails_before_overwriting_derived_outputs(self):
        config = base_config()
        config['lines'][0] = '修改了原始配音文稿。'
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary)
            assets = project / 'assets'
            assets.mkdir()
            (project / 'script.json').write_text(json.dumps(config, ensure_ascii=False), encoding='utf-8')
            (project / 'timeline.json').write_text('previous-good-timeline', encoding='utf-8')
            with self.assertRaisesRegex(RuntimeError, 'offline cache'):
                asyncio.run(audio.produce(project, offline=True))
            self.assertEqual((project / 'timeline.json').read_text(), 'previous-good-timeline')
            self.assertFalse((assets / 'narration.wav').exists())


if __name__ == '__main__':
    unittest.main()
