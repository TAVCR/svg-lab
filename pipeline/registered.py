"""Recognize small registration marks before tracing antialiased edges."""
import cv2
import numpy as np
from xml.etree import ElementTree as ET

NS = '{http://www.w3.org/2000/svg}'
LETTER = ('M0 100V0H43C73 0 89 12 89 33Q89 53 67 62L100 100H67L40 68H29V100Z '
          'M29 21V47H41C54 47 60 42 60 33S54 21 41 21Z')


def tiny_registration(original):
    # Only for isolated symbol candidates. Check a continuous annulus,
    # separated stem and leg, and a low-coverage gap between them.
    w,h=original.size
    if not (6<=min(w,h) and max(w,h)<=14 and .85<w/h<1.18):
        return None
    rgba=np.asarray(original.convert('RGBA'))
    a=rgba[:,:,3].astype(float)/255
    if a.min()>.28 or a.max()<.45:
        return None
    a=cv2.resize(a,(48,48),interpolation=cv2.INTER_LINEAR)
    y,x=(np.indices(a.shape)+.5)/48-.5
    angle=np.arctan2(y,x)
    r=np.hypot(x,y)
    ring=(r>.36)&(r<.49)
    if min(np.mean(a[ring & (abs(np.angle(np.exp(1j*(angle-t))))<.32)]) for t in np.arange(-np.pi,np.pi,.4))<.27:
        return None
    if a[r>.58].mean()>.29:
        return None
    def band(lo,hi):
        return a[(x>lo)&(x<hi)&(abs(y)<.14)].mean()
    if min(band(-.2,-.085),band(.085,.2))<max(band(-.32,-.25),band(.25,.32))+.085:
        return None
    if a[(abs(x)<.06)&(y>.11)&(y<.21)].mean()>=band(-.2,-.085)-.06:
        return None
    color='#%02x%02x%02x'%tuple(np.median(rgba[rgba[:,:,3]>100,:3],axis=0).astype(int))
    svg=ET.Element(NS+'svg',viewBox='0 0 100 100')
    ET.SubElement(svg,NS+'circle',cx='50',cy='50',r='45',stroke=color,fill='none',attrib={'stroke-width':'9'})
    ET.SubElement(svg,NS+'path',d=LETTER,fill=color,attrib={'fill-rule':'evenodd'},transform='translate(30 23) scale(.43 .54)')
    return svg


def registration(crop, original):
    w, h = crop.size
    if min(w,h) < 14 or max(w,h) > 128 or not .83 < w/h < 1.2:
        return None
    pixels = np.asarray(original.convert('RGBA'), dtype=float)
    mask = np.asarray(crop)[:,:,3] > 0
    if mask.all() or not mask.any():
        return None
    if np.median(pixels[~mask,3]) < 64:
        strength = pixels[:,:,3]
    else:
        background = np.median(pixels[~mask,:3], axis=0)
        strength = np.linalg.norm(pixels[:,:,:3]-background,axis=2)
    strength *= mask
    peak = np.percentile(strength[mask],95)
    if peak < 16:
        return None
    yy, xx = np.indices((h,w))
    radius = np.hypot((xx+.5)/w-.5,(yy+.5)/h-.5)
    ring = (strength > .34*peak) & (radius > .365)
    angles = np.arctan2((yy[ring]+.5)/h-.5,(xx[ring]+.5)/w-.5)
    if np.count_nonzero(np.histogram(angles,32,(-np.pi,np.pi))[0]) < 31:
        return None
    inner = ((strength > .52*peak) & (radius < .37)).astype('uint8')
    x,y,a,b = cv2.boundingRect(inner)
    if not (.32*w <= a <= .66*w and .37*h <= b <= .68*h):
        return None
    glyph = cv2.resize(inner[y:y+b,x:x+a].astype('float32'),(20,20))
    # An open-looking bowl may have its right edge outside the middle band.
    # Check the enclosed counter and wall over the full upper half.
    contours,tree=cv2.findContours(inner,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE)
    holes=[cv2.boundingRect(c) for c,t in zip(contours,tree[0]) if t[3]>=0]
    open_bowl=(len(holes)==1 and holes[0][1]+holes[0][3]<=y+.68*b and
               glyph[3:9,12:].max(axis=1).mean()>.8)
    # Distinguish the left stem, bowl, counter and separate diagonal leg.
    if (glyph[:,:4].mean()<.75 or (glyph[2:10,11:16].mean()<.5 and not open_bowl) or
        glyph[5:8,6:10].mean()>.5 or glyph[16:,7:11].mean()>.4 or
        glyph[16:,14:18].mean()<.35):
        return None
    color = '#%02x%02x%02x' % tuple(np.median(pixels[strength>.9*peak,:3],axis=0).astype(int))
    svg = ET.Element(NS+'svg',viewBox=f'0 0 {w} {h}')
    thickness = np.clip(strength[ring].sum()/peak/(np.pi*(w+h)/2),.045*h,.095*h)
    ET.SubElement(svg,NS+'ellipse',cx=str(w/2),cy=str(h/2),
                  rx=str(.485*w-thickness/2),ry=str(.485*h-thickness/2),
                  fill='none',stroke=color,attrib={'stroke-width':str(thickness)})
    letter=LETTER
    if open_bowl and glyph[3:9,6:13].mean()<.28:
        letter=('M0 100V0H49C79 0 94 8 94 26Q94 45 63 51L100 100H75L41 54H22V100Z '
                'M22 13V41H46C65 41 72 36 72 26S64 13 46 13Z')
    ET.SubElement(svg,NS+'path',d=letter,fill=color,attrib={'fill-rule':'evenodd'},
                  transform=f'translate({x} {y}) scale({a/100} {b/100})')
    return svg
