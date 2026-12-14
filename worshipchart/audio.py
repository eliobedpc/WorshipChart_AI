import numpy as np
import librosa
from .theory import NOTES_SHARP
from .meter import get_meter, grid_seconds
SR=22050
HOP=512
TRIADS = {name+suffix:(root, intervals) for root,name in enumerate(NOTES_SHARP) for suffix,intervals in [('',[0,4,7]),('m',[0,3,7])]}
TEMPLATES={}
for name,(root,intervals) in TRIADS.items():
    t=np.zeros(12,dtype=float)
    for x in intervals:t[(root+x)%12]=1
    TEMPLATES[name]=t/np.linalg.norm(t)
LABELS=list(TEMPLATES)
MATRIX=np.stack(list(TEMPLATES.values()))

def extract(audio_path, bpm_override=None, beats_per_bar=4, max_duration=600):
    meter_name, meter_info=get_meter(beats_per_bar)
    y,sr=librosa.load(str(audio_path),sr=SR,mono=True,duration=max_duration+1)
    if len(y)<SR: raise ValueError('Audio must be at least one second')
    if len(y)/sr > max_duration: raise ValueError('Audio exceeds 10-minute limit')
    duration=len(y)/sr
    harmonic=librosa.effects.harmonic(y)
    chroma=librosa.feature.chroma_stft(y=harmonic,sr=sr,hop_length=HOP,n_fft=4096)
    if bpm_override is None:
        tempo,_=librosa.beat.beat_track(y=y,sr=sr,hop_length=HOP,trim=False)
        bpm=float(np.asarray(tempo).reshape(-1)[0]); bpm=bpm if 35<=bpm<=220 else 72.0
    else:
        bpm=float(bpm_override)
        if not 35<=bpm<=220: raise ValueError('BPM must be between 35 and 220')
    # A regular beat grid is intentionally used as a simple, user-adjustable MVP.
    # Audio onset/beat phase detection is future work; bars may be offset.
    beat_seconds=grid_seconds(bpm,meter_name)
    starts=np.arange(0,duration,beat_seconds)
    features=[]
    for t in starts:
        a=int(t*sr/HOP); b=max(a+1,int(min(duration,t+beat_seconds)*sr/HOP))
        z=np.mean(chroma[:,a:b],axis=1) if a<chroma.shape[1] else np.zeros(12)
        z=z/(np.linalg.norm(z)+1e-8)
        features.append(z)
    X=np.asarray(features)
    return {'features':X,'bpm':round(bpm,2),'duration':round(duration,3),'beat_seconds':beat_seconds,'beats_per_bar':meter_info['numerator'], 'time_signature':meter_name}

def predict(X, trained=None):
    if trained is not None:
        labels=trained.predict(X)
        if hasattr(trained,'predict_proba'):
            probs=trained.predict_proba(X)
            confidence=np.max(probs,axis=1)
        else: confidence=np.zeros(len(X))
        return list(labels), list(np.round(confidence,3))
    score=X @ MATRIX.T
    indexes=np.argmax(score,axis=1)
    # This is a template similarity, NOT calibrated probability.
    conf=np.max(score,axis=1)
    return [LABELS[i] for i in indexes], list(np.round(conf,3))

def smooth(labels, radius=1):
    out=[]
    for i in range(len(labels)):
        neighborhood=labels[max(0,i-radius):min(len(labels),i+radius+1)]
        counts={k:neighborhood.count(k) for k in neighborhood}
        out.append(max(counts,key=lambda k:(counts[k], k==labels[i])))
    return out

def estimate_key(X):
    major=np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88])
    minor=np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])
    profile=X.mean(axis=0)
    best=(-2,None)
    for mode,template in [('major',major),('minor',minor)]:
        for root in range(12):
            t=np.roll(template,root)
            c=float(np.corrcoef(profile,t)[0,1]) if np.std(profile)>1e-8 else 0.0
            if c>best[0]:best=(c,NOTES_SHARP[root]+' '+mode)
    return best[1]

def to_beats(extraction,labels,conf):
    beats=[]
    for i,(chord,score) in enumerate(zip(labels,conf)):
        beats.append({'index':i,'bar':i//extraction['beats_per_bar']+1,'beat':i%extraction['beats_per_bar']+1,'start':round(i*extraction['beat_seconds'],3),'end':round(min((i+1)*extraction['beat_seconds'],extraction['duration']),3),'chord':chord,'score':float(score),'section':''})
    return beats
