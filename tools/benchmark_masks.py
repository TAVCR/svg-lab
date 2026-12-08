"""Replay frozen local Qwen plans against saved designer masks, without inference."""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app

CASES = [
    ('Papa Johns, rotulo', 'f4d3f227359a448fb7612e6cfd521455','5f25a9aba369411495fb77f2cbc0130b', 8),
    ('Papa Johns, eslogan', '61e71e0fd3bd4e72aa2fce9963a4b834','66f09076022f4fc6a69bbbd93dcc4e95', 0),
    ('BCR','fc9ad68453694a998e3ab841d94a0853',None,0),
    ('Selenios','ee74fc43acee4af48080646c9dc53d63',None,0),
    ('BP','6930989db70743448f6d40261c0d6952',None,0),
]

def footprints(regions, size, ink):
    masks = []
    for region in regions:
        canvas = Image.new('1',size)
        pts = [(round(x*(size[0]-1)),round(y*(size[1]-1))) for x,y in region['points']]
        getattr(ImageDraw.Draw(canvas),region['shape'])(pts,fill=1)
        masks.append(np.asarray(canvas) & ink)
    return masks

def report(regions, img, reference):
    rgba = np.asarray(img)
    rgb=np.asarray(Image.alpha_composite(Image.new('RGBA',img.size,'white'),img).convert('RGB'))
    border=np.concatenate((rgb[0],rgb[-1],rgb[:,0],rgb[:,-1]))
    bg=np.median(border,axis=0)
    ink = rgba[:,:,3]>32 if np.mean(rgba[:,:,3]<20)>.05 else np.max(abs(rgb-bg),axis=2)>44
    masks = footprints(regions,img.size,ink)
    votes = np.sum(masks,axis=0)
    out = dict(regions=len(masks),coverage=round(np.count_nonzero(votes)/max(ink.sum(),1),4),
               overlap=round(np.count_nonzero(votes>1)/max(ink.sum(),1),4))
    if reference:
        refs=footprints(reference,img.size,ink)
        # One-to-one pairing so two designer regions cannot claim the same proposal.
        edges=sorted([(np.count_nonzero(a&b)/max(1,np.count_nonzero(a|b)),i,j)
                      for i,a in enumerate(refs) for j,b in enumerate(masks)],reverse=True)
        used, taken, scores=set(),set(),[]
        boundary=[]
        kernel=np.ones((3,3),np.uint8)
        for score,i,j in edges:
            if i in used or j in taken: continue
            used.add(i);taken.add(j);scores.append(score)
            a,b=[x.astype(np.uint8) for x in [refs[i],masks[j]]]
            a=a-cv2.erode(a,kernel);b=b-cv2.erode(b,kernel)
            prec=(b*cv2.dilate(a,kernel)).sum()/max(1,b.sum())
            rec=(a*cv2.dilate(b,kernel)).sum()/max(1,a.sum())
            boundary.append(2*prec*rec/max(1e-12,prec+rec))
        n=max(len(refs),len(masks))
        out.update(iou=round(sum(scores)/n,4),boundary_f1=round(sum(boundary)/n,4),
                   regions_below_95=n-sum(s>=.95 for s in scores))
    return out

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--hybrid',action='store_true')
    opts=parser.parse_args()
    for name,plan,manual,exact in CASES:
        folder=ROOT/'data/jobs'/plan
        src=next(folder.glob('source.*'))
        img=ImageOps.exif_transpose(Image.open(src)).convert('RGBA')
        w,h=img.size
        analysis=json.loads((folder/'layer-analysis.json').read_text())
        regions=app._snap_regions_to_visible_shapes(src,exact) or [
            dict(shape='rectangle',points=[[l/w,t/h],[r/w,b/h]]) for l,t,r,b in [p['bounds'] for p in analysis['parts']]]
        ref=json.loads((ROOT/'data/jobs'/manual/'completed.json').read_text())['result']['regions'] if manual else None
        # Independent approximate crop annotations, evaluated on visible ink.
        # BCR has touching bounding boxes around the red block and blue lettering:
        # use the slanted separator rather than a vertical boundary.
        if name=='BCR':
            groups=[[(0,80),(681,80),(624,380),(0,380)],
                    [(681,80),(1279,80),(1279,380),(624,380)],
                    [(350,382),(639,382),(639,450),(350,450)],
                    [(640,382),(1210,382),(1210,450),(640,450)]]
            ref=[dict(shape='polygon',points=[[x/(w-1),y/(h-1)] for x,y in poly]) for poly in groups]
        if name=='Selenios':
            ref=[dict(shape='rectangle',points=[[0,0],[.29,1]]),
                 dict(shape='rectangle',points=[[.29,0],[1,1]])]
        print(name,'baseline',report(regions,img,ref),flush=True)
        if opts.hybrid:
            from hybrid_masks import refine
            boxes=json.loads((folder/'qwen-regions.json').read_text())
            boxes=[[round(v*s/1000) for v,s in zip(box,(w,h,w,h))] for box in boxes]
            regions,qa=refine(src,regions,boxes,exact)
            print(name,'hybrid',report(regions,img,ref),qa,flush=True)
