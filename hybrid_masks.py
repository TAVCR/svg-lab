"""Refine Qwen's semantic proposals against visible source pixels on the CPU."""
import time

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageOps


MAX_REGIONS = 48

def _raster(region, size):
    w,h=size
    points=[(round(x*(w-1)),round(y*(h-1))) for x,y in region['points']]
    canvas=Image.new('L',size)
    getattr(ImageDraw.Draw(canvas),region['shape'])(points,fill=1)
    return np.asarray(canvas)


def _measure(regions, ink):
    h,w=ink.shape
    votes=np.zeros_like(ink)
    for region in regions:
        votes+=_raster(region,(w,h))
    total=max(1,int(ink.sum()))
    return {'coverage':float(np.count_nonzero((votes>0)&ink)/total),
            'overlap':float(np.count_nonzero((votes>1)&ink)/total)}


def _outline(binary, multipart):
    contours,_=cv2.findContours(binary,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    edge=cv2.convexHull(np.concatenate(contours)) if multipart else max(contours,key=cv2.contourArea)
    epsilon=.35
    while True:
        points=cv2.approxPolyDP(edge,epsilon,True).reshape(-1,2)
        if len(points)<=100:
            return points if len(points)>=3 else None
        epsilon*=1.5


def _owners(labels, stats, boxes, exact):
    ids=list(range(1,len(stats)))
    if exact and len(ids)==exact:
        return [[i] for i in ids]
    # Use foreground intersections rather than intersections between bounding boxes.
    scores=np.zeros((len(ids),len(boxes)))
    for j,(l,t,r,b) in enumerate(boxes):
        hits=np.bincount(labels[t:b,l:r].ravel(),minlength=len(stats))[1:]
        area=stats[1:,4]
        scores[:,j]=hits/area + .15*hits/max(1,(r-l)*(b-t))
        cx=stats[1:,0]+stats[1:,2]/2
        cy=stats[1:,1]+stats[1:,3]/2
        scores[:,j]-=.02*np.hypot((cx-(l+r)/2)/max(1,r-l),(cy-(t+b)/2)/max(1,b-t))
    owner=scores.argmax(axis=1)
    if exact==len(boxes) and len(ids)>=exact:
        # Distinct anchors prevent an overlapping proposal swallowing a neighbouring glyph.
        anchored=set(); occupied=set()
        for flat in np.argsort(-scores,axis=None):
            i,j=np.unravel_index(flat,scores.shape)
            if scores[i,j]<=0: break
            if i not in anchored and j not in occupied:
                owner[i]=j; anchored.add(i); occupied.add(j)
            if len(occupied)==exact: break
    return [[i for i in ids if owner[i-1]==j] for j in sorted(set(owner))]


def _split_at_clear_gaps(groups, stats, requested):
    """Increase the count without splitting connected ink or isolating specks."""
    groups = list(groups)
    minimum = max(4, int(stats[1:, 4].sum() * .0002))
    while len(groups) < requested:
        best = None
        for index, group in enumerate(groups):
            for axis in (0, 1):
                ordered = sorted(group, key=lambda component: stats[component, axis])
                end = 0
                for split, component in enumerate(ordered[:-1], 1):
                    end = max(end, stats[component, axis] + stats[component, axis+2])
                    gap = stats[ordered[split], axis] - end
                    if gap <= 0 or (best and gap <= best[0]):
                        continue
                    left, right = ordered[:split], ordered[split:]
                    if min(max(stats[left, 4]), max(stats[right, 4])) >= minimum:
                        best = (gap, index, left, right)
        if best is None:
            break
        _, index, left, right = best
        groups[index:index+1] = [left, right]
    return groups


def refine(source, baseline, boxes, exact=0):
    start=time.perf_counter()
    qa={'retries':0}
    def finish(regions,reason):
        qa.update(elapsed_ms=round((time.perf_counter()-start)*1000,1),fallback_reason=reason)
        if reason:
            qa['message']='Se conserva la propuesta inicial. Revisa los límites en el editor.'
        else:
            qa['message']=f"OpenCV ajustó {len(regions)} regiones. Cobertura estimada de tinta: {qa['coverage']:.1%}."
        if exact and len(regions) != exact:
            qa["message"] += f" Se obtuvieron {len(regions)} de {exact} regiones. Ajusta la división en el editor."
        return regions,qa

    with Image.open(source) as raw:
        image=ImageOps.exif_transpose(raw).convert('RGBA')
    orig_w,orig_h=image.size
    image.thumbnail((2048,2048),Image.Resampling.LANCZOS)
    w,h=image.size
    if min(w,h)<3 or not boxes:
        return finish(baseline,'insufficient_geometry')
    arr=np.asarray(image);alpha=arr[:,:,3]
    rgb=np.asarray(Image.alpha_composite(Image.new('RGBA',image.size,'white'),image).convert('RGB'))
    if np.mean(alpha<32)>.05:
        ink=(alpha>=24).astype('uint8')
    else:
        edge=np.concatenate((rgb[0],rgb[-1],rgb[:,0],rgb[:,-1])).astype('int16')
        bg=np.median(edge,axis=0)
        if np.mean(np.max(abs(edge-bg),axis=1)<24)<.75:
            return finish(baseline,'uncertain_background')
        ink=(np.max(abs(rgb.astype('int16')-bg),axis=2)>30).astype('uint8')
    count,labels,stats,_=cv2.connectedComponentsWithStats(ink,connectivity=8)
    if count<=1 or count>4001:
        return finish(baseline,'component_density')
    boxes=np.rint(np.array(boxes)*[w/orig_w,h/orig_h,w/orig_w,h/orig_h]).astype(int)
    boxes=np.clip(boxes,[0,0,0,0],[w,h,w,h])
    groups=_owners(labels,stats,boxes,exact)
    if len(groups)==1 and exact!=1:
        # Recover separate visible shapes when the semantic proposal spans the logo.
        substantial=[i for i in range(1,count) if stats[i,4]>=max(4,ink.sum()*.0002)]
        if (2<=len(substantial)<=MAX_REGIONS and (not exact or len(substantial)<=exact)
                and max(stats[substantial,4])<ink.sum()*.75):
            groups=[[i] for i in substantial]
            for i in set(range(1,count))-set(substantial):
                x,y,wc,hc,_=stats[i]
                nearest=min(range(len(groups)),key=lambda j: np.linalg.norm(
                    stats[groups[j][0],:2]+stats[groups[j][0],2:4]/2-[x+wc/2,y+hc/2]))
                groups[nearest].append(i)

    if exact and len(groups)<exact:
        groups = _split_at_clear_gaps(groups, stats, exact)
    if not 1<=len(groups)<=MAX_REGIONS or (exact and abs(len(groups)-exact)>abs(len(baseline)-exact)):
        return finish(baseline,'semantic_count')
    regions=[]; scores=[]
    for group in groups:
        lut=np.zeros(count,np.uint8);lut[group]=1
        target=lut[labels]
        best=None;best_score=-1
        for radius in range(3):
            kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*radius+1,)*2)
            points=_outline(cv2.dilate(target,kernel),len(group)>1)
            if points is None: continue
            region={'shape':'polygon','points':(points/[w-1,h-1]).tolist()}
            selected=_raster(region,(w,h)) & ink
            score=np.count_nonzero(selected & target)/max(1,np.count_nonzero(selected | target))
            if score>best_score:
                best_score=score;best=region
            if score>=.9999: break
            qa['retries']+=int(radius<2)
        if best is None: return finish(baseline,'unrepresentable_detail')
        regions.append(best);scores.append(best_score)
    before=_measure(baseline,ink);after=_measure(regions,ink)
    qa.update(before=before,**after,lowest_group_iou=round(min(scores),4))
    if after['coverage']+.002<before['coverage'] or after['overlap']>before['overlap']+.001:
        return finish(baseline,'quality_guard')
    return finish(regions,'')
