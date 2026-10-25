"""Discovery and validation of independent video projects."""
from dataclasses import dataclass
from datetime import date
import json
import re
import shutil
from pathlib import Path
from .environment import ROOT


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def valid_slug(value):
    if not re.fullmatch(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*', value) or len(value) > 64 or value in {'con','prn','aux','nul',*[f'com{i}' for i in range(1,10)],*[f'lpt{i}' for i in range(1,10)]}:
        raise ValueError('Video id must be a portable lowercase slug, e.g. product-intro')
    return value


@dataclass
class Project:
    directory: Path
    config: dict

    @classmethod
    def read(cls, directory):
        directory = Path(directory).resolve()
        config = load(directory / 'project.json')
        valid_slug(config['id'])
        if config.get('schema_version') != 1 or config.get('renderer') != 'hyperframes':
            raise ValueError('Unsupported project schema or renderer')
        profile = config['profile']
        if any(type(profile.get(key)) is not int or profile[key] <= 0 for key in ('width','height','fps')) or profile['width'] % 2 or profile['height'] % 2:
            raise ValueError('Profile requires positive integer dimensions (even) and FPS')
        if not isinstance(config.get('toolkits'), list) or not config['toolkits']:
            raise ValueError('Project must declare selected toolkits')
        registry = load(ROOT / 'toolkits/registry.json')
        if any(name not in registry for name in config['toolkits']):
            raise ValueError('Project declares an unknown toolkit')
        if 'hyperframes' not in config['toolkits']:
            raise ValueError('The HyperFrames renderer must be declared in selected toolkits')
        instance = cls(directory, config)
        for name in ('build_hook', 'entry'):
            if name == 'build_hook' and not instance.path(config[name]).is_file():
                raise ValueError(f'Missing project input: {name}')
        for name in ('video', 'captions'):
            instance.path(config['outputs'][name])
        return instance

    def path(self, relative):
        value = Path(relative)
        if value.is_absolute() or '..' in value.parts:
            raise ValueError('Project paths must be relative without parent traversal')
        result = (self.directory / value).resolve()
        if not result.is_relative_to(self.directory):
            raise ValueError('Project path escapes through a link')
        return result

    @property
    def id(self):
        return self.config['id']

    @property
    def qa(self):
        return self.directory / 'qa'

    @property
    def output(self):
        return self.path(self.config['outputs']['video'])


def find(video=None):
    video = video or load(ROOT / 'framecraft.json').get('default_video')
    if not video:
        raise ValueError('Specify --video <id> or set default_video in framecraft.json; create a project with npm run new first')
    video = valid_slug(video)
    location = (ROOT / 'videos' / video).resolve()
    if not location.is_relative_to(ROOT / 'videos'):
        raise ValueError('Video directory escapes workspace')
    return Project.read(location)


def discover():
    return [Project.read(path.parent) for path in sorted((ROOT / 'videos').glob('*/project.json'))]


def create(slug, title, portrait=False, narration=True, destination=None):
    valid_slug(slug)
    destination = Path(destination or ROOT / 'videos' / slug).resolve()
    if destination.exists():
        raise ValueError('Refuse to overwrite an existing video directory')
    shutil.copytree(ROOT / 'templates/explainer', destination)
    brief = destination / 'docs' / 'brief.md'
    brief_name = f'{date.today().isoformat()}-brief.md'
    if brief.is_file():
        brief.replace(destination / 'docs' / brief_name)
    config = load(destination / 'project.json')
    config.update(id=slug, title=title)
    if portrait:
        config['profile'].update(width=720, height=1280)
    config['outputs'] = {'video': f'out/{slug}.mp4', 'captions': 'out/captions.srt'}
    save(destination / 'project.json', config)
    script = load(destination / 'script.json')
    script.update(title=title, narration=narration, **config['profile'])
    save(destination / 'script.json', script)
    readme = destination / 'README.md'
    text = readme.read_text(encoding='utf-8')
    for key, value in (('title', title), ('video_id', slug), ('brief_file', brief_name)):
        text = text.replace('{{'+key+'}}', value)
    readme.write_text(text, encoding='utf-8')
    return Project.read(destination)
