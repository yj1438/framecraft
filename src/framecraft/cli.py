"""FrameCraft's single production entry point."""
import argparse
import json
import subprocess
import sys
from .environment import ROOT,HF,doctor
from . import pipeline
from .project import create,discover,find,load
from .toolkits import status,prepare_local_compatibility


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['setup','doctor','list','new','build','check','render','verify','preview','package','toolkits'])
    parser.add_argument('--video')
    parser.add_argument('--title',default='新视频')
    parser.add_argument('--portrait',action='store_true')
    parser.add_argument('--no-narration',action='store_true')
    parser.add_argument('--offline',action='store_true')
    parser.add_argument('--quality',choices=['draft','looks','delivery'])
    parser.add_argument('--stop',action='store_true')
    args = parser.parse_args()
    try:
        if args.action=='toolkits':
            print(json.dumps(status(),ensure_ascii=False,indent=2));return
        if args.action=='list':
            print(json.dumps([{'id':p.id,'title':p.config['title'],'toolkits':p.config['toolkits']} for p in discover()],ensure_ascii=False,indent=2));return
        if args.action=='new':
            if not args.video:raise ValueError('new requires --video <slug>')
            project=create(args.video,args.title,args.portrait,not args.no_narration)
            print('Created:',project.directory);return
        if args.action=='setup':
            prepare_local_compatibility()
            print('Installing project Chromium and headless shell in .cache/ms-playwright; downloads need network access.',flush=True)
            print('Download progress is provided by Playwright. If it stalls, cancel and rerun npm run setup; do not switch to npx playwright.',flush=True)
            pipeline.run([sys.executable,'-m','playwright','install','chromium'])
            doctor(find(args.video).config['toolkits'] if args.video else ())
            print('Setup complete; project browser and required tools verified.',flush=True)
            return
        if args.action=='doctor':
            doctor(find(args.video).config['toolkits'] if args.video else ())
            return
        project=find(args.video)
        if args.action=='build':pipeline.build(project,args.offline)
        elif args.action=='check':
            pipeline.build(project,args.offline);pipeline.check(project)
        elif args.action=='render':pipeline.render(project,args.offline,args.quality or load(ROOT/'framecraft.json')['default_quality'])
        elif args.action=='verify':pipeline.verify(project)
        elif args.action=='package':pipeline.package(project)
        else:
            if not args.stop:
                pipeline.build(project,args.offline);pipeline.check(project)
            pipeline.run(['node',HF,'preview','--stop' if args.stop else '--background'],cwd=project.directory)
    except (RuntimeError,ValueError,KeyError,OSError,subprocess.CalledProcessError) as error:
        print('ERROR:',error,file=sys.stderr)
        return 1
    return 0
