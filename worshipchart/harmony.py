"""Key-signature reference and diatonic chord suggestions (not prohibitions)."""
from .theory import PITCH, parse_key

LETTERS='CDEFGAB'
NATURAL={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
# Conventional key spellings, including enharmonic signatures where useful.
MAJOR_KEYS={'C':0,'G':1,'D':2,'A':3,'E':4,'B':5,'F#':6,'C#':7,
            'F':-1,'Bb':-2,'Eb':-3,'Ab':-4,'Db':-5,'Gb':-6,'Cb':-7}
MINOR_KEYS={'A':0,'E':1,'B':2,'F#':3,'C#':4,'G#':5,'D#':6,'A#':7,
            'D':-1,'G':-2,'C':-3,'F':-4,'Bb':-5,'Eb':-6,'Ab':-7}
MAJOR_INTERVALS=(0,2,4,5,7,9,11)
MINOR_INTERVALS=(0,2,3,5,7,8,10)
MAJOR_QUALITIES=('','m','m','','','m','dim')
MINOR_QUALITIES=('m','dim','','m','m','','')
MAJOR_NUMBERS=('1','2m','3m','4','5','6m','7dim')
MINOR_NUMBERS=('1m','2dim','b3','4m','5m','b6','b7')

def spell_scale(tonic, intervals):
    start=LETTERS.index(tonic[0]); base=PITCH[tonic]
    notes=[]
    for i, interval in enumerate(intervals):
        letter=LETTERS[(start+i)%7]
        natural=NATURAL[letter]
        accidental=((base+interval-natural+6)%12)-6
        if accidental not in (-2,-1,0,1,2):
            raise ValueError('Key requires unsupported accidental spelling')
        notes.append(letter+('bb' if accidental==-2 else 'b' if accidental==-1 else '#' if accidental==1 else '##' if accidental==2 else ''))
    return notes

def key_guide(key):
    tonic, mode=parse_key(key)
    spelling=key.strip().split()[0]
    signature=(MAJOR_KEYS if mode=='major' else MINOR_KEYS).get(spelling)
    if signature is None: raise ValueError('Unsupported key signature spelling')
    notes=spell_scale(spelling, MAJOR_INTERVALS if mode=='major' else MINOR_INTERVALS)
    quality=MAJOR_QUALITIES if mode=='major' else MINOR_QUALITIES
    numbers=MAJOR_NUMBERS if mode=='major' else MINOR_NUMBERS
    progressions=([('1–5–6m–4',(0,4,5,3)),('1–4–5–1',(0,3,4,0)),('6m–4–1–5',(5,3,0,4))] if mode=='major' else [('1m–b6–b3–b7',(0,5,2,6)),('1m–4m–5m–1m',(0,3,4,0))])
    return {'progressions':[{'name':name,'chords':[notes[i]+quality[i] for i in indexes]} for name,indexes in progressions], 'key':f'{spelling} {mode}', 'signature':signature, 'accidental_type':'sharps' if signature>0 else 'flats' if signature<0 else 'none',
            'scale':notes, 'diatonic':[{'degree':i+1,'nashville':numbers[i],'chord':notes[i]+quality[i]} for i in range(7)],
            'guidance':('Natural minor triads shown; V major and other harmonic/melodic minor or borrowed chords are valid.' if mode=='minor'
                        else 'Diatonic triads shown; borrowed, secondary-dominant, suspended and passing chords are valid.')}

def key_names():
    return [f'{x} major' for x in MAJOR_KEYS]+[f'{x} minor' for x in MINOR_KEYS]
