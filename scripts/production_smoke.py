"""Integration smoke test in .cache; never overwrites a production project."""
import argparse
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from framecraft.project import create,load,save
from framecraft.pipeline import render,package,run

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--record-evidence',action='store_true',
                    help='Explicitly replace the tracked public smoke evidence')
args=parser.parse_args()
report=ROOT/'docs/evidence'/('production-smoke.json' if args.record_evidence else 'production-smoke.local.json')
(ROOT/'.cache').mkdir(parents=True,exist_ok=True)

with tempfile.TemporaryDirectory(prefix='production-smoke-',dir=ROOT/'.cache') as temporary:
    project=create('template-smoke','生产模板验证',portrait=True,narration=False,destination=Path(temporary)/'film')
    config=load(project.directory/'script.json');config['scene_duration']=.8
    config['lines']=['独立工程。',{'text':'竖屏画幅。','say':'仅用于测试的发音覆盖。'},'可以重建。','四句内容。']
    save(project.directory/'script.json',config)
    try:
        render(project,offline=True)
    except Exception:
        if (project.qa/'check.json').exists():
            print((project.qa/'check.json').read_text(encoding='utf-8'))
        raise
    output=project.output.parent
    (output/'title.txt').write_text('生产链测试\n', encoding='utf-8')
    (output/'description.txt').write_text('仅供自动化测试，不是发布素材设计验收。\n', encoding='utf-8')
    for name, size in (('4x3','320x240'), ('16x9','320x180')):
        run(['ffmpeg','-v','error','-y','-f','lavfi','-i',f'color=c=0x176B70:s={size}',
             '-frames:v','1',output/f'cover-{name}.png'])
    package(project)
    expected={project.id+'.mp4','script.txt','captions.srt','title.txt','description.txt','cover-4x3.png','cover-16x9.png'}
    assert {p.name for p in project.output.parent.iterdir()} == expected
    assert set(load(project.qa/'delivery.json')['files_sha256']) == expected
    assert (project.directory/'.cache/render'/f'{project.id}-raw.mp4').is_file()
    assert not (project.directory/'publishing').exists()
    assert (output/'script.txt').read_text(encoding='utf-8') == '独立工程。\n竖屏画幅。\n可以重建。\n四句内容。\n'
    assert '仅用于测试的发音覆盖' not in (output/'captions.srt').read_text(encoding='utf-8')
    shutil.copyfile(project.qa/'final-contact-sheet.jpg', ROOT/'.cache/production-smoke-contact.jpg')
    result=load(project.qa/'verification.json')
    timeline=load(project.directory/'timeline.json')
    assert abs(result['duration']-timeline['duration']) <= 1/timeline['fps'], 'Encoded output exceeds its timeline by more than one frame'
    check=load(project.qa/'check.json')
    assert check.get('ok') is True and check.get('browserSkipped') is False
    production=load(project.qa/'production.json')
    result.update(test='portrait template, mixed string/structured lines, no online narration',delivery_prepared=True,
                  delivery_files=sorted(expected),cover_design='solid-color test fixtures; not visually reviewed',
                  browser_check={'ok':check['ok'],'browserSkipped':check['browserSkipped']},
                  motion_check='not enabled',
                  production_code_sha256=production['production_code_sha256'],
                  package_lock_sha256=production['package_lock_sha256'],
                  uv_lock_sha256=production['uv_lock_sha256'],
                  tested_at=datetime.now(timezone.utc).isoformat())
    save(report,result)
print('Production template smoke test passed. Evidence:',report.name)
