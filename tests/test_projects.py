import tempfile
import unittest
import hashlib
from datetime import date
from pathlib import Path
from framecraft.project import Project,create,valid_slug,save,load
from framecraft.pipeline import package,project_inputs,production_code


class ProjectsTest(unittest.TestCase):
    def test_new_project_has_independent_identity_and_portrait_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            project=create('sample-film','测试短片',portrait=True,narration=False,destination=Path(directory)/'film')
            self.assertEqual(project.config['profile'],{'width':720,'height':1280,'fps':24})
            self.assertEqual(project.output.name,'sample-film.mp4')
            script=load(project.directory/'script.json')
            self.assertFalse(script['narration'])
            self.assertEqual(script['width'],720)
            self.assertTrue((project.directory/'docs'/f'{date.today().isoformat()}-brief.md').is_file())
            self.assertFalse((project.directory/'docs/brief.md').exists())
            readme = (project.directory/'README.md').read_text(encoding='utf-8')
            self.assertIn('# 测试短片', readme)
            self.assertIn('--video sample-film', readme)
            self.assertIn(f'videos/sample-film/docs/{date.today().isoformat()}-brief.md', readme)
            self.assertNotIn('{{', readme)
            with self.assertRaises(ValueError):create('sample-film','覆盖',destination=project.directory)

    def test_portable_slug_and_output_paths_cannot_escape(self):
        for name in ('../escape','a/b','CON','con','com1','x\\y'):
            with self.assertRaises(ValueError):valid_slug(name)
        with tempfile.TemporaryDirectory() as directory:
            project=create('safe-film','安全路径',destination=Path(directory)/'film')
            config=load(project.directory/'project.json')
            config['outputs']['video']='../other-project.mp4'
            save(project.directory/'project.json',config)
            with self.assertRaises(ValueError):Project.read(project.directory)

    def test_unknown_toolkit_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            project=create('test-film','工具选择',destination=Path(directory)/'film')
            config=load(project.directory/'project.json');config['toolkits']=['not-installed']
            save(project.directory/'project.json',config)
            with self.assertRaises(ValueError):Project.read(project.directory)

    def test_renderer_cannot_be_omitted_from_recorded_tools(self):
        with tempfile.TemporaryDirectory() as directory:
            project=create('test-film','工具记录',destination=Path(directory)/'film')
            config=load(project.directory/'project.json');config['toolkits']=['huashu-art-motion']
            save(project.directory/'project.json',config)
            with self.assertRaisesRegex(ValueError,'renderer must be declared'):Project.read(project.directory)

    def test_delivery_rejects_project_edited_after_render(self):
        with tempfile.TemporaryDirectory() as directory:
            project=create('delivery-film','交付检查',destination=Path(directory)/'film')
            project.output.parent.mkdir();project.output.write_bytes(b'previous-output')
            record={'inputs_sha256':project_inputs(project),'production_code_sha256':production_code(),'output_sha256':hashlib.sha256(project.output.read_bytes()).hexdigest()}
            save(project.qa/'production.json',record)
            config=load(project.directory/'script.json');config['lines'][0]='改稿后的内容'
            save(project.directory/'script.json',config)
            with self.assertRaisesRegex(RuntimeError,'changed since render'):package(project)
