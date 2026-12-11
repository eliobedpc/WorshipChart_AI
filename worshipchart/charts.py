import csv, io, json
from .theory import romanless_number, transpose, transpose_key, parse_key, CHORD_RE

def validate_chart(payload):
    if not isinstance(payload,dict): raise ValueError('Invalid chart')
    parse_key(payload['key'])
    rows=payload.get('beats',[])
    if not isinstance(rows,list) or not rows or len(rows)>10000: raise ValueError('Invalid beats')
    for row in rows:
        c=str(row.get('chord','')).strip()
        if c not in ('N','?') and not CHORD_RE.fullmatch(c): raise ValueError('Unsupported chord '+c)
        if len(str(row.get('section','')))>50: raise ValueError('Section is too long')
    return payload

def rendered(payload,transpose_steps=0):
    validate_chart(payload)
    orig=payload['key']; new_key=transpose_key(orig,transpose_steps)
    result=dict(payload);result['key']=new_key
    result['beats']=[{**b,'chord':transpose(b['chord'],transpose_steps),'number':romanless_number(transpose(b['chord'],transpose_steps),new_key)} for b in payload['beats']]
    return result

def export_text(payload,mode='chords'):
    p=rendered(payload)
    lines=[p.get('title','Untitled'),f"Key: {p['key']}  Tempo: {p['bpm']}  Meter: {p['beats_per_bar']}/4",'']
    last_section=None
    for i in range(0,len(p['beats']),p['beats_per_bar']):
        bar=p['beats'][i:i+p['beats_per_bar']]
        sec=next((b['section'] for b in bar if b.get('section')),None)
        if sec and sec!=last_section:
            lines.append('['+sec+']');last_section=sec
        vals=[b['number'] if mode=='nashville' else b['chord'] for b in bar]
        lines.append(f"{bar[0]['bar']:>3}: | "+'  '.join(vals)+' |')
    return '\n'.join(lines)+'\n'

def export_csv(payload):
    p=rendered(payload);buff=io.StringIO();w=csv.writer(buff)
    w.writerow(['bar','beat','start_s','end_s','section','chord','nashville','similarity_score'])
    for b in p['beats']:w.writerow([b['bar'],b['beat'],b['start'],b['end'],b['section'],b['chord'],b['number'],b['score']])
    return buff.getvalue()
