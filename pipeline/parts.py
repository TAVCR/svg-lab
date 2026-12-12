import cv2
import numpy as np
from PIL import Image, ImageOps


def holes(mask):
    _, tree = cv2.findContours(mask.astype('uint8'), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    return 0 if tree is None else int((tree[0,:,3] >= 0).sum())


def metrics(a, b):
    a, b = a > 0, b > 0
    kernel = np.ones((3,3), np.uint8)
    def edge(m):
        return m & ~cv2.erode(m.astype('uint8'), kernel, borderValue=0).astype(bool)
    def hit(x, y):
        return float((x & (cv2.dilate(y.astype('uint8'), kernel)>0)).sum()/max(1,x.sum()))
    x, y = edge(a), edge(b)
    p, r = hit(x,y), hit(y,x)
    return dict(iou=float((a & b).sum()/max(1,(a | b).sum())), f1=2*p*r/max(1e-8,p+r),
                holes=holes(a)==holes(b), coverage=float((a & b).sum()/max(1,a.sum())))


def decompose(source):
    image = ImageOps.exif_transpose(Image.open(source)).convert('RGBA')
    image.thumbnail((2048,2048))
    data = np.asarray(image)
    rgb = data[:,:,:3].copy()
    border = np.concatenate([data[0],data[-1],data[:,0],data[:,-1]])
    bg = np.median(border[:,:3],axis=0)
    distance = np.max(abs(rgb-bg),axis=2)
    transparent = np.mean(data[:,:,3]<32) > .05
    ink = data[:,:,3]>100 if transparent else (distance>48) & (data[:,:,3]>100)
    if not ink.any():
        raise ValueError('No se detectó tinta.')
    colors, counts = np.unique(rgb[ink]//32,axis=0,return_counts=True)
    palette = colors[counts.argsort()[::-1][:6]].astype(float)*32+16
    labels = np.zeros(ink.shape,np.uint8)
    best = np.full(ink.shape,np.inf)
    for i,color in enumerate(palette):
        d = np.linalg.norm(rgb-color,axis=2)
        labels[d<best] = i
        best = np.minimum(best,d)
    complex_art = counts[counts.argsort()[-4:]].sum()<.8*ink.sum()
    # Separate touching flat inks. Assign antialiased edges to their nearest solid ink.
    ids = np.zeros(ink.shape, np.int32)
    stats = [[0]*5]
    centers = []
    for color in palette:
        if np.linalg.norm(color-bg)<75 and not transparent:
            continue
        if any(np.linalg.norm((color-bg)-(old-bg)*np.clip((color-bg)@(old-bg)/max(1,(old-bg)@(old-bg)),0,1))<52 for old in centers):
            continue
        if all(np.linalg.norm(color-old)>125 for old in centers):
            centers.append(color)
    if not centers:
        centers=[palette[0]]
    if not complex_art and len(centers)>1:
        best.fill(np.inf)
        for index,color in enumerate(centers):
            direction=color-bg
            alpha=np.clip(((rgb-bg)*direction).sum(2)/max(1,direction@direction),0,1)
            delta=np.linalg.norm(rgb-(bg+alpha[:,:,None]*direction),axis=2)
            labels[delta<best]=index
            best=np.minimum(best,delta)
    else:
        labels.fill(0)
    _, connected=cv2.connectedComponents(ink.astype('uint8'))
    votes=np.bincount((connected*len(centers)+labels).ravel(),
                      minlength=(connected.max()+1)*len(centers)).reshape(-1,len(centers))
    dominant=votes.argmax(1)
    uniform=votes.max(1)>=.85*votes.sum(1)
    labels=np.where(uniform[connected],dominant[connected],labels)
    for label in np.unique(labels[ink]):
        layer=ink & (labels==label)
        _, local, boxes, _=cv2.connectedComponentsWithStats(layer.astype('uint8'))
        ids[layer]=local[layer]+len(stats)-1
        stats.extend(boxes[1:])
    stats=np.asarray(stats)
    n=len(stats)
    groups = []
    for i in sorted(range(1,n),key=lambda j:stats[j,0]):
        x,y,w,h,area = map(int,stats[i])
        if area<2:
            continue
        roi = np.s_[y:y+h,x:x+w]
        mask = ids[roi]==i
        color = int(labels[roi][mask][0])
        item = dict(id=i,box=[x,y,w,h],area=area,holes=holes(mask),
                    color=rgb[roi][mask].mean(0).round().astype(int).tolist())
        for group in groups:
            a,b,c,d = group[0]['box']
            if (np.linalg.norm(centers[color]-group[0]['ink'])<85 and
                abs(y+h-b-d)<.45*d and h>=.42*d and
                any(max(x-u-cw,u-x-w)<1.3*d for u,_,cw,_ in (m['box'] for m in group))):
                group.append(item)
                break
        else:
            item['ink']=centers[color].tolist()
            groups.append([item])
        if len(groups)>100:
            complex_art=True
            break
    # Merge runs joined by a later glyph, including dots and punctuation.
    for group in groups[:]:
        if group not in groups or len(group)<2:
            continue
        a,b,c,d=group[0]['box']
        for other in groups[:]:
            if other is group:
                continue
            x,y,w,h=other[0]['box']
            if (b-.3*d<=y and y+h<=b+1.4*d and
                np.linalg.norm(np.subtract(group[0]['color'],other[0]['color']))<95 and
                any(max(v-u-cw,u-v-vw)<1.3*d for u,_,cw,_ in (m["box"] for m in group) for v,_,vw,_ in (m["box"] for m in other))):
                group.extend(other)
                groups.remove(other)
    if complex_art:
        groups=[[dict(id=0,box=list(cv2.boundingRect(ink.astype('uint8'))))]]
    parts=[]
    for group in groups:
        boxes=np.array([m['box'] for m in group])
        x,y=boxes[:,:2].min(0)
        r,b=(boxes[:,:2]+boxes[:,2:]).max(0)
        roi=np.s_[y:b,x:r]
        mask=ink[roi] if complex_art else np.isin(ids[roi],[m['id'] for m in group])
        kind='forma_plana'
        if complex_art:
            kind='compleja'
        elif len(group)>=3 and (b-y)<.65*max(m['box'][3] for g in groups for m in g) or (len(group)>=3 and r-x>6*(b-y)):
            kind='texto_fuente'
        elif len(group)==1 and not holes(mask):
            yy,xx=np.indices(mask.shape)
            ellipse=((xx+.5)/(r-x)-.5)**2+((yy+.5)/(b-y)-.5)**2<=.25
            if mask.mean()>.985 or (ellipse==mask).mean()>.98:
                kind='primitiva'
        pixels=rgb[roi].copy()
        if not complex_art:
            core=mask & (distance[roi]>.80*distance[roi][mask].max()) if not transparent else mask
            if core.any():
                pixels[mask]=np.median(pixels[core],axis=0)
        parts.append(dict(box=list(map(int,[x,y,r,b])),kind=kind,components=group,
                          crop=Image.fromarray(np.dstack([pixels,mask.astype('uint8')*255]))))
    return image.size, sorted(parts,key=lambda m:(m['box'][1],m['box'][0]))
