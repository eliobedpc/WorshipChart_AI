"""Export local chroma-template predictions as timestamped segments."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from worshipchart.audio import extract, predict, smooth, to_beats

parser=argparse.ArgumentParser()
parser.add_argument('audio',type=Path)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--bpm',type=float)
parser.add_argument('--meter',type=int,default=4)
args=parser.parse_args()
data=extract(args.audio, args.bpm, args.meter)
labels,scores=predict(data['features'])
beats=to_beats(data,smooth(labels),scores)
segments=[{'start':b['start'],'end':b['end'],'chord':b['chord']} for b in beats]
args.output.parent.mkdir(parents=True,exist_ok=True)
args.output.write_text(json.dumps(segments,indent=2))
print(f'Wrote {len(segments)} beat-sized chord segments to {args.output}')
