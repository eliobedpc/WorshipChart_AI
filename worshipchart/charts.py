import csv, io, json
from .arrangement import measures, measure_text, chordpro
from .theory import romanless_number, transpose, transpose_key, parse_key, CHORD_RE
from .meter import chart_meter

def validate_chart(payload):
    if not isinstance(payload,dict): raise ValueError('Invalid chart')
    parse_key(payload['key'])
    meter_name, meter_info=chart_meter(payload)
    rows=payload.get('beats',[])
    if not isinstance(rows,list) or not rows or len(rows)>10000: raise ValueError('Invalid beats')
    for row in rows:
        if not isinstance(row,dict) or not 1 <= int(row.get('beat',0)) <= meter_info['numerator']:
            raise ValueError('Beat/subdivision outside selected meter')
        c=str(row.get('chord','')).strip()
        if c not in ('N','?') and not CHORD_RE.fullmatch(c): raise ValueError('Unsupported chord '+c)
        if len(str(row.get('section','')))>50: raise ValueError('Section is too long')
    lyrics=payload.get('lyrics', [])
    if not isinstance(lyrics,list) or len(lyrics)>2000: raise ValueError('Invalid lyric annotations')
    for item in lyrics:
        if not isinstance(item,dict) or not isinstance(item.get('bar'),int) or item['bar']<1: raise ValueError('Invalid lyric bar')
        if not isinstance(item.get('text',''),str) or len(item.get('text',''))>1200: raise ValueError('Lyric line too long')
        anchors=item.get('anchors',[])
        if not isinstance(anchors,list) or len(anchors)>30: raise ValueError('Invalid word anchors')
        for a in anchors:
            if not isinstance(a,dict) or type(a.get('beat')) is not int or type(a.get('word_index')) is not int: raise ValueError('Invalid word anchor')
    return payload

def rendered(payload,transpose_steps=0):
    validate_chart(payload)
    orig=payload['key']; new_key=transpose_key(orig,transpose_steps)
    result=dict(payload);result['key']=new_key
    result['beats']=[{**b,'chord':transpose(b['chord'],transpose_steps),'number':romanless_number(transpose(b['chord'],transpose_steps),new_key)} for b in payload['beats']]
    return result

def export_text(payload,mode='chords'):
    p=rendered(payload)
    lines=[p.get('title','Untitled'),f"Key: {p['key']}  Tempo: {p['bpm']}  Meter: {chart_meter(p)[0]}",'']
    lines.append(f"Ranges use {chart_meter(p)[1]['unit']} grid positions; they indicate chord duration, not strums.")
    lines.append(measure_text(p, mode))
    return '\n'.join(lines)+'\n'

def export_csv(payload):
    p=rendered(payload);buff=io.StringIO();w=csv.writer(buff)
    w.writerow(['bar','beat','start_s','end_s','section','chord','nashville','similarity_score'])
    for b in p['beats']:w.writerow([b['bar'],b['beat'],b['start'],b['end'],b['section'],b['chord'],b['number'],b['score']])
    return buff.getvalue()
