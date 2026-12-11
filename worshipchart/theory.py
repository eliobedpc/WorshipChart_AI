import re
NOTES_SHARP = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
NOTES_FLAT = ['C','Db','D','Eb','E','F','Gb','G','Ab','A','Bb','B']
PITCH = {n:i for i,n in enumerate(NOTES_SHARP)} | {n:i for i,n in enumerate(NOTES_FLAT)}
MAJOR_SCALE = [0,2,4,5,7,9,11]
MINOR_SCALE = [0,2,3,5,7,8,10]
# scale degree spelling for common non-diatonic chords; ambiguity is left explicit
MAJOR_DEGREES = {0:'1',1:'b2',2:'2',3:'b3',4:'3',5:'4',6:'#4',7:'5',8:'b6',9:'6',10:'b7',11:'7'}
MINOR_DEGREES = {0:'1',1:'b2',2:'2',3:'b3',4:'3',5:'4',6:'#4',7:'5',8:'b6',9:'6',10:'b7',11:'7'}
CHORD_RE = re.compile(r'^([A-G](?:#|b)?)(m7|maj7|sus4|sus2|add9|m|7|dim|aug)?(?:/([A-G](?:#|b)?))?$')

def parse_key(key):
    m = re.fullmatch(r'([A-G](?:#|b)?)(?:\s+(major|minor))?', key.strip(), re.I)
    if not m: raise ValueError('Key must look like G major or E minor')
    tonic = m.group(1)[0].upper()+m.group(1)[1:]
    if tonic not in PITCH: raise ValueError('Unknown key')
    return PITCH[tonic], (m.group(2) or 'major').lower()

def romanless_number(chord, key):
    if chord in ('N','?',''): return chord or '?'
    m=CHORD_RE.fullmatch(chord.strip())
    if not m: raise ValueError('Unsupported chord: '+chord)
    tonic, mode = parse_key(key)
    root, quality, bass=m.groups()
    d=(PITCH[root]-tonic)%12
    number=(MAJOR_DEGREES if mode=='major' else MINOR_DEGREES)[d]
    # Nashville number notation intentionally retains chord quality and extensions
    quality=quality or ''
    if bass:
        bd=(PITCH[bass]-tonic)%12
        number += '/' + (MAJOR_DEGREES if mode=='major' else MINOR_DEGREES)[bd]
    return number if not quality else number.split('/')[0]+quality+('/'+number.split('/')[1] if '/' in number else '')

def transpose(chord, semitones, flats=False):
    if chord in ('N','?',''): return chord
    m=CHORD_RE.fullmatch(chord.strip())
    if not m: raise ValueError('Unsupported chord: '+chord)
    note, quality, bass=m.groups()
    names=NOTES_FLAT if flats else NOTES_SHARP
    result=names[(PITCH[note]+semitones)%12]+(quality or '')
    if bass: result += '/'+names[(PITCH[bass]+semitones)%12]
    return result

def transpose_key(key,semitones,flats=False):
    tonic,mode=parse_key(key)
    return (NOTES_FLAT if flats else NOTES_SHARP)[(tonic+semitones)%12]+' '+mode
