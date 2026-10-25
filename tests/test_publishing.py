"""Direct publication files and delivery integrity, without a duplicate source tree."""
import hashlib
import struct
import tempfile
import unittest
import zlib
from pathlib import Path
from framecraft.pipeline import package, provenance, publishing_files
from framecraft.project import create, save, load


def png(width, height):
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    return (b'\x89PNG\r\n\x1a\n'
            + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress((b'\0' + b'\x17\x6b\x70' * width) * height))
            + chunk(b'IEND', b''))


class PublishingTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.project = create('publish-film', '发布验证', destination=Path(self.temporary.name)/'film')
        self.root = self.project.output.parent
        self.root.mkdir()
        (self.root/'title.txt').write_text('跨Agent协作\n', encoding='utf-8')
        (self.root/'description.txt').write_text('仅用于验证交付流程的测试文案。\n', encoding='utf-8')
        (self.root/'cover-4x3.png').write_bytes(png(4, 3))
        (self.root/'cover-16x9.png').write_bytes(png(16, 9))

    def test_missing_text_or_cover_names_required_file(self):
        for name in ('title.txt', 'description.txt', 'cover-4x3.png', 'cover-16x9.png'):
            with self.subTest(name=name):
                path = self.root/name
                data = path.read_bytes()
                path.unlink()
                with self.assertRaisesRegex(ValueError, 'title.txt|description.txt|4:3|16:9'):
                    publishing_files(self.project)
                path.write_bytes(data)

    def test_empty_and_overlong_text_is_rejected(self):
        for name, value in (('title.txt', ' '), ('title.txt', 'x'*21), ('description.txt', 'x'*101)):
            with self.subTest(name=name, value=value):
                path = self.root/name
                old = path.read_bytes()
                path.write_text(value, encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'must contain'):
                    publishing_files(self.project)
                path.write_bytes(old)

    def test_optional_notes_support_explicit_character_limits(self):
        (self.root/'title.txt').write_text('x'*21, encoding='utf-8')
        save(self.project.qa/'publication.json', {'limits': {'title': 30}})
        self.assertEqual(publishing_files(self.project)['title'], 'x'*21)

    def test_invalid_limits_are_rejected(self):
        for notes in ([], {'limits': []}, {'limits': {'title': True}}, {'limits': {'title': 0}}):
            save(self.project.qa/'publication.json', notes)
            with self.assertRaises(ValueError):
                publishing_files(self.project)

    def test_duplicate_cover_ratio_is_rejected(self):
        (self.root/'cover-4x3.jpg').write_bytes(png(4, 3))
        with self.assertRaisesRegex(ValueError, 'exactly one 4:3'):
            publishing_files(self.project)

    def test_actual_image_ratio_is_checked(self):
        (self.root/'cover-16x9.png').write_bytes(png(4, 3))
        with self.assertRaisesRegex(ValueError, 'exact 16:9'):
            publishing_files(self.project)

    def prepare_package(self):
        # Dummy media only here; actual decoding is covered by production_smoke.
        self.project.output.write_bytes(b'unit-test-media')
        (self.root/'captions.srt').write_text('test captions', encoding='utf-8')
        provenance(self.project, 'draft', self.project.output)

    def test_delivery_has_seven_files_without_another_publication_directory(self):
        self.prepare_package()
        before = {p.name:p.read_bytes() for p in self.root.iterdir()}
        package(self.project)
        expected = {'publish-film.mp4', 'script.txt', 'captions.srt', 'title.txt',
                    'description.txt', 'cover-4x3.png', 'cover-16x9.png'}
        self.assertEqual({p.name for p in self.root.iterdir()}, expected)
        self.assertFalse((self.project.directory/'publishing').exists())
        record = load(self.project.qa/'delivery.json')
        self.assertEqual(set(record['files_sha256']), expected)
        for name, digest in record['files_sha256'].items():
            self.assertEqual(hashlib.sha256((self.root/name).read_bytes()).hexdigest(), digest)
        for name, data in before.items():
            self.assertEqual((self.root/name).read_bytes(), data)
        (self.root/'title.txt').write_text('更新后的标题\n', encoding='utf-8')
        package(self.project)
        self.assertEqual((self.root/'title.txt').read_text(encoding='utf-8'), '更新后的标题\n')

    def test_invalid_publication_does_not_rewrite_any_outputs(self):
        self.prepare_package()
        (self.root/'title.txt').write_text(' ', encoding='utf-8')
        before = {p.name:p.read_bytes() for p in self.root.iterdir()}
        with self.assertRaises(ValueError):
            package(self.project)
        self.assertEqual({p.name:p.read_bytes() for p in self.root.iterdir()}, before)

    def test_script_exports_display_text_without_pronunciation_substitutions(self):
        script = load(self.project.directory/'script.json')
        script['lines'] = ['普通文字。', {'text':'一行命令。', 'say':'一航命令。'}, {'text':'没有发音覆盖。'}]
        save(self.project.directory/'script.json', script)
        self.prepare_package()
        package(self.project)
        self.assertEqual((self.root/'script.txt').read_text(encoding='utf-8'),
                         '普通文字。\n一行命令。\n没有发音覆盖。\n')

    def test_edited_subtitles_are_rejected(self):
        self.prepare_package()
        (self.root/'captions.srt').write_text('stale edited captions', encoding='utf-8')
        with self.assertRaisesRegex(RuntimeError, 'Captions changed since render'):
            package(self.project)

    def test_intermediates_are_not_silently_delivered(self):
        self.prepare_package()
        (self.root/'extra-raw.mp4').write_bytes(b'intermediate')
        with self.assertRaisesRegex(RuntimeError, 'Non-deliverable files'):
            package(self.project)
