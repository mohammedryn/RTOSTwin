"""Bounded Kitty PNG transport for the smooth terminal logo.

No terminal access or optional dependency is initialized on import. Static PNG
poses are browser-rasterized from the editable SVG; the runtime needs no editor.
"""
import base64
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files
import json
import math
import os
import re
import struct
import time

ACCENT = '#aaff8f'
ACCENT_RGB = '170;255;143'
POSE_COUNT = 25
_ST = '\x1b\\'


@lru_cache(maxsize=1)
def logo_spec():
    return json.loads(files('rtostwin_cli').joinpath('assets', 'logo-motion.json').read_text(encoding='utf-8'))


@lru_cache(maxsize=POSE_COUNT)
def load_pose(index):
    if type(index) is not int or not 0 <= index < POSE_COUNT:
        raise ValueError('Invalid logo pose')
    data = files('rtostwin_cli').joinpath('assets', f'logo-{index}.png').read_bytes()
    if (not 24 <= len(data) <= 128*1024 or data[:8] != b'\x89PNG\r\n\x1a\n' or
            struct.unpack('>II', data[16:24]) != (144,144)):
        raise ValueError('Invalid packaged logo PNG')
    return data


def png_transfer(png, image_id, rows, *, display=True):
    if type(image_id) is not int or not 1 <= image_id <= 0xffffffff or not 1 <= rows <= 8:
        raise ValueError('Invalid image placement')
    if len(png) > 128*1024 or not png.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError('Invalid image payload')
    data = base64.b64encode(png).decode('ascii')
    result = []
    for offset in range(0,len(data),4096):
        chunk = data[offset:offset+4096]
        # Only r is set: the terminal preserves the PNG aspect ratio.
        metadata = ''
        if offset == 0:
            metadata = (f'a=T,f=100,i={image_id},p=1,r={rows},C=1,q=2,' if display
                        else f'a=t,f=100,i={image_id},q=2,')
        result.append(f'\x1b_G{metadata}m={int(offset+4096<len(data))};{chunk}{_ST}')
    return ''.join(result)


@dataclass(frozen=True)
class ProbeResult:
    supported: bool = False
    columns: int = 6
    rows: int = 3
    pending: tuple = ()


def parse_replies(keys, query_id):
    text = ''.join(key.data for key in keys)
    starts = {0};offset = 0
    for key in keys:
        offset += len(key.data);starts.add(offset)
    pattern = rf'\x1b_Gi={query_id};[^\x1b]{{0,256}}\x1b\\|\x1b\[6;\d{{1,3}};\d{{1,3}}t'
    matches = [m for m in re.finditer(pattern,text) if m.start() in starts and m.end() in starts]
    supported = any(m[0] == f'\x1b_Gi={query_id};OK{_ST}' for m in matches)
    columns,rows = 6,3
    for match in matches:
        size = re.fullmatch(r'\x1b\[6;(\d+);(\d+)t',match[0])
        if size:
            height,width = map(int,size.groups())
            if 1 <= width <= 128 and 1 <= height <= 256 and .5 <= height/width <= 4:
                rows = max(1,min(6,round(72/height)))
                columns = max(1,min(24,math.ceil(rows*height/width)))
    pending=[];offset=0
    for key in keys:
        end=offset+len(key.data)
        if not any(offset>=m.start() and end<=m.end() for m in matches):pending.append(key)
        offset=end
    return ProbeResult(supported,columns,rows,tuple(pending))


def probe_terminal(input_obj, output, *, timeout=.3):
    """Query once; do not assume TERM_PROGRAM alone proves image support."""
    query_id=0x52540000+(os.getpid()&0xffff)
    keys=[];deadline=time.monotonic()+min(.5,max(.01,timeout))
    try:
        with input_obj.raw_mode():
            write=getattr(output,'write_raw',None) or output.write
            write(f'\x1b_Gi={query_id},s=1,v=1,a=q,t=d,f=24;AAAA{_ST}\x1b[16t')
            output.flush()
            while time.monotonic()<deadline and len(keys)<256:
                keys.extend(input_obj.read_keys())
                if sum(len(k.data) for k in keys)>8192:break
                result=parse_replies(keys,query_id)
                if result.supported and re.search(r'\x1b\[6;\d+;\d+t',''.join(k.data for k in keys)):
                    break
                time.sleep(.01)
            keys.extend(input_obj.flush_keys())
    except OSError:
        # A graphics query is optional. Retain input already consumed, excluding
        # only identified replies, and allow the ordinary text prompt to run.
        result = parse_replies(keys, query_id)
        return ProbeResult(False, result.columns, result.rows, result.pending)
    return parse_replies(keys,query_id)


def _ease_in_out(progress):
    """Invert CSS/Figma ease-in-out's x curve before evaluating y."""
    if progress <= 0:return 0.0
    if progress >= 1:return 1.0
    x1,y1,x2,y2=logo_spec()['easing']
    low,high=0.0,1.0
    for _ in range(24):
        t=(low+high)/2
        x=3*(1-t)**2*t*x1+3*(1-t)*t*t*x2+t**3
        if x<progress:low=t
        else:high=t
    t=(low+high)/2
    return 3*(1-t)**2*t*y1+3*(1-t)*t*t*y2+t**3


class LogoMotion:
    """The supplied Figma idle/hover transition, with interruptible reversal."""
    def __init__(self,columns,rows,*,enabled=True):
        self.width,self.height,self.enabled=columns,rows,enabled
        self.reset()

    def reset(self):
        self.pointer=None;self._at=-math.inf;self._from=self._to=0.0

    def progress(self,now):
        age=max(0,now-self._at)/logo_spec()['duration_seconds']
        return self._from+(self._to-self._from)*_ease_in_out(age)

    def point(self,x,y,*,now=None):
        if not self.enabled:return False
        point=(x,y) if 0<=x<self.width and 0<=y<self.height else None
        if (point is None)==(self.pointer is None):
            self.pointer=point
            return False
        now=time.monotonic() if now is None else now
        self._from=self.progress(now);self._at=now;self.pointer=point
        self._to=0.0 if point is None else 1.0
        return True

    @property
    def moving(self):return self.enabled and time.monotonic()-self._at<logo_spec()['duration_seconds']

    def index(self,now=None):
        return max(0,min(POSE_COUNT-1,round(self.progress(time.monotonic() if now is None else now)*(POSE_COUNT-1))))


class ImageLogo:
    def __init__(self,*,columns=6,rows=3,image_id=None,overwrite_placements=False):
        self.columns,self.rows=columns,rows
        self.overwrite_placements=overwrite_placements
        # Thirty-two IDs per process reserve a disjoint set for the poses.
        self.image_id=image_id if image_id is not None else (0x52000000+((os.getpid()&0xffff)<<5))
        if type(self.image_id) is not int or not 1<=self.image_id<=0xffffffff-(POSE_COUNT-1):
            raise ValueError('Invalid image ID range')
        self._last=None
        self._uploaded=False

    def paint(self,output,row,column,pose,*,force=False):
        state=(row,column,pose)
        if not force and state==self._last:return
        if type(pose) is not int or not 0<=pose<POSE_COUNT:
            raise ValueError('Invalid logo pose')
        payload=''
        if self.overwrite_placements:
            if not self._uploaded or self._last is None or self._last[2]!=pose:
                # xterm evicts the previous pose's source data when its tiles
                # are overwritten. Prepare the NEXT (inactive) ID before placing
                # it; the current frame stays visible while the PNG is decoded.
                payload=png_transfer(load_pose(pose),self.image_id+pose,self.rows,display=False)
        elif not self._uploaded:
            # Never retransmit displayed data: Kitty removes the previous
            # image/placements on replacement, and PNG decoding is asynchronous.
            payload=''.join(png_transfer(load_pose(i),self.image_id+i,self.rows,display=False)
                            for i in range(POSE_COUNT))
        image_id=self.image_id+pose
        payload+=f'\x1b_Ga=p,i={image_id},p=1,r={self.rows},C=1,q=2;{_ST}'
        if not self.overwrite_placements and self._last is not None and self._last[2]!=pose:
            previous=self.image_id+self._last[2]
            # Show the ready cached pose before removing the previous placement.
            payload+=f'\x1b_Ga=d,d=i,i={previous},p=1,q=2;{_ST}'
        # VS Code/xterm stores one image per terminal cell. Its next full-square
        # placement overwrites the old tiles; no per-frame delete is needed.
        # Preserve the editor cursor; only the reserved logo area is painted.
        self._uploaded=True
        output.write_raw(f'\x1b[s\x1b[{row+1};{column+1}H'+payload+'\x1b[u')
        output.flush();self._last=state

    def clear(self,output):
        if self._uploaded:
            output.write_raw(''.join(f'\x1b_Ga=d,d=I,i={self.image_id+i},q=2;{_ST}' for i in range(POSE_COUNT)))
            output.flush();self._last=None;self._uploaded=False
