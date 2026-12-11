"""Compare chord segment predictions against held-out verified segments.

Example: python scripts/compare_models.py --reference truth.json --predictions lv.json chordmini.json
Accuracy is duration-weighted chord-label agreement on covered reference time.
"""
import argparse
import json
from pathlib import Path
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from worshipchart.models.external_json import recognize


def score(reference, candidate):
    boundaries = sorted({t for seg in reference + candidate for t in (seg.start,seg.end)})
    same=total=0.0
    for start,end in zip(boundaries,boundaries[1:]):
        midpoint=(start+end)/2
        truth=next((x.chord for x in reference if x.start<=midpoint<x.end),None)
        if truth is None: continue
        guess=next((x.chord for x in candidate if x.start<=midpoint<x.end),None)
        total+=end-start
        if guess==truth: same+=end-start
    return same/total if total else 0.0


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--reference',type=Path,required=True)
    p.add_argument('--predictions',type=Path,nargs='+',required=True)
    args=p.parse_args()
    reference=recognize(args.reference)
    for f in args.predictions:
        pred=recognize(f)
        print(f'{f.name}: duration-weighted exact label agreement: {score(reference,pred):.1%}')

if __name__=='__main__': main()
