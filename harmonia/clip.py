"""Piano roll, Standard MIDI File and audition share a single event list."""
from collections import defaultdict
import math
import numpy as np
import mido
from . import SR
from .beatgrid import sample_frame
from .export import PPQ,TRACKS,MidiClock

NO_NOTES="Chưa tìm thấy nốt. Thử bản thu rõ hơn hoặc chọn nguồn khác."


def select(data,parts,source,tracks,shift=0):
    """Return (track name, sorted note tuples). Transpose detected notes exactly once."""
    groups=[]
    if source=="arrangement":
        for k in TRACKS:
            if k not in tracks:
                continue
            events=[]
            for item in data[k]:
                for note in (item["notes"] if k=="chords" else [item["note"]]):
                    events.append((item["start"],item["end"],int(note)+shift,88))
            if events:
                groups.append((TRACKS[k][0],events))
    elif source in ("poly","hum","drums") and source in parts:
        events=[(n["start"],n["end"],n["note"]+(0 if source=="drums" else shift),n["velocity"]) for n in parts[source]["notes"]]
        if events:
            groups.append(("Percussion" if source=="drums" else "Voice" if source=="hum" else "Audio",events))
    if not groups:
        raise ValueError(NO_NOTES)
    if any(not 0<=entry[2]<=127 for _,events in groups for entry in events):
        raise ValueError("Nốt vượt giới hạn MIDI. Giảm mức dịch tông.")
    return groups


def write(path,data,groups):
    """Keep the FL Studio instrument patch intact. A single part goes on channel 1."""
    mid=mido.MidiFile(type=int(len(groups)>1),ticks_per_beat=PPQ)
    meta=mid.add_track("Tempo" if mid.type else groups[0][0])
    clock=MidiClock(data)
    ticks=clock.ticks
    for ch,(title,notes) in enumerate(groups):
        track=mid.add_track(title) if mid.type else meta
        if title.endswith("Percussion"):
            ch=9
        events=[]
        last_on={}
        for start,end,note,velocity in sorted(notes):
            if end<=clock.origin:
                continue
            begin=ticks(start)
            off=max(begin+1,ticks(end))
            # A restrike must finish the preceding voice before the new note-on.
            if note in last_on:
                earlier=last_on[note]
                if earlier[0]==begin:
                    earlier[1]=max(earlier[1],off)
                    earlier[3]=max(earlier[3],velocity)
                    continue
                earlier[1]=min(earlier[1],begin)
            item=[begin,off,note,velocity]
            events.append(item)
            last_on[note]=item
        points=[]
        for start,stop,note,velocity in events:
            points.append((start,note,max(1,min(127,int(velocity)))))
            points.append((stop,note,0))
        last=0
        for t,n,v in sorted(points):
            track.append(mido.Message("note_on" if v else "note_off",note=int(n),velocity=v,channel=ch,time=t-last))
            last=t
        track.append(mido.MetaMessage("end_of_track",time=max(0,ticks(data["duration"])-last)))
    clock.install(meta)
    mid.save(str(path))


class Monitor:
    """Synthesize only the requested sample interval, including notes held across a seek."""
    release=round(.045*SR)
    def __init__(self,groups):
        self.events=[]
        self.bins=defaultdict(list)
        for _,notes in groups:
            for a,z,n,v in notes:
                start,end=sample_frame(a),sample_frame(z)
                event=(start,end,2*math.pi*440*2**((n-69)/12)/SR,.19*(v/100)**.76)
                self.events.append(event)
                for i in range(start//SR,(end+self.release)//SR+1):
                    self.bins[i].append(event)

    def render(self,left,right):
        signal=np.zeros(right-left,dtype=np.float32)
        for i in range(left//SR,(right-1)//SR+1):
            for start,end,f,gain in self.bins.get(i,()):
                a=max(left,start,i*SR)
                z=min(right,end+self.release,(i+1)*SR)
                if z<=a:
                    continue
                index=np.arange(a-start,z-start,dtype=np.float64)
                phase=index*f
                # The last sample of the release must be silent, including at
                # note-offs that fall halfway between two sample frames.
                fade=np.clip((end-start+self.release-1-index)/(self.release-1),0,1)
                env=np.minimum(1,index/(SR*.006))*fade
                env*=.57+.43*np.exp(-index/(SR*.38))
                signal[a-left:z-left]+=gain*env*(np.sin(phase)+.18*np.sin(2*phase)+.06*np.sin(3*phase))
        return np.repeat(np.tanh(signal)[:,None],2,axis=1)
