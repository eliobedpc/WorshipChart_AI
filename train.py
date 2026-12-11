"""Train an initial beat-level classifier from reviewed chart annotations.
Usage: python train.py --manifest annotations/manifest.json
Requires at least 3 distinct songs and >= 2 chord classes in the training fold.
Only load joblib artifacts produced by trusted local code.
"""
import argparse,json
from pathlib import Path
import numpy as np
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import accuracy_score, classification_report
import joblib
from worshipchart.audio import extract, LABELS

ROOT=Path(__file__).resolve().parent

def load_training(manifest):
    entries=json.loads(Path(manifest).read_text())
    if not isinstance(entries,list) or len(entries)<3:raise ValueError('Need >=3 annotated recordings')
    X=[];y=[];groups=[]
    for item in entries:
        song=str(item['song_id'])
        audio=(Path(manifest).parent/item['audio']).resolve()
        chart=(Path(manifest).parent/item['chart']).resolve()
        data=json.loads(chart.read_text())
        feat=extract(audio,bpm_override=data['bpm'],beats_per_bar=data['beats_per_bar'])['features']
        beats=data['beats']
        if len(feat)!=len(beats):raise ValueError(f'{song}: chart and audio beat count differ ({len(beats)} vs {len(feat)}). Match BPM and duration.')
        for row,beat in zip(feat,beats):
            label=beat['chord']
            if label not in LABELS:continue  # initial training: only 24 major/minor triads
            X.append(row);y.append(label);groups.append(song)
    if not X:raise ValueError('No labeled major/minor beats')
    return np.stack(X),np.array(y),np.array(groups)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--manifest',required=True)
    a=parser.parse_args()
    X,y,g=load_training(a.manifest)
    if len(set(g))<3:raise ValueError('Need at least 3 different song IDs')
    splitter=GroupShuffleSplit(n_splits=1,test_size=.25,random_state=42)
    tr,te=next(splitter.split(X,y,groups=g))
    if len(set(y[tr]))<2:raise ValueError('Training songs need at least 2 distinct chord classes')
    model=Pipeline([('scale',StandardScaler()),('clf',LogisticRegression(max_iter=3000,class_weight='balanced'))])
    model.fit(X[tr],y[tr]);pred=model.predict(X[te])
    print('Held-out songs:',', '.join(sorted(set(g[te]))))
    print('Beat-level accuracy:',round(accuracy_score(y[te],pred),3))
    print(classification_report(y[te],pred,zero_division=0))
    # Educational MVP: save after evaluation. Production should retrain on all
    # training/development songs, never on a locked final test set.
    dest=ROOT/'models';dest.mkdir(exist_ok=True)
    joblib.dump(model,dest/'chord_model.joblib')
    print('Saved:',dest/'chord_model.joblib')

if __name__=='__main__':main()
