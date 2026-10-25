import argparse, asyncio, hashlib, json, math, subprocess, wave
from pathlib import Path
import numpy as np
import edge_tts

def signature(text, config):
 payload={k:config[k] for k in ('voice','rate','pitch')};payload['text']=text
 return hashlib.sha256(json.dumps(payload,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def display_text(line):
 """Return exact caption/export text for a legacy string or a structured line."""
 value=line.get('text') if isinstance(line,dict) else line
 if not isinstance(value,str) or not value.strip():
  raise ValueError('Narration lines require nonempty display text (string or text field)')
 return value

def say_text(line):
 """Return spoken text; only an omitted say field falls back to display text."""
 text=display_text(line)
 value=line.get('say',text) if isinstance(line,dict) else text
 if not isinstance(value,str) or not value.strip():
  raise ValueError('Narration say must be a nonempty string when provided')
 return value

def cache_valid(path, entry, expected):
 return path.is_file() and entry.get('signature')==expected and entry.get('sha256')==hashlib.sha256(path.read_bytes()).hexdigest()

async def produce(root, offline=False):
 ROOT=Path(root).resolve()
 A=ROOT/'assets'
 config=json.loads((ROOT/'script.json').read_text(encoding='utf-8'))
 lines=config['lines']
 if any(type(config.get(k)) is not int or config[k]<=0 for k in ('fps','width','height')):
  raise ValueError('Audio timing requires a positive integer profile')
 if not config.get('narration',True) and (not isinstance(config.get('scene_duration',3),(int,float)) or not math.isfinite(config.get('scene_duration',3)) or config.get('scene_duration',3)<=0):
  raise ValueError('Silent scene duration must be positive and finite')
 if not isinstance(lines,list) or not lines:
  raise ValueError('Narration lines must be a nonempty list')
 displays=[display_text(line) for line in lines]
 says=[say_text(line) for line in lines]
 if any(not isinstance(config[k],(int,float)) or not math.isfinite(config[k]) or config[k]<0 for k in ('lead','gap','tail')):
  raise ValueError('lead/gap/tail must be finite nonnegative numbers')
 A.mkdir(exist_ok=True)
 cache_path=A/'voice-cache.json'
 cache=json.loads(cache_path.read_text(encoding='utf-8')) if cache_path.exists() else {}
 async def one(i,text):
  dest=A/f'voice-{i+1:02}.mp3'
  key=signature(text,config)
  if not cache_valid(dest,cache.get(dest.name,{}),key):
   if offline: raise RuntimeError(f'{dest.name}: narration changed or cache missing/corrupt; rerun without --offline to synthesize')
   pending=dest.with_suffix('.pending.mp3')
   for attempt in range(3):
    try:
     await edge_tts.Communicate(text,config['voice'],rate=config['rate'],pitch=config['pitch'],connect_timeout=10,receive_timeout=30).save(str(pending))
     break
    except Exception as error:
     if attempt==2: raise RuntimeError(f'{dest.name}: online TTS failed after 3 attempts; existing derived outputs retained') from error
     print(f'{dest.name}: TTS retry {attempt+1}/2 ({type(error).__name__})',flush=True)
     await asyncio.sleep(attempt+1)
   # Do not promote partial/non-audio TTS responses into the cache.
   subprocess.run(['ffmpeg','-v','error','-i',str(pending),'-f','null','-'],check=True)
   pending.replace(dest)
   cache[dest.name]={'signature':key,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()}
  return dest
 # Resolve cache misses before modifying any derived audio or timeline.
 if offline and config.get('narration',True):
  for i,text in enumerate(says):
   dest=A/f'voice-{i+1:02}.mp3'
   if not cache_valid(dest,cache.get(dest.name,{}),signature(text,config)):
    raise RuntimeError(f'{dest.name}: offline cache does not match script.json')
 paths=await asyncio.gather(*(one(i,t) for i,t in enumerate(says))) if config.get('narration',True) else [None]*len(lines)
 cache_path.write_text(json.dumps(cache,indent=2)+'\n',encoding='utf-8')
 sr=48000; lead=config['lead']; gap=config['gap']; at=lead; cues=[]; chunks=[]
 for i,(path,text) in enumerate(zip(paths,displays)):
  if path is None:
   audio=np.zeros(int(config.get('scene_duration',3)*sr))
  else:
   raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-f','f32le','-ac','1','-ar',str(sr),'-'])
   audio=np.frombuffer(raw,dtype='<f4').copy(); dur=len(audio)/sr
   # Remove long leading/trailing silence while keeping natural breaths.
   nz=np.where(np.abs(audio)>.004)[0]
   if len(nz): audio=audio[max(0,nz[0]-int(.08*sr)):min(len(audio),nz[-1]+int(.13*sr))]
  dur=len(audio)/sr
  chunks.append((at,audio)); cues.append({'id':i,'text':text,'start':round(at,4),'end':round(at+dur,4),'duration':round(dur,4)})
  at+=dur+gap
 duration=math.ceil((at+config['tail'])*config['fps'])/config['fps']
 voice=np.zeros(int(duration*sr)+1)
 for t,s in chunks: voice[int(t*sr):int(t*sr)+len(s)]+=s
 def wav(name,x):
  x=np.clip(x,-.98,.98)
  if x.ndim==1: x=np.stack([x,x],axis=1)
  with wave.open(str(A/name),'wb') as f:
   f.setnchannels(2);f.setsampwidth(2);f.setframerate(sr);f.writeframes((x*32767).astype('<i2').tobytes())
 peak=np.max(np.abs(voice)); voice*=.78/max(peak,1e-6)
 wav('narration.wav',voice)
 # Original soft electronic bed. Shared 96-BPM grid, sparse plucks and warm pads.
 n=len(voice); music=np.zeros((n,2)); beat=60/96
 def add(t,s,pan=0):
  off=int(t*sr); count=min(len(s),n-off)
  if off<0 or count<=0:return
  music[off:off+count,0]+=s[:count]*math.sqrt((1-pan)/2)
  music[off:off+count,1]+=s[:count]*math.sqrt((1+pan)/2)
 def note(m,dur,amp,kind='pluck'):
  t=np.arange(int(dur*sr))/sr; hz=440*2**((m-69)/12)
  if kind=='pad':
   env=np.minimum(t/.7,1)*np.minimum((dur-t)/.9,1)
   s=(np.sin(2*np.pi*hz*t)+.25*np.sin(2*np.pi*hz*2.003*t))*.5
  else:
   env=(1-np.exp(-t/.006))*np.exp(-t/(dur*.22))
   s=np.sin(2*np.pi*hz*t)+.28*np.sin(2*np.pi*hz*2*t)+.08*np.sin(2*np.pi*hz*3*t)
  return amp*env*s
 chords=[[48,55,59,64],[45,52,55,60],[41,48,52,57],[43,50,53,59]]
 bar=8*beat
 for k in range(math.ceil(duration/bar)):
  chord=chords[k%4]; start=k*bar
  for j,m in enumerate(chord):add(start,note(m,bar+.3,.045,'pad'),(-.45+j*.3))
  for b in range(8):
   add(start+b*beat,note(chord[b%4]+12,1.1,.055),(-.4 if b%2 else .4))
   if b%2==0:add(start+b*beat,note(chord[0]-12,.5,.045),0)
 # Tiny tonal UI cues; no loud generic whooshes.
 for cue in cues[1:]:add(cue['start'],note(79,.36,.04),.1)
 t=np.arange(n)/sr
 fade=np.minimum(t/1.4,1)*np.minimum(np.maximum(duration-t,0)/1.7,1)
 music*=fade[:,None]
 wav('music-original.wav',music)
 data={'duration':duration,'fps':config['fps'],'voice':config['voice'] if config.get('narration',True) else None,'voice_provider':'edge-tts (online; cached MP3 usable offline)' if config.get('narration',True) else 'none','music':'Original procedural score, 96 BPM','cues':cues}
 (ROOT/'timeline.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(data,ensure_ascii=False,indent=2))
