"""Speech/display separation with real local audio fixtures, without online TTS."""
import asyncio
import contextlib
import hashlib
import json
import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from framecraft import audio
from framecraft.project import load, save


class PronunciationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.fixture.cleanup)
        tone = Path(cls.fixture.name)/'tone.mp3'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i',
                        'sine=frequency=440:sample_rate=48000:duration=0.15', str(tone)], check=True)
        cls.tone = tone.read_bytes()

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.config = {'title':'配音回归', 'voice':'zh-CN-XiaoxiaoNeural', 'rate':'+3%',
                       'pitch':'+0Hz', 'fps':24, 'width':640, 'height':360,
                       'lead':0.01, 'gap':0.02, 'tail':0.03, 'narration':True,
                       'lines':['普通文字。', {'text':'一行命令。', 'say':'一航命令。'},
                                {'text':'默认读原文。'}]}

    def produce(self, offline=False):
        save(self.root/'script.json', self.config)
        with contextlib.redirect_stdout(io.StringIO()):
            asyncio.run(audio.produce(self.root, offline=offline))

    def seed(self):
        async def save_tone(destination):
            Path(destination).write_bytes(self.tone)
        with patch.object(audio.edge_tts, 'Communicate') as communicate:
            communicate.return_value.save = AsyncMock(side_effect=save_tone)
            self.produce()
            return [call.args[0] for call in communicate.call_args_list]

    def test_online_adapter_receives_spoken_text_but_timeline_uses_display_text(self):
        self.assertEqual(self.seed(), ['普通文字。', '一航命令。', '默认读原文。'])
        timeline = load(self.root/'timeline.json')
        self.assertEqual([cue['text'] for cue in timeline['cues']],
                         ['普通文字。', '一行命令。', '默认读原文。'])
        cache = load(self.root/'assets/voice-cache.json')
        for index, spoken in enumerate(['普通文字。', '一航命令。', '默认读原文。'], 1):
            self.assertEqual(cache[f'voice-{index:02}.mp3']['signature'],
                             audio.signature(spoken, self.config))

    def test_display_edit_reuses_explicit_spoken_cache_offline(self):
        self.seed()
        before = {p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in (self.root/'assets').glob('voice-*.mp3')}
        self.config['lines'][1]['text'] = '修改后的显示文字。'
        with patch.object(audio.edge_tts, 'Communicate') as communicate:
            self.produce(offline=True)
            communicate.assert_not_called()
        after = {p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in (self.root/'assets').glob('voice-*.mp3')}
        self.assertEqual(before, after)
        self.assertEqual(load(self.root/'timeline.json')['cues'][1]['text'], '修改后的显示文字。')

    def test_spoken_edit_refuses_stale_cache_before_overwriting_outputs(self):
        self.seed()
        before = {name:(self.root/name).read_bytes() for name in
                  ['timeline.json', 'assets/narration.wav', 'assets/voice-cache.json']}
        self.config['lines'][1]['say'] = '新的发音文字。'
        with self.assertRaisesRegex(RuntimeError, 'offline cache'):
            self.produce(offline=True)
        for name, data in before.items():
            self.assertEqual((self.root/name).read_bytes(), data)

    def test_legacy_string_cache_is_reused_by_equivalent_structured_line(self):
        self.seed()
        self.config['lines'][0] = {'text':'普通文字。'}
        with patch.object(audio.edge_tts, 'Communicate') as communicate:
            self.produce(offline=True)
            communicate.assert_not_called()
        self.assertEqual(load(self.root/'timeline.json')['cues'][0]['text'], '普通文字。')

    def test_invalid_lines_fail_before_creating_derived_assets(self):
        for lines in ('不是列表', [], [42], [{'say':'没有显示文字'}], [{'text':' '}],
                      [{'text':'原文', 'say':None}], [{'text':'原文', 'say':''}],
                      [{'text':'原文', 'say':7}]):
            with self.subTest(lines=lines):
                self.config['lines'] = lines
                with self.assertRaises(ValueError):
                    self.produce(offline=True)
                self.assertFalse((self.root/'assets').exists())
