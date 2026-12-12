"""Chord vocabulary, functional labels, voicings and fretboard search."""
from itertools import product
from functools import lru_cache
import re

PITCH = "C C# D Eb E F F# G Ab A Bb B".split()
FORMS = {
    "": (0,4,7), "m": (0,3,7), "7": (0,4,7,10), "maj7": (0,4,7,11),
    "m7": (0,3,7,10), "sus2": (0,2,7), "sus4": (0,5,7), "dim": (0,3,6),
    "aug": (0,4,8), "add9": (0,4,7,14), "9": (0,4,7,10,14),
    "maj9": (0,4,7,11,14), "m9": (0,3,7,10,14), "m7b5": (0,3,6,10),
    "dim7": (0,3,6,9), "6": (0,4,7,9), "m6": (0,3,7,9),
    "madd9": (0,3,7,14), "7sus4": (0,5,7,10), "11": (0,4,7,10,14,17),
    "13": (0,4,7,10,14,21), "m11": (0,3,7,10,14,17)
}

def pc(label):
    value = "C D EF G A B".index(label[0].upper())
    return (value + {"":0,"#":1,"b":-1}[label[1:]]) % 12

def split(label):
    match = re.fullmatch(r"([A-Ga-g][#b]?)([^/]*)(?:/([A-Ga-g][#b]?))?",label.strip())
    if not match or match[2] not in FORMS:
        raise ValueError("Tên hợp âm chưa hợp lệ. Ví dụ Cmaj7, Dm9, G/B hoặc N.")
    r = pc(match[1])
    return r, match[2], pc(match[3]) if match[3] else r

def symbol(root, quality, bass):
    return PITCH[root%12]+quality+("/"+PITCH[bass%12] if root%12 != bass%12 else "")

def move(label, delta):
    if label == "N":
        return label
    r,q,b = split(label)
    return symbol(r+delta,q,b+delta)

def voice(label):
    if label == "N":
        return []
    r,q,b = split(label)
    ns = [48+r+n for n in FORMS[q]]
    if b != r:
        ns = [n for n in ns if n%12 != b]
        ns.insert(0, 36+b)
    return ns

def function(label, key, scale):
    if label=="N" or key=="?":
        return "–","Chưa xác định",[]
    r,q,b = split(label)
    degree = (r-pc(key))%12
    major = scale == "Major"
    steps = [0,2,4,5,7,9,11] if major else [0,2,3,5,7,8,10]
    roman = ["I","bII","II","bIII","III","IV","#IV","V","bVI","VI","bVII","VII"][degree]
    if degree in steps:
        roman = ["I","II","III","IV","V","VI","VII"][steps.index(degree)]
    minor = 3 in FORMS[q]
    suffix = q[1:] if q in ("m","m7","m9","m6","m11","madd9") else q
    roman = (roman.lower() if minor else roman) + {"dim":"°","dim7":"°7","m7b5":"ø7","aug":"+"}.get(suffix,suffix)
    if b != r:
        roman += "/"+PITCH[b]
    roles = ["Chủ âm","Tiền át","Thay thế chủ âm","Hạ át","Át","Thay thế chủ âm","Dẫn âm" if major else "Hạ dẫn âm"]
    role = roles[steps.index(degree)] if degree in steps else "Ngoài giọng"
    if q in ("7","9","13") and degree!=7 and (degree+5)%12 in steps:
        role="Át phụ"
    options = [PITCH[r]+s for s in (["m7","m9","madd9"] if minor else (["9","13","7sus4"] if degree==7 else ["maj7","add9","maj9"]))]
    options += [PITCH[(r+3)%12] if minor else PITCH[(r+9)%12]+"m"]
    return roman,role,[s for s in options if s!=label]

@lru_cache(512)
def frets(label):
    """Standard tuning, compact four-fret shapes, bass string constrained."""
    if label=="N":
        return []
    r,q,b=split(label)
    pcs = {(r+i)%12 for i in FORMS[q]} | {b}
    tuning = [40,45,50,55,59,64]
    best,score=[],1e6
    for start in range(1,11):
        choices = [[-1]+[i for i in [0,*range(start,start+4)] if (s+i)%12 in pcs] for s in tuning]
        for shape in product(*choices):
            played=[s+f for f,s in zip(shape,tuning) if f>=0]
            if len(played)<3 or min(played)%12!=b:
                continue
            have={p%12 for p in played}
            if r not in have:
                continue
            missing=pcs-have
            fingers = [i for i in shape if i>0]
            low = min(fingers,default=0)
            if len(fingers)>4 and len(fingers)-fingers.count(low)>3:
                continue
            cost = sum(5 if (p-r)%12==7 else 28 for p in missing)
            cost += (max(fingers,default=0)-low)*1.3 + len(fingers)*.55 + start*.64 - len(played)*1.15
            cost += 3*shape[next(i for i,f in enumerate(shape) if f>=0):].count(-1)
            if cost<score:
                score,best=cost,list(shape)
        if best and score < -1:
            break
    return best

def describe(label, key, scale):
    roman,role,alternatives = function(label,key,scale)
    return dict(roman=roman,role=role,options=alternatives,frets=frets(label),notes=voice(label))

def transpose(d, delta):
    from copy import deepcopy
    d=deepcopy(d)
    if not delta:
        return d
    for section in [d,*d["sections"]]:
        if section["key"]!="?":
            section["key"]=move(section["key"],delta)
    for c in d["chords"]:
        c["name"]=move(c["name"],delta)
        c["notes"]=[n+delta for n in c["notes"]]
    for e in d["melody"]+d["bass"]:
        e["note"]+=delta
    d["progression"]=[move(s,delta) for s in d["progression"]]
    return d
