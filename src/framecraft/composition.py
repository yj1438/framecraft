"""Native explainer assembly, independent of any video project's storyboard."""
import json
from .project import load,save


def stamp(seconds):
    value=round(seconds*1000)
    hours,value=divmod(value,3600000);minutes,value=divmod(value,60000);seconds,value=divmod(value,1000)
    return f'{hours:02}:{minutes:02}:{seconds:02},{value:03}'


def compose(directory):
    config=load(directory/'script.json');timeline=load(directory/'timeline.json');project=load(directory/'project.json')
    timeline.update(width=config['width'],height=config['height'],title=config['title'])
    html=(directory/'index.html.in').read_text(encoding='utf-8')
    replacements={'__WIDTH__':str(config['width']),'__HEIGHT__':str(config['height']),'__FPS__':str(config['fps']),'__DURATION__':str(timeline['duration']),'__TIMELINE__':json.dumps(timeline,ensure_ascii=False).replace('</','<\\/')}
    for key,value in replacements.items():html=html.replace(key,value)
    (directory/'index.html').write_text(html,encoding='utf-8')
    save(directory/'hyperframes.json',{'entry':'index.html'})
    target=directory/project['outputs']['captions'];target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text('\n\n'.join(f"{i+1}\n{stamp(c['start'])} --> {stamp(c['end'])}\n{c['text']}" for i,c in enumerate(timeline['cues'])),encoding='utf-8')
    from .pipeline import run
    run(['ffmpeg','-v','error','-y','-i',directory/'assets/music-original.wav','-af','highpass=f=70,equalizer=f=1800:t=q:w=0.65:g=-5,lowpass=f=10000',directory/'assets/music-bed.wav'])
