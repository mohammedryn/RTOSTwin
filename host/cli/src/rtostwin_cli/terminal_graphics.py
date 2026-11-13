"""Bounded Kitty PNG transport for the smooth terminal logo.

No terminal access or optional dependency is initialized on import. Static PNG
poses are browser-rasterized from the editable SVG; the runtime needs no editor.
"""
import base64
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files
import math
import os
import re
import struct
import time

ACCENT = '#a6e3a1'
ACCENT_RGB = '166;227;161'
_ST = '\x1b\\'


@lru_cache(maxsize=13)
def load_pose(index):
    if type(index) is not int or not 0 <= index <= 12:
        raise ValueError('Invalid logo pose')
    data = files('rtostwin_cli').joinpath('assets', f'logo-{index}.png').read_bytes()
    if (not 24 <= len(data) <= 128*1024 or data[:8] != b'\x89PNG\r\n\x1a\n' or
            struct.unpack('>II', data[16:24]) != (144,144)):
        raise ValueError('Invalid packaged logo PNG')
    return data


def png_transfer(png, image_id, rows):
    if type(image_id) is not int or not 1 <= image_id <= 0xffffffff or not 1 <= rows <= 8:
        raise ValueError('Invalid image placement')
    if len(png) > 128*1024 or not png.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError('Invalid image payload')
    data = base64.b64encode(png).decode('ascii')
    result = []
    for offset in range(0,len(data),4096):
        chunk = data[offset:offset+4096]
        # Only r is set: the terminal preserves the PNG aspect ratio.
        metadata = f'a=T,f=100,i={image_id},p=1,r={rows},C=1,q=2,' if offset == 0 else ''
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


class LogoMotion:
    """Small whole-mark tilt; the ring paths never change relative geometry."""
    def __init__(self,columns,rows,*,enabled=True):
        self.width,self.height,self.enabled=columns,rows,enabled
        self.reset()

    def reset(self):
        self.pointer=None;self._at=-math.inf;self._from=self._to=0.0

    def angle(self,now):
        age=max(0,now-self._at)
        return self._to+(self._from-self._to)*(math.exp(-age*10) if age<.5 else 0)

    def point(self,x,y,*,now=None):
        if not self.enabled:return False
        point=(x,y) if 0<=x<self.width and 0<=y<self.height else None
        if point==self.pointer:return False
        now=time.monotonic() if now is None else now
        self._from=self.angle(now);self._at=now;self.pointer=point
        self._to=0 if point is None else (x/max(1,self.width-1)-.5)*12
        return True

    @property
    def moving(self):return self.enabled and time.monotonic()-self._at<.5

    def index(self,now=None):
        return max(0,min(12,round(self.angle(time.monotonic() if now is None else now))+6))


class ImageLogo:
    def __init__(self,*,columns=6,rows=3,image_id=None):
        self.columns,self.rows=columns,rows
        self.image_id=image_id or (0x52550000+(os.getpid()&0xffff))
        self._last=None

    def paint(self,output,row,column,pose,*,force=False):
        state=(row,column,pose)
        if not force and state==self._last:return
        payload=png_transfer(load_pose(pose),self.image_id,self.rows)
        # Preserve the editor cursor; only the reserved logo area is painted.
        output.write_raw(f'\x1b[s\x1b[{row+1};{column+1}H'+payload+'\x1b[u')
        output.flush();self._last=state

    def clear(self,output):
        if self._last is not None:
            output.write_raw(f'\x1b_Ga=d,d=I,i={self.image_id},q=2;{_ST}')
            output.flush();self._last=None
