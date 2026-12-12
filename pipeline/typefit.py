import os, subprocess, io, re
from pathlib import Path
from functools import lru_cache
import numpy as np
import cairosvg
import uharfbuzz as hb
from PIL import Image, ImageOps, ImageFont
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen


def ocr(image):
    ink = ImageOps.invert(image.getchannel('A'))
    ink = ImageOps.expand(ink.resize((ink.width*3,ink.height*3)),24,255)
    buf=io.BytesIO()
    ink.save(buf,'PNG')
    return subprocess.run([os.getenv('SVG_LAB_OCR','tesseract'),'stdin','stdout','--psm','7',
                           '-l',os.getenv('SVG_LAB_LANG','eng+spa')],input=buf.getvalue(),
                           capture_output=True,timeout=20,check=True).stdout.decode().strip()


def fonts():
    for folder in os.getenv('SVG_LAB_FONTS','~/.local/share/fonts;/usr/share/fonts;/mnt/c/Windows/Fonts').split(';'):
        if re.match(r'^[a-zA-Z]:',folder):
            folder=subprocess.check_output(['wslpath',folder],text=True).strip()
        for path in Path(folder).expanduser().rglob('*'):
            if path.suffix.lower() in ('.ttf','.otf'):
                yield path


@lru_cache(512)
def shortlist(text,ratio,folders):
    scores=[]
    for path in fonts():
        try:
            face=ImageFont.truetype(str(path),48)
            x,y,r,b=face.getbbox(text)
            scores.append((0 if 'fvar' in TTFont(path,lazy=True) else abs((r-x)/max(1,b-y)/ratio-1),path))
        except (OSError,ValueError):
            continue
    return [p for score,p in sorted(scores)[:32]]


def outline(path,text,image,weight,tracking):
    face=hb.Font(hb.Face(path.read_bytes()))
    face.set_variations({'wght':weight})
    font=TTFont(path)
    glyphs=font.getGlyphSet(location={'wght':weight} if 'fvar' in font else None)
    buf=hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(face,buf,{'liga':False})
    bounds=BoundsPen(glyphs)
    runs=[]
    x=0
    for info,pos in zip(buf.glyph_infos,buf.glyph_positions):
        if not info.codepoint:
            raise ValueError('Glifo ausente')
        g=glyphs[font.getGlyphName(info.codepoint)]
        origin=x+pos.x_offset
        g.draw(TransformPen(bounds,(1,0,0,1,origin,pos.y_offset)))
        runs.append((g,origin,pos.y_offset))
        x+=pos.x_advance+tracking*font['head'].unitsPerEm
    l,t,r,b=image.getchannel('A').getbbox()
    a,c,d,e=bounds.bounds
    sx,sy=(r-l)/(d-a),(b-t)/(e-c)
    columns=np.asarray(image)[:,:,3].max(0)>96
    spans=np.flatnonzero(np.diff(np.r_[False,columns,False])).reshape(-1,2)
    align=len(spans)==len(text.replace(' ','')) and len(runs)==len(text)
    pen=SVGPathPen(glyphs,ntos=lambda v:str(round(v,3)))
    offsets=iter(spans)
    for g,x,y in runs:
        origin=l+(x-a)*sx
        scale=sx
        if align:
            ink=BoundsPen(glyphs)
            g.draw(ink)
            if not ink.bounds:
                continue
            start,end=next(offsets)
            scale=float(end-start)/(ink.bounds[2]-ink.bounds[0])
            origin=float(start)-ink.bounds[0]*scale
        g.draw(TransformPen(pen,(scale,0,0,-sy,origin,t+(e-y)*sy)))
    rgba=np.asarray(image)
    color='#%02x%02x%02x'%tuple(np.median(rgba[rgba[:,:,3]>96,:3],axis=0).astype(int))
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {image.width} {image.height}"><path fill="{color}" d="{pen.getCommands()}"/></svg>'


@lru_cache(64)
def fit(pixels,size,text,folders):
    image=Image.frombytes('RGBA',size,pixels)
    target=np.asarray(image)[:,:,3]>96
    ranked=[]
    def attempt(path,weight,spacing):
        try:
            svg=outline(path,text,image,weight,spacing)
            mask=np.asarray(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert('RGBA'))[:,:,3]>127
            score=(target & mask).sum()/(target | mask).sum()-.2*abs(spacing)
            ranked.append((score,path,weight,svg))
        except Exception:
            return
    for path in shortlist(text,size[0]/size[1],folders):
        attempt(path,500,0)
        if 'fvar' in TTFont(path,lazy=True):
            attempt(path,750,0)
    for _,path,_,_ in sorted(ranked,reverse=True)[:4]:
        for weight in ([400,600,700,800,900] if 'fvar' in TTFont(path) else [500]):
            for spacing in (-.03,0,.03):
                attempt(path,weight,spacing)
    if not ranked:
        raise ValueError('Ninguna fuente compatible con la línea')
    _,path,weight,svg=max(ranked)
    return svg,path.stem
