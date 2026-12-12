"""Recover subpixel coverage from the source before tracing large flat lettering."""
import cv2
from . import registered
from xml.etree import ElementTree as ET
import numpy as np
from PIL import Image

NS='{http://www.w3.org/2000/svg}'


def coverage(crop, original):
    pixels = np.asarray(original.convert('RGBA'),dtype=float)
    mask = np.asarray(crop)[:,:,3]>0
    if mask.all() or not mask.any():
        return crop.getchannel('A')
    if np.median(pixels[~mask,3]) < 64:
        alpha = pixels[:,:,3]/255
    else:
        bg = np.median(pixels[~mask,:3],axis=0)
        direction = np.median(pixels[mask,:3],axis=0)-bg
        alpha = np.clip(((pixels[:,:,:3]-bg)*direction).sum(2)/max(1,direction@direction),0,1)
    return Image.fromarray(np.round(255*mask*alpha).astype('uint8'))


def point(p):
    return '%.3f %.3f' % tuple(p)


def segment(p, left=None, right=None):
    # Fit cubic handles along shared tangents, subdividing only where needed.
    norm = np.linalg.norm
    chord = p[-1]-p[0]
    length = norm(chord)
    if len(p)<3 or (left is None and right is None and length and np.max(abs((p-p[0])@np.array([-chord[1],chord[0]]))) < .65*length):
        return 'L'+point(p[-1])
    def unit(v):
        return v/max(norm(v),1e-9)
    k=max(1,min(15,len(p)//4))
    if left is None:
        left=unit(p[k]-p[0])
    if right is None:
        right=unit(p[-1]-p[-1-k])
    t=np.r_[0,np.cumsum(norm(np.diff(p,axis=0),axis=1))][:,None]
    t=t/t[-1]
    u=1-t
    base=(u*u*(1+2*t))*p[0]+(t*t*(1+2*u))*p[-1]
    basis=np.stack([3*u*u*t*left,-3*t*t*u*right],axis=2)
    handles=np.linalg.lstsq(basis.reshape(-1,2),(p-base).ravel(),rcond=None)[0].clip(.13*length,.92*length)
    err=norm(base+basis@handles-p,axis=1)
    if err.max()<.64 or len(p)<20:
        return 'C'+' '.join(map(point,[p[0]+left*handles[0],p[-1]-right*handles[1],p[-1]]))
    i=int(np.clip(err.argmax(),len(p)//4,3*len(p)//4))
    k=min(i,len(p)-1-i,16)
    tangent=unit(p[i+k]-p[i-k])
    return segment(p[:i+1],left,tangent)+segment(p[i:],tangent,right)


def triangular_counter(c,p,scale):
    """Recover a narrow triangular counter only if both sides and area agree."""
    if cv2.contourArea(c,oriented=True)<=0:
        return
    x,y=p.min(axis=0)
    w,h=np.ptp(p,axis=0)
    if not (w>=6 and h>=12 and .24<w/h<1.05):
        return
    mid=x+w/2
    band=p[(p[:,1]>y+.12*h)&(p[:,1]<y+.84*h)]
    sides=[]
    for points in (band[band[:,0]<mid],band[band[:,0]>=mid]):
        if len(points)<8 or np.ptp(points[:,1])<.6*h:
            return
        slope,offset=np.polyfit(points[:,1]-y,points[:,0],1)
        residual=points[:,0]-offset-slope*(points[:,1]-y)
        if np.max(abs(residual))>.85:
            return
        sides.append((slope,offset))
    (l,a),(r,b)=sides
    if not l<0<r:
        return
    tip=(a-b)/(r-l)
    bottom=np.median(p[p[:,1]>y+h-.8,1])
    left,right=a+l*(bottom-y),b+r*(bottom-y)
    peak=a+l*tip
    if abs(tip)>min(4,.16*h) or abs(peak-mid)>.12*w or max(abs(left-x),abs(right-x-w))>1.4:
        return
    tip=np.clip(tip,-.5,.5)
    area=(right-left)*(bottom-y-tip)/2
    if abs(cv2.contourArea(c)/scale**2-area)>.12*area:
        return
    return 'M'+point((peak,y+tip))+'L'+point((right,bottom))+'L'+point((left,bottom))+'Z'


def outline(c,scale):
    p=(c[:,0,:].astype(float)+.5)/scale-2
    triangle=triangular_counter(c,p,scale)
    if triangle:
        return triangle
    approx=cv2.approxPolyDP(c,2.1*scale,True)[:,0,:]
    ids=sorted(int(np.argmin(((c[:,0,:]-v)**2).sum(1))) for v in approx)
    if len(ids)<3:
        return 'M'+'L'.join(map(point,p[::2]))+'Z'
    def span(i,j):
        return p[i:j+1] if j>i else np.vstack([p[i:],p[:j+1]])
    # Intersect fitted sides to recover sharp corners even on blurred sources.
    edges=[]
    for i,j in zip(ids,ids[1:]+ids[:1]):
        a=span(i,j)
        if len(a)<7:
            break
        trim=max(1,len(a)//10)
        mid=a[trim:-trim]
        center=mid.mean(0)
        normal=np.linalg.eigh((mid-center).T@(mid-center))[1][:,0]
        if np.max(abs((mid-center)@normal))>.88:
            break
        edges.append((normal,center@normal))
    # Reject faceted arcs: real polygon corners turn abruptly at local scale.
    def sharp(i):
        k=min(20,len(p)//8)
        a,b=p[i]-p[i-k],p[(i+k)%len(p)]-p[i]
        return a@b < .78*np.linalg.norm(a)*np.linalg.norm(b)
    if len(edges)==len(ids) and sum(map(sharp,ids))>=.8*len(ids) and (len(ids)==3 or min(np.linalg.norm(p[i]-p[j]) for i,j in zip(ids,ids[1:]+ids[:1]))>9):
        vertices=[]
        for k,i in enumerate(ids):
            m,b=zip(edges[k-1],edges[k])
            if abs(np.linalg.det(m))<.24:
                break
            v=np.linalg.solve(m,b)
            if np.linalg.norm(v-p[i])>4.5:
                break
            vertices.append(v)
        if len(vertices)==len(ids):
            return 'M'+'L'.join(map(point,vertices))+'Z'
    corners=[]
    for i in ids:
        k=min(18,len(p)//10)
        a,b=p[i]-p[i-k],p[(i+k)%len(p)]-p[i]
        if a@b < .72*np.linalg.norm(a)*np.linalg.norm(b):
            corners.append(i)
    # Keep corners supported by a straight edge. Tight bends otherwise
    # have a large turning angle too, but need continuous tangents.
    def supported(i):
        for sign in (-1,1):
            a=p[(i+sign*np.arange(min(42,len(p)//5)))%len(p)]
            d=a[-1]-a[0]
            if np.linalg.norm(d)>6 and np.max(abs((a-a[0])@np.array([-d[1],d[0]])))<.55*np.linalg.norm(d):
                return True
        return False
    corners=[i for i in corners if supported(i)]
    for i,j in zip(corners,corners[1:]+corners[:1]):
        a=span(i,j)
        if np.ptp(a[:,0])>10 and np.ptp(a[:,1])<1.8:
            p[np.arange(i,j+1 if j>i else j+1+len(p))%len(p),1]=np.median(a[:,1])
        if np.ptp(a[:,1])>10 and np.ptp(a[:,0])<1.7:
            p[np.arange(i,j+1 if j>i else j+1+len(p))%len(p),0]=np.median(a[:,0])
    def smooth(a):
        if len(a)<20:
            return a
        k=min(12,len(a)//5)
        pad=np.pad(a,((k,k),(0,0)),mode='reflect',reflect_type='odd')
        return cv2.GaussianBlur(pad,(1,2*k+1),k/2.4)[k:-k]
    if not corners:
        tangent=p[12]-p[-12]
        tangent/=max(np.linalg.norm(tangent),1e-9)
        return 'M'+point(p[0])+segment(span(0,0),tangent,tangent)+'Z'
    # Collapse tiny bevels between perpendicular, well-supported edges.
    if len(corners)>=4:
        for n,i in enumerate(corners[:]):
            a,j,b=corners[n-1],corners[(n+1)%len(corners)],corners[(n+2)%len(corners)]
            u,v=p[i]-p[a],p[b]-p[j]
            axis=int(np.argmax(abs(u)))
            if (np.linalg.norm(p[i]-p[j])<=3 and abs(u[axis])>12 and
                    abs(v[1-axis])>12 and abs(u[1-axis])+abs(v[axis])<.1):
                vertex=p[i].copy()
                vertex[axis]=p[j,axis]
                if np.min(np.linalg.norm(span(i,j)-vertex,axis=1))<=1.45:
                    p[i]=p[j]=vertex
    def fitted(i,j):
        a=span(i,j).copy()
        if np.array_equal(a[0],a[-1]) and len(a)<24:
            return ''
        # Anchor long straight runs before fitting the adjoining bend.
        tangents=[None,None]
        ends=[0,len(a)-1]
        for n,q in enumerate((a,a[::-1])):
            if len(q)<100:
                continue
            for axis in (0,1):
                x=np.median(q[8:56,axis])
                if abs(x-q[0,axis])>1.25 or np.ptp(q[8:56,axis])>.8:
                    continue
                stop=np.flatnonzero(abs(q[8:,axis]-x)>.65)
                k=int(stop[0]+8 if len(stop) else len(q))
                if k<65 or abs(q[k-1,1-axis]-q[0,1-axis])<15:
                    continue
                if k>=len(q)-8:
                    break
                k-=8
                q[0,axis]=q[k,axis]=x
                p[(i,j)[n],axis]=x
                ends[n]=k if n==0 else len(q)-1-k
                tangents[n]=np.sign(q[k]-q[0])*(1-2*n)
                break
        lo,hi=ends
        if hi-lo<8:
            return segment(smooth(a))
        return (('L'+point(a[lo]) if lo else '')+
                segment(smooth(a[lo:hi+1]),*tangents)+
                ('L'+point(a[-1]) if hi<len(a)-1 else ''))
    # Resolve endpoints before emitting neighboring spans.
    pairs=list(zip(corners,corners[1:]+corners[:1]))
    for i,j in pairs:
        fitted(i,j)
    return 'M'+point(p[corners[0]])+''.join(fitted(i,j) for i,j in pairs)+'Z'



def repeated_counters(contours,scale):
    """Pool similar rounded cavities with one straight side in unit coordinates."""
    groups=[]
    for idx,c in enumerate(contours):
        if cv2.contourArea(c,oriented=True)<=0:
            continue
        p=(c[:,0,:].astype(float)+.5)/scale-2
        size=np.ptp(p,axis=0)
        if min(size)<7:
            continue
        origin=p.min(axis=0)
        q=(p-origin)/size
        for flip in (False,True):
            if flip:
                q[:,0]=1-q[:,0]
            side=q[q[:,0]<.07,1]
            if len(side)<.58*size[1]*scale or np.ptp(side)<.78:
                continue
            # Follow the long arc between the two ends of the flat edge.
            a=np.argmin(q[:,0]+q[:,1])
            b=np.argmin(q[:,0]-q[:,1])
            arc=max((q[np.arange(a,b if b>a else b+len(q))%len(q)],
                     q[np.arange(b,a if a>b else a+len(q))%len(q)][::-1]),key=len)
            if len(arc)<10 or arc[:,0].max()<.95:
                continue
            t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(arc,axis=0),axis=1))]
            sample=np.column_stack([np.interp(np.linspace(0,t[-1],81),t,col) for col in arc.T])
            if np.mean(sample[:,0])<.5 or np.mean(sample[:,0]>.93)<.12:
                continue
            item=(idx,origin,size,flip,sample)
            for g in groups:
                ref=g[0]
                if (flip==ref[3] and np.max(abs(sample-ref[4]))<.16 and
                        np.mean(abs(sample-ref[4]))<.055 and
                        abs(np.log((size[0]/size[1])/(ref[2][0]/ref[2][1])))<.28):
                    g.append(item)
                    break
            else:
                groups.append([item])
            break
    paths={}
    for group in groups:
        if len(group)<2:
            continue
        avg=np.mean([v[4] for v in group],axis=0)
        avg=cv2.GaussianBlur(avg,(1,15),3)
        avg[[0,-1],0]=0
        avg[-1,1]=1
        avg/=avg.max(axis=0)
        # Fit once, then scale the same control points to each source box.
        import re
        template=segment(avg*30)
        for idx,origin,size,flip,_ in group:
            def place(pt):
                return point(origin+size*([1-pt[0],pt[1]] if flip else pt))
            curve=re.sub(r'[\d.-]+ [\d.-]+',lambda m:place(np.fromstring(m[0],sep=' ')/30),template)
            paths[idx]='M'+place(avg[0])+curve+'Z'
    return paths


def trace(home,part,work):
    mask=np.array(part['coverage'])
    h,w=mask.shape
    svg=ET.Element(NS+'svg',viewBox=f'0 0 {w} {h}',preserveAspectRatio='none')
    x0,y0=part['box'][:2]
    for item in part['components']:
        x,y,a,b=item['box']
        x,y=x-x0,y-y0
        if not (14<=a<=128 and .83*b<a<1.2*b and 0<=x<=w-a and 0<=y<=h-b):
            continue
        box=(x,y,x+a,y+b)
        cut=part['crop'].crop(box)
        symbol=registered.registration(cut,part.get('original',part['crop']).crop(box))
        if symbol is not None:
            symbol.attrib.update(x=str(x),y=str(y),width=str(a),height=str(b))
            svg.append(symbol)
            mask[y:y+b,x:x+a]=0
    pixels=np.asarray(part['crop'])
    color='#%02x%02x%02x'%tuple(np.median(pixels[pixels[:,:,3]>0,:3],axis=0).astype(int))
    scale=4
    high=cv2.resize(np.pad(mask,2),None,fx=scale,fy=scale,interpolation=cv2.INTER_CUBIC)
    binary=cv2.GaussianBlur(high,(0,0),.52*scale)>=128
    contours=cv2.findContours(binary.astype('uint8'),cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)[0]
    shared=repeated_counters(contours,scale)
    data=''.join(shared.get(i) or outline(c,scale) for i,c in enumerate(contours) if cv2.contourArea(c)>scale**2)
    if not data:
        raise ValueError('Sin contorno visible')
    ET.SubElement(svg,NS+'path',d=data,fill=color,attrib={'fill-rule':'evenodd'})
    return svg
