import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from framecraft.project import create
from framecraft.pipeline import check


class SvgResourcesTest(unittest.TestCase):
    def test_inline_gradient_is_resolved_in_the_document(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create('svg-film', 'SVG', destination=Path(directory)/'film')
            (project.directory/'index.html').write_text('<svg><defs><linearGradient id="sky"/></defs><rect fill="url(#sky)"/></svg>')
            result = SimpleNamespace(returncode=0, stdout='{"ok":true,"browserSkipped":false}', stderr='')
            with patch('framecraft.pipeline.configure_browser'), patch('framecraft.pipeline.subprocess.run', return_value=result) as runner:
                check(project)
                runner.assert_called_once()

    def test_missing_gradient_is_rejected_before_browser_check(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create('svg-film', 'SVG', destination=Path(directory)/'film')
            (project.directory/'index.html').write_text('<svg><rect fill="url(#missing)"/></svg>')
            with patch('framecraft.pipeline.configure_browser'), patch('framecraft.pipeline.subprocess.run') as runner:
                with self.assertRaisesRegex(RuntimeError, 'Missing local SVG resource'):
                    check(project)
                runner.assert_not_called()

    def test_svg_fragment_support_does_not_allow_remote_resources(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create('svg-film', 'SVG', destination=Path(directory)/'film')
            (project.directory/'index.html').write_text('<svg><image src="https://example.invalid/image.png"/></svg>')
            with patch('framecraft.pipeline.configure_browser'), patch('framecraft.pipeline.subprocess.run') as runner:
                with self.assertRaisesRegex(RuntimeError, 'Missing or nonlocal runtime resource'):
                    check(project)
                runner.assert_not_called()
