"""Match higher-resolution crops and promote only validated vector replacements."""
import numpy as np
from PIL import Image
from .planner import extract
from .run import run,render


def prepare(path):
    im,labels,atoms=extract(path)
    mask=labels!=0
    box=Image.fromarray(mask).getbbox()
    if not box:
        raise ValueError('Sin contenido visible')
    original=im.crop(box)
    mask=np.array(Image.fromarray(mask).crop(box))
    pixels=np.array(original)
    if np.all(pixels[:,:,3]==255):
        import cv2
        contours=cv2.findContours(mask.astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]
        enclosed=cv2.drawContours(np.zeros_like(mask,dtype='uint8'),contours,-1,1,-1)>0
    else:
        enclosed=mask
    pixels[:,:,3]=255*enclosed
    return original,Image.fromarray(pixels),mask


def similarity(a,b):
    def thumbnail(im):
        return np.asarray(im.convert('RGBA').resize((96,96),Image.Resampling.LANCZOS),float)/255
    x,y=thumbnail(a),thumbnail(b)
    union=np.maximum(x[:,:,3],y[:,:,3]).sum()
    if union<1:
        return 0.
    alpha=np.abs(x[:,:,3]-y[:,:,3]).sum()
    rgb=np.abs(x[:,:,:3]*x[:,:,3:]-y[:,:,:3]*y[:,:,3:]).mean(2).sum()
    return float(1-(.55*alpha+.45*rgb)/union)


def enrich(app,job_id,parts,root,reports,job):
    files=job.get('details',[])
    if not files:
        return
    nodes=dict(zip((r['id'] for r in reports if r['score']>=0),list(root)))
    notes=reports[0]['references']=[]
    promoted={}
    for index,(name,path) in enumerate(files):
        if job['cancel_requested']:
            raise InterruptedError()
        note=dict(name=name,status='Sin coincidencia segura. Se conserva el original.')
        notes.append(note)
        try:
            src,filled,mask=prepare(path)
            bare=src.copy()
            bare.putalpha(Image.fromarray(mask.astype('uint8')*255))
            w,h=src.size
            matches=[]
            for i,p in enumerate(parts):
                a,b=p['crop'].size
                if abs(np.log((w/h)/(a/b)))>.1:
                    continue
                ref=filled if p.get('role')=='art' else bare
                matches.append((similarity(p['crop'],ref),i))
            matches.sort(reverse=True)
            if not matches or matches[0][0]<.80:
                continue
            if len(matches)>1 and matches[0][0]-matches[1][0]<.055:
                note.update(status='Varias regiones similares. Usa un recorte más distintivo.')
                continue
            match,i=matches[0]
            p=parts[i]
            a,b=p['crop'].size
            note.update(region=i+1,match=round(match,3))
            if min(w/a,h/b)<1.15:
                note.update(status='La referencia no aporta más resolución.')
                continue
            ref=filled if p.get('role')=='art' else bare
            detail=dict(p,box=[0,0,w,h],crop=ref,components=[],original=src)
            if p.get('role')=='script':
                detail['kind']='forma_plana'
            opts=dict(job['fit_options'],source_image=src,texts={'0':job['fit_options']['texts'].get(str(i),'')})
            folder=job['folder']/f'detail-{index}'
            folder.mkdir(exist_ok=True)
            result,review=run(app,job_id,[detail],src.size,folder,opts)
            svg=result[0]
            def compare(node):
                copy=node.attrib.copy()
                try:
                    node.attrib.update(x='0',y='0',width=str(w),height=str(h))
                    return Image.fromarray(render(node,w,h))
                finally:
                    node.attrib.clear()
                    node.attrib.update(copy)
            candidate=compare(svg)
            fidelity=similarity(candidate,ref)
            baseline=similarity(compare(nodes[i]),ref) if i in nodes else 0
            if fidelity<max(.84,baseline-.01) or similarity(candidate,p['crop'])<match-.04:
                note.update(status='El trazado alternativo pierde fidelidad. Se conserva la versión anterior.')
                continue
            quality=(round(fidelity*match,2),w*h)
            if i in promoted:
                prior,rank=promoted[i]
                if quality<=rank:
                    note.update(status='Se conservó otra referencia de mayor calidad.')
                    continue
                notes[prior].update(status='Se eligió otra referencia de mayor calidad.')
            promoted[i]=(index,quality)
            svg.attrib.update(x=str(p['box'][0]),y=str(p['box'][1]),width=str(a),height=str(b),preserveAspectRatio='none')
            app._scope_svg_ids(svg,f'detail{index}-')
            nodes[i]=svg
            reports[i].update({k:v for k,v in review[0].items() if k not in ('id','box','pieces','references')})
            note.update(status='Aplicada',width=w,height=h)
        except InterruptedError:
            raise
        except Exception as exc:
            note.update(status='No se pudo procesar el detalle. Se conserva la versión anterior.',error=str(exc)[:120])
    root[:]=[nodes[i] for i in sorted(nodes)]
