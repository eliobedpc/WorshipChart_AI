"""Run pretrained LV-Chordia outside Flask and export comparable JSON."""
import argparse
import json
from pathlib import Path
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from worshipchart.models.lv_chordia import recognize

parser=argparse.ArgumentParser()
parser.add_argument('audio',type=Path)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
args.output.parent.mkdir(parents=True, exist_ok=True)
segments=[s.as_dict() for s in recognize(args.audio)]
args.output.write_text(json.dumps(segments,indent=2))
print(f'Exported {len(segments)} segments to {args.output}')
