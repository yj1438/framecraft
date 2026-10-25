"""First-use commands must work without any personal video or upstream checkout."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from framecraft import cli, environment, project


class BootstrapTest(unittest.TestCase):
    def test_bare_setup_and_doctor_do_not_resolve_a_video(self):
        for action in ('setup', 'doctor'):
            with self.subTest(action=action), patch('sys.argv', ['framecraft', action]), \
                    patch.object(cli, 'find') as find, patch.object(cli, 'doctor') as doctor, \
                    patch.object(cli, 'prepare_local_compatibility'), patch.object(cli.pipeline, 'run'):
                cli.main()
                find.assert_not_called()
                doctor.assert_called_once_with(())

    def test_explicit_doctor_still_checks_the_selected_project(self):
        with patch('sys.argv', ['framecraft', 'doctor', '--video', 'sample']), \
                patch.object(cli, 'find') as find, patch.object(cli, 'doctor') as doctor:
            find.return_value.config = {'toolkits': ['huashu-art-motion', 'hyperframes']}
            cli.main()
            find.assert_called_once_with('sample')
            doctor.assert_called_once_with(['huashu-art-motion', 'hyperframes'])

    def test_no_default_explains_how_to_create_or_select_a_video(self):
        with tempfile.TemporaryDirectory() as temporary, patch.object(project, 'ROOT', Path(temporary)):
            project.save(Path(temporary)/'framecraft.json', {'default_video': None})
            with self.assertRaisesRegex(ValueError, 'Specify --video'):
                project.find()

    def test_hyperframes_runtime_does_not_require_an_upstream_source_checkout(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            runtime = root/'node_modules/hyperframes/bin/hyperframes.mjs'
            runtime.parent.mkdir(parents=True)
            runtime.write_text('', encoding='utf-8')
            project.save(runtime.parents[1]/'package.json', {'version': '0.8.170'})
            with patch.object(environment, 'ROOT', root), patch.object(environment, 'HF', runtime), \
                    patch.object(environment, 'configure_browser'), patch.object(environment, 'configure'), \
                    patch.object(environment, 'browser_path', return_value=root/'browser'), \
                    patch.object(environment.shutil, 'which', return_value='installed'), \
                    patch.object(environment.subprocess, 'check_output', return_value='v22.23.1'):
                environment.doctor(['hyperframes'])
                with self.assertRaisesRegex(RuntimeError, 'Submodule huashu-art-motion missing'):
                    environment.doctor(['huashu-art-motion'])
