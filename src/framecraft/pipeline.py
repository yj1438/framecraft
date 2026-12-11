"""Shared build/check/render/delivery stages; creative work belongs to projects."""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from . import __version__
from .environment import ROOT, HF, configure, configure_browser, doctor
from .project import load, save
from .toolkits import status


def run(args, cwd=ROOT, log=None):
    configure()
    print('>', ' '.join(str(a) for a in args), flush=True)
    if log:
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open('w', encoding='utf-8') as stream:
            result = subprocess.run([str(a) for a in args], cwd=cwd, stdout=stream, stderr=subprocess.STDOUT)
        if result.returncode:
            print(log.read_text(encoding='utf-8', errors='replace')[-6000:], file=sys.stderr)
            raise RuntimeError(f'Command failed ({result.returncode}); see {log}')
    else:
        subprocess.run([str(a) for a in args], cwd=cwd, check=True)


def probe(path):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)], text=True, encoding='utf-8'))


def build(project, offline=False):
    doctor(project.config['toolkits'])
    if (project.directory/'script.json').exists():
        config=load(project.directory/'script.json')
        if any(config.get(k)!=project.config['profile'][k] for k in ('width','height','fps')):
            raise ValueError('script.json and project.json profiles must agree')
    args = [sys.executable, '-B', project.path(project.config['build_hook'])]
    if offline:
        args.append('--offline')
    run(args, cwd=project.directory, log=project.qa / 'build.log')
    timeline = load(project.directory / 'timeline.json')
    if timeline['duration'] <= 0 or timeline['fps'] != project.config['profile']['fps']:
        raise ValueError('Build output disagrees with the project profile')
    print('Built:', project.id, flush=True)


def check(project):
    configure_browser()
    html = project.path(project.config['entry']).read_text(encoding='utf-8')
    for pair in re.findall(r'(?:src=["\']([^"\']+)["\']|url\(["\']?([^\)"\']+))',html):
        reference = next(value for value in pair if value)
        if reference.startswith('#'):
            if not re.search(r'\bid=["\']' + re.escape(reference[1:]) + r'["\']', html):
                raise RuntimeError('Missing local SVG resource: ' + reference)
            continue
        path = (project.directory / reference).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():
            raise RuntimeError('Missing or nonlocal runtime resource: ' + reference)
    result = subprocess.run(['node',str(HF),'check','--json'], cwd=project.directory, text=True, encoding='utf-8', capture_output=True)
    project.qa.mkdir(exist_ok=True)
    (project.qa / 'check.stderr.log').write_text(result.stderr, encoding='utf-8')
    try:
        report = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        (project.qa / 'check.stdout.log').write_text(result.stdout, encoding='utf-8')
        raise RuntimeError('Check returned invalid JSON; see qa/check.stdout.log') from error
    save(project.qa / 'check.json',report)
    if result.returncode or not report.get('ok') or report.get('browserSkipped'):
        raise RuntimeError('Check failed or browser skipped; see qa/check.json')
    print('Check passed:', project.id, flush=True)


def verify(project, output=None):
    output = output or project.output
    info = probe(output)
    save(project.qa / 'final-probe.json',info)
    video = next((s for s in info['streams'] if s['codec_type']=='video'),None)
    audio = next((s for s in info['streams'] if s['codec_type']=='audio'),None)
    profile = project.config['profile']
    if video is None or audio is None:
        raise RuntimeError('Both video and audio streams are required')
    n,d = map(int,video['r_frame_rate'].split('/'))
    duration = load(project.directory / 'timeline.json')['duration']
    if (video['width'],video['height'],n/d)!=(profile['width'],profile['height'],profile['fps']):
        raise RuntimeError('Unexpected output dimensions or FPS')
    if audio['channels']!=2 or int(audio['sample_rate'])!=48000 or abs(float(info['format']['duration'])-duration)>.15:
        raise RuntimeError('Unexpected audio format or duration')
    run(['ffmpeg','-v','error','-i',output,'-f','null','-'],log=project.qa/'decode.log')
    run(['ffmpeg','-v','error','-y','-i',output,'-vf',f'fps=1/{duration/6},scale=640:360:force_original_aspect_ratio=decrease,pad=640:360:(ow-iw)/2:(oh-ih)/2,tile=3x2','-frames:v','1',project.qa/'final-contact-sheet.jpg'],log=project.qa/'contact.log')
    run(['ffmpeg','-hide_banner','-i',output,'-af','loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json','-f','null','-'],log=project.qa/'audio-analysis.log')
    report = {'output':project.config['outputs']['video'],'duration':float(info['format']['duration']),**profile,'video_codec':video['codec_name'],'audio_codec':audio['codec_name'],'audio_channels':audio['channels'],'full_decode':'passed','human_listening':'not performed','visual_review':'contact sheet generated; review separately'}
    save(project.qa/'verification.json',report)
    return report


def project_inputs(project):
    inputs = {}
    for path in sorted(project.directory.rglob('*')):
        parts = path.relative_to(project.directory).parts
        if path.is_file() and parts[0] not in {'out','qa','publishing','.cache','.hyperframes','.thumbnails','.waveform-cache'} and '__pycache__' not in parts:
            inputs[path.relative_to(project.directory).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return inputs


def production_code():
    return {path.relative_to(ROOT).as_posix():hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted((ROOT/'src/framecraft').glob('*.py'))}


def provenance(project,quality,output):
    save(project.qa/'production.json',{'framecraft_version':__version__,'project':project.id,'quality':quality,'toolkits':status(project.config['toolkits']),'inputs_sha256':project_inputs(project),'production_code_sha256':production_code(),'output_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'captions_sha256':hashlib.sha256(project.path(project.config['outputs']['captions']).read_bytes()).hexdigest(),'package_lock_sha256':hashlib.sha256((ROOT/'package-lock.json').read_bytes()).hexdigest(),'uv_lock_sha256':hashlib.sha256((ROOT/'uv.lock').read_bytes()).hexdigest()})


def render(project,offline=False,quality='draft'):
    build(project,offline)
    check(project)
    output = project.output
    output.parent.mkdir(parents=True,exist_ok=True)
    work = project.path('.cache/render')
    work.mkdir(parents=True, exist_ok=True)
    raw = work/(output.stem+'-raw.mp4')
    run(['node',HF,'render','--fps',str(project.config['profile']['fps']),'--quality',quality,'--output',raw],cwd=project.directory,log=project.qa/'render.log')
    pending = work/(output.stem+'.pending.mp4')
    duration = load(project.directory/'timeline.json')['duration']
    run(['ffmpeg','-v','error','-y','-i',raw,'-map','0:v:0','-map','0:a:0','-c:v','copy','-af','loudnorm=I=-16:TP=-1.5:LRA=11','-ar','48000','-ac','2','-c:a','aac','-b:a','192k','-t',str(duration),'-movflags','+faststart',pending],log=project.qa/'audio-final.log')
    report = verify(project,pending)
    report['check'] = 'passed'
    save(project.qa/'verification.json',report)
    provenance(project,quality,pending)
    pending.replace(output)
    print('Rendered and verified:',output,flush=True)


def publishing_files(project):
    """Validate the actual publication files in out/; there is no second source copy."""
    root = project.output.parent
    notes = project.qa/'publication.json'
    metadata = load(notes) if notes.exists() else {}
    if not isinstance(metadata, dict) or not isinstance(metadata.get('limits', {}), dict):
        raise ValueError('Publication notes and limits must be JSON objects')
    result = {}
    for name, key, default in (('title.txt', 'title', 20), ('description.txt', 'introduction', 100)):
        path = root/name
        if not path.is_file():
            raise ValueError('Missing publication file: '+name)
        value = path.read_text(encoding='utf-8-sig').strip()
        limit = metadata.get('limits', {}).get(key, default)
        if type(limit) is not int or limit <= 0:
            raise ValueError('Invalid publishing limit: '+key)
        if not value or len(value) > limit:
            raise ValueError(f'Publication {key} must contain 1..{limit} characters')
        result[key] = value
    covers = {}
    for ratio, a, b in (('4:3', 4, 3), ('16:9', 16, 9)):
        stem = 'cover-'+ratio.replace(':', 'x')
        candidates = [p for p in root.iterdir() if p.stem == stem and p.suffix.lower() in {'.png', '.jpg', '.jpeg', '.webp'}]
        if len(candidates) != 1:
            raise ValueError(f'Publication requires exactly one {ratio} cover ({stem}.png/jpg/webp)')
        path = candidates[0]
        if not path.is_file() or path.is_symlink() or path.resolve().parent != root.resolve():
            raise ValueError('Cover must be a local file: '+path.name)
        info = probe(path)
        video = next((s for s in info['streams'] if s['codec_type'] == 'video'), {})
        w, h = video.get('width', 0), video.get('height', 0)
        if w <= 0 or h <= 0 or w * b != h * a:
            raise ValueError(f'Cover {path.name} must have exact {ratio} dimensions')
        covers[ratio] = path
    result['covers'] = covers
    return result


def package(project):
    """Prepare the seven user-facing files; keep evidence and sources outside out/."""
    if not project.output.is_file() or not (project.qa/'production.json').is_file():
        raise RuntimeError('Render and verify this project before packaging')
    record=load(project.qa/'production.json')
    if record.get('inputs_sha256')!=project_inputs(project) or record.get('production_code_sha256')!=production_code() or record.get('output_sha256')!=hashlib.sha256(project.output.read_bytes()).hexdigest():
        raise RuntimeError('Project, production code, or output changed since render; render again before packaging')
    if record.get('toolkits')!=status(project.config['toolkits']):
        raise RuntimeError('Toolkit checkout changed since render; render again before packaging')
    for name in ('package-lock.json','uv.lock'):
        if record.get('package_lock_sha256' if name=='package-lock.json' else 'uv_lock_sha256')!=hashlib.sha256((ROOT/name).read_bytes()).hexdigest():
            raise RuntimeError('Dependency lock changed since render; render again before packaging')
    captions = project.path(project.config['outputs']['captions'])
    if record.get('captions_sha256') != hashlib.sha256(captions.read_bytes()).hexdigest():
        raise RuntimeError('Captions changed since render; render again before delivery')
    copy = publishing_files(project)
    script = load(project.directory/'script.json')
    from .audio import display_text
    expected = {project.output.name, 'script.txt', 'captions.srt', 'title.txt', 'description.txt',
                *(p.name for p in copy['covers'].values())}
    if captions != project.output.parent/'captions.srt':
        raise ValueError('Delivery captions must be out/captions.srt')
    extras = [p.name for p in project.output.parent.iterdir() if p.name not in expected]
    if extras:
        raise RuntimeError('Non-deliverable files in out/: '+', '.join(sorted(extras)))
    work = project.path('.cache')
    work.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='delivery-', dir=work) as temporary:
        stage = Path(temporary)
        path = stage/'script.txt'
        path.write_text('\n'.join(display_text(line) for line in script['lines'])+'\n', encoding='utf-8')
        path.replace(project.output.parent/path.name)
    files = [project.output.parent/name for name in sorted(expected)]
    hashes = {}
    for path in files:
        with path.open('rb') as stream:
            hashes[path.name] = hashlib.file_digest(stream, 'sha256').hexdigest()
    save(project.qa/'delivery.json', {'schema_version':1, 'project':project.id,
         'quality':record['quality'], 'publication':'out/',
         'title_characters':len(copy['title']), 'introduction_characters':len(copy['introduction']),
         'files_sha256':hashes})
    print('Delivery ready:', project.output.parent)
