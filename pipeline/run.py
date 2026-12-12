import io, os, time, subprocess
from xml.etree import ElementTree as ET
import cairosvg
import numpy as np
from PIL import Image
from .parts import decompose, metrics
from .typefit import fit, ocr

NS='{http://www.w3.org/2000/svg}'


def render(svg,w,h):
    png=cairosvg.svg2png(bytestring=ET.tostring(svg),output_width=w,output_height=h)
    return np.asarray(Image.open(io.BytesIO(png)).convert('RGBA'))


def generate(app,job_id,part,engine,work,text):
    work.mkdir(exist_ok=True)
    im=part['crop']
    w,h=im.size
    source=work/'ink.png'
    out=work/'output.svg'
    im.save(source)
    if engine=='tipografia':
        svg,name=fit(im.tobytes(),im.size,text or ocr(im),os.getenv('SVG_LAB_FONTS',''))
        part['font']=name
        return ET.fromstring(svg)
    if engine=='primitiva':
        rgba=np.asarray(im)
        ink=rgba[:,:,3]>0
        color='#%02x%02x%02x'%tuple(np.median(rgba[ink,:3],axis=0).astype(int))
        shape=f'rect width="{w}" height="{h}"' if ink.mean()>.985 else f'ellipse cx="{w/2}" cy="{h/2}" rx="{w/2}" ry="{h/2}"'
        return ET.fromstring(f'<svg xmlns="{NS[1:-1]}" viewBox="0 0 {w} {h}"><{shape} fill="{color}"/></svg>')
    if engine=='baidu':
        rgb=Image.new('RGB',(w+32,h+32),'white')
        rgb.paste(im,(16,16),im.getchannel('A'))
        rgb.save(source)
        subprocess.run([str(app.PYTHON),'-u',str(app.MODEL_SCRIPT),str(source)],cwd=work,
                       env=dict(os.environ,HF_HOME=str(app.HF_HOME),HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1'),
                       stdout=subprocess.DEVNULL,timeout=180,check=True)
    elif engine=='vtracer':
        app._run_vtracer(job_id,source,out,fidelity=True)
    else:
        scale=min(4,1600/max(w,h))
        im.resize((max(1,round(w*scale)),max(1,round(h*scale)))).save(source)
        app._trace_flat_inks(job_id,source,work,out,curves=True,sharp_text=True)
    checked=work/'checked.svg'
    stats=app.sanitize_and_crop(out,checked,True)
    if app._vector_issues(checked):
        raise ValueError('Salida sin contornos independientes')
    svg=ET.parse(checked).getroot()
    x,y,width,height=map(float,stats['viewBox'].split())
    rw,rh=max(1,round(width)),max(1,round(height))
    l,t,r,b=Image.fromarray(render(svg,rw,rh)[:,:,3]).getbbox()
    svg.set('viewBox',f'{x+l*width/rw} {y+t*height/rh} {(r-l)*width/rw} {(b-t)*height/rh}')
    svg.set('preserveAspectRatio','none')
    return svg


def run(app,job_id,parts,size,folder,options,direct=None,approve=None):
    root=ET.Element(NS+'svg',viewBox=f'0 0 {size[0]} {size[1]}')
    reports=[]
    for i,part in enumerate(parts):
        start=time.monotonic()
        x,y,r,b=part['box']
        w,h=r-x,b-y
        target=np.asarray(part['crop'])[:,:,3]>96
        row=dict(id=i,box=part['box'],kind=part['kind'],attempts=[],score=-1)
        reports.append(row)
        order={'primitiva':['primitiva'],'texto_fuente':['tipografia'],
               'forma_plana':['baidu'],'compleja':['vtracer','baidu']}[part['kind']]+['potrace']
        if direct and part['kind'] in ('texto_fuente','forma_plana') and options['tries']>=3:
            order.insert(1,'vtracer')
        if options.get('fast'):
            order=[m for m in order if m!='baidu']
        best=None
        for n in range(options['tries']):
            if not order:
                break
            if app.JOBS[job_id].get('cancel_requested'):
                raise InterruptedError()
            work=folder/f'auto-{i}-{n}'
            if direct and (n or part['kind']=='compleja'):
                direct(part,row,order,work)
            engine=order.pop(0)
            if n and approve and not approve(row,engine):
                break
            attempt=dict(engine=engine)
            row['attempts'].append(attempt)
            try:
                svg=generate(app,job_id,part,engine,work,options['texts'].get(str(i),''))
                for key,val in dict(x=x,y=y,width=w,height=h).items():
                    svg.set(key,str(val))
                svg.set('x','0')
                svg.set('y','0')
                prediction=render(svg,w,h)[:,:,3]>127
                m=metrics(target,prediction)
                score=min(m['iou'],m['f1'],m['coverage'],1 if m['holes'] else .89)
                attempt.update(m,score=score)
                if score>row['score']:
                    best=svg
                    row.update(attempt)
                    if engine=='tipografia':
                        row['font']=part['font']
                    part['diff']=Image.fromarray(np.stack([target,prediction,prediction],2).astype('uint8')*255)
                cutoff=options.get('font_threshold',options['threshold']) if engine=='tipografia' else options['threshold']
                if score>=cutoff:
                    break
            except Exception as exc:
                attempt['error']=str(exc)[:200]
        row['seconds']=round(time.monotonic()-start,2)
        row['threshold']=options.get('font_threshold',options['threshold']) if row.get('engine')=='tipografia' else options['threshold']
        row['accepted']=row['score']>=row['threshold']
        if best is not None:
            app._scope_svg_ids(best,f'component{i}-')
            best.set('x',str(x))
            best.set('y',str(y))
            root.append(best)
    if not len(root):
        raise ValueError(str(reports[0]['attempts']) if reports else 'Sin regiones visibles')
    return root,reports
