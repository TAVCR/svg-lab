import io, os, time, subprocess
from xml.etree import ElementTree as ET
import cairosvg
import numpy as np
from PIL import Image, ImageOps
from . import lettering, registered
from .parts import decompose, metrics
from .typefit import fit, ocr

NS='{http://www.w3.org/2000/svg}'


def render(svg,w,h):
    png=cairosvg.svg2png(bytestring=ET.tostring(svg),output_width=w,output_height=h)
    return np.asarray(Image.open(io.BytesIO(png)).convert('RGBA'))


def ink_path(home,work,svg,layer,color,scale,index,flat=False):
    import cv2
    # Smooth coverage before binarizing, with space outside the crop for edge tangents.
    high=cv2.resize(np.pad(layer.astype('float32'),2),None,fx=scale,fy=scale,interpolation=cv2.INTER_CUBIC)
    high=cv2.GaussianBlur(high,(0,0),scale*(.68 if flat else .44))
    source=work/f'ink-{index}.pbm'
    target=source.with_suffix('.svg')
    Image.fromarray(np.where(high>=.5,0,255).astype('uint8')).convert('1').save(source)
    subprocess.run([str(home/'potrace'),'-s','-t','1','-a','1.1','-O',str(scale*(.45 if flat else .29)),
                    '-o',str(target),str(source)],env=dict(os.environ,LD_LIBRARY_PATH=str(home/'lib')),
                   check=True,timeout=20,capture_output=True)
    group=ET.parse(target).find(NS+'g')
    if group is not None and len(group):
        group.set('fill','#%02x%02x%02x'%tuple(color.astype(int)))
        svg.append(group)


def ink_canvas(size):
    w,h=size
    scale=max(1,min(8,4200//max(w,h)))
    return ET.Element(NS+'svg',viewBox=f'{2*scale} {2*scale} {w*scale} {h*scale}'),scale


def soft_layers(rgb,mask,labels,palette):
    import cv2
    # Resolve antialiasing as a mixture of two locally supported solid inks.
    kernel=np.ones((7,7),np.uint8)
    colors=np.asarray(palette,dtype='float32')
    support=[cv2.dilate((mask & (np.linalg.norm(rgb-c,axis=2)<19)).astype('uint8'),kernel)>0 for c in colors]
    best=np.linalg.norm(rgb-colors[labels],axis=2)
    best+=np.where(np.choose(labels,support),0,60)
    first=labels.copy()
    second=labels.copy()
    amount=np.zeros(mask.shape,'float32')
    for i,c in enumerate(colors):
        for j in range(i):
            valid=mask & support[i] & support[j] & (best>2)
            if not valid.any():
                continue
            delta=colors[j]-c
            residual=rgb[valid]-c
            t=np.clip((residual*delta).sum(1)/(delta@delta),0,1)
            error=np.linalg.norm(residual-t[:,None]*delta,axis=1)
            ok=error+1<best[valid]
            loc=np.where(valid)
            idx=loc[0][ok],loc[1][ok]
            first[idx],second[idx],amount[idx],best[idx]=i,j,t[ok],error[ok]
    visible=np.where(amount>.5,second,first)
    for i in range(len(colors)):
        weight=np.where(first==i,1-amount,np.where(second==i,amount,0))*mask
        # Preserve isolated fine strokes at native pixel scale.
        weight=np.where((weight>.22)&(cv2.blur(weight,(3,3))<.36),np.minimum(1,weight*1.65),weight)
        weight[~support[i] & (weight<.75)]*=.45
        spread=cv2.dilate(weight,np.ones((3,3),np.uint8))
        yield np.maximum(weight,spread*.63*mask*(visible>i))


def palette_trace(home,im,work,original=None):
    """Trace illustrated flat artwork with independent nested ink layers."""
    import cv2
    rgba=np.asarray(im)
    mask=rgba[:,:,3]>0
    rgb=rgba[:,:,:3].astype('float32')
    colors,counts=np.unique(rgb[mask].astype('uint8'),axis=0,return_counts=True)
    palette=[]
    for i in counts.argsort()[::-1][:100]:
        c=colors[i].astype(float)
        if counts[i]<max(3,mask.sum()*.001):
            break
        if all(np.linalg.norm(c-v)>36 for v in palette):
            palette.append(c)
    if not 2<=len(palette)<=16:
        raise ValueError('Paleta continua')
    dist=np.full(mask.shape,np.inf)
    labels=np.zeros(mask.shape,int)
    for i,c in enumerate(palette):
        d=np.linalg.norm(rgb-c,axis=2)
        labels[d<dist]=i
        dist=np.minimum(dist,d)
    if np.mean(dist[mask]<25)<.64:
        raise ValueError('Tonos continuos')
    svg,scale=ink_canvas(im.size)
    from .isolated import isolated_layers, ring
    layers=isolated_layers(rgb,mask,palette,original)
    if layers:
        for i,(color,weight) in enumerate(layers):
            circle=ring(weight,scale,color)
            if circle is not None:
                svg.append(circle)
            else:
                ink_path(home,work,svg,weight,color,scale,i,flat=True)
        return svg
    alpha=mask.astype('float32')
    if original is not None:
        src=np.asarray(original)
        if np.mean(src[:,:,3]<64)>.02:
            fringe=cv2.dilate(mask.astype('uint8'),np.ones((3,3),np.uint8))>0
            alpha=src[:,:,3].astype('float32')/255*fringe
            mask=alpha>0
            rgb=src[:,:,:3].astype('float32')
            dist.fill(np.inf)
            for i,c in enumerate(palette):
                d=np.linalg.norm(rgb-c,axis=2)
                labels[d<dist]=i
                dist=np.minimum(dist,d)
    for i,layer in enumerate(soft_layers(rgb,mask,labels,palette)):
        ink_path(home,work,svg,layer*alpha,palette[i],scale,i)
    return svg


def generate(app,job_id,part,engine,work,text):
    work.mkdir(exist_ok=True)
    im=part['crop']
    w,h=im.size
    source=work/'ink.png'
    out=work/'output.svg'
    im.save(source)
    if engine=='smooth':
        svg,scale=ink_canvas(im.size)
        pixels=np.asarray(im)
        color=np.median(pixels[pixels[:,:,3]>0,:3],axis=0)
        ink_path(app.POTRACE_HOME,work,svg,np.asarray(part['coverage'])/255,color,scale,0,True)
        return svg
    if engine=='palette':
        return palette_trace(app.POTRACE_HOME,im,work,part.get('original'))
    if engine=='registro':
        return part['registered']
    if engine=='rotulo':
        return lettering.trace(app.POTRACE_HOME,part,work)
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
        from .managed import release
        release()
        free = app.gpu_status().get("free_mb")
        if free is not None and free < app.MIN_FREE_VRAM_MB:
            raise RuntimeError("VRAM insuficiente para Baidu")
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


def reconcile_inks(root, original):
    """Reuse nearby solid ink for tiny, poorly sampled vector details."""
    if original is None:
        return
    items=[]
    for group in root:
        box=tuple(float(group.get(k)) for k in ('x','y','width','height'))
        for node in group.iter():
            key='stroke' if node.get('fill')=='none' else 'fill'
            value=node.get(key,'')
            if len(value)!=7 or not value.startswith('#'):
                continue
            try:
                rgb=np.array(list(bytes.fromhex(value[1:])),float)
            except ValueError:
                continue
            if len(rgb)!=3:
                continue
            x,y,w,h=box
            if node is not group and len(group)>1:
                for child in group:
                    if child.tag==NS+'svg' and node in child.iter():
                        try:
                            dx,dy=float(child.get('x',0)),float(child.get('y',0))
                            w,h=float(child.get('width',w)),float(child.get('height',h))
                        except ValueError:
                            break
                        x,y=x+dx,y+dy
                        break
            items.append((node,key,value,rgb,x,y,w,h))
    if len(items)>256:
        return
    for node,key,value,rgb,x,y,w,h in items:
        if min(w,h)<1 or np.ptp(rgb)<40:
            continue
        choices=[]
        for _,_,ink,ref,u,v,a,b in items:
            if a*b<16*w*h or np.ptp(ref)<40:
                continue
            gap=np.hypot(max(u-x-w,x-u-a,0),max(v-y-h,y-v-b,0))
            if gap>2*max(w,h):
                continue
            hue=lambda c:(c-c.min())/np.ptp(c)
            if np.linalg.norm(hue(rgb)-hue(ref))>.13:
                continue
            delta=np.linalg.norm(rgb-ref)
            if delta>70:
                continue
            if delta>10:
                crop=np.asarray(original.crop((int(x),int(y),int(x+w),int(y+h))).convert('RGBA'),float)
                visible=crop[crop[:,:,3]>160,:3]
                # A solid alternative shade has a stable core. Keep it.
                if not len(visible) or np.mean(np.linalg.norm(visible-rgb,axis=1)<10)>.05:
                    continue
                if np.ptp(ref)<np.ptp(rgb) or np.percentile(np.linalg.norm(visible-ref,axis=1),2)>delta:
                    continue
            choices.append((delta,ink))
        if choices:
            node.set(key,min(choices)[1])


def run(app,job_id,parts,size,folder,options,direct=None,approve=None):
    root=ET.Element(NS+'svg',viewBox=f'0 0 {size[0]} {size[1]}')
    reports=[]
    job=app.JOBS[job_id]
    original=options.get('source_image')
    if original is None and job.get('input'):
        with Image.open(job['input']) as source:
            original=ImageOps.exif_transpose(source).convert('RGBA').resize(size)
    for i,part in enumerate(parts):
        start=time.monotonic()
        x,y,r,b=part['box']
        w,h=r-x,b-y
        target=np.asarray(part['crop'])[:,:,3]>96
        row=dict(id=i,box=part['box'],kind=part['kind'],attempts=[],score=-1)
        reports.append(row)
        if 'role' in part:
            row.update(role=part['role'],planner=part['planner'],pieces=len(part['components']))
            if part.get('planner_warning'):
                row['planner_warning']=part['planner_warning']
        order={'primitiva':['primitiva'],'texto_fuente':['tipografia'],
               'forma_plana':['baidu'],'compleja':['vtracer','baidu']}[part['kind']]+['potrace']
        if direct and part['kind'] in ('texto_fuente','forma_plana') and options['tries']>=3:
            order.insert(1,'vtracer')
        if options.get('fast'):
            order=[m for m in order if m!='baidu']
        if part.get('role')=='art':
            if original is not None:
                part['original']=original.crop((x,y,r,b))
            order=['palette','vtracer']
        if 'role' in part and part['kind']=='forma_plana':
            order=['vtracer','potrace','baidu']
        if original is not None and part['kind']=='forma_plana':
            region=original.crop((x,y,r,b))
            symbol=registered.registration(part['crop'],region)
            if symbol is None and part.get('role')=='mark':
                symbol=registered.tiny_registration(region)
                if symbol is not None:
                    row['inferred_symbol']=True
            if symbol is not None:
                target=np.asarray(lettering.coverage(part['crop'],region))>=128
                part['registered']=symbol
                order=['registro']
                row['kind']='marca_registrada'
            elif (len(part.get('components',[]))>=3 or part.get('role')=='script') and h>=32:
                part['original']=region
                part['coverage']=lettering.coverage(part['crop'],region)
                target=np.asarray(part['coverage'])>=128
                order=['rotulo','smooth','vtracer','potrace','baidu']
            elif part.get('role')=='flat':
                part['coverage']=lettering.coverage(part['crop'],region)
                target=np.asarray(part['coverage'])>=128
                order=['smooth','vtracer','potrace']
        if original is not None and part['kind']=='texto_fuente' and options['tries']>1:
            # Font matching can fail for custom lettering. Recover the original
            # edge coverage before any binary resizing destroys it.
            pixels=np.asarray(part['crop'])
            ink=pixels[pixels[:,:,3]>127,:3].astype(float)
            if len(ink) and np.percentile(np.linalg.norm(ink-np.median(ink,axis=0),axis=1),75)<32:
                part['coverage']=lettering.coverage(part['crop'],original.crop((x,y,r,b)))
                target=np.asarray(part['coverage'])>=128
                order.insert(1,'smooth')
        counts = options.get("preferences", {})
        if counts and len(order)>2:
            category = part.get("role", part["kind"])
            order[1:] = sorted(order[1:], key=lambda name: -counts.get(f"{category}/{name}", 0))
        best=None
        for n in range(options['tries']):
            if not order:
                break
            if app.JOBS[job_id].get('cancel_requested'):
                raise InterruptedError()
            work=folder/f'auto-{i}-{n}'
            if n==1 and part['kind']=='texto_fuente' and 'smooth' in order:
                order.insert(0,order.pop(order.index('smooth')))
            elif direct and (n or ('role' not in part and part['kind']=='compleja')):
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
                if part.get('role')=='art' and target.any():
                    predicted=render(svg,w,h)[:,:,:3].astype(float)
                    diff=abs(predicted-np.asarray(part['crop'])[:,:,:3])
                    m['color']=float(1-diff[target].mean()/255)
                    score=min(m['iou'],m['f1'],m['coverage'],m['color']) * (1 if m['holes'] else .97)
                attempt.update(m,score=score)
                if score>row['score']:
                    best=svg
                    part["candidate"]=Image.fromarray(render(svg,w,h))
                    row.update(attempt)
                    row.pop('font',None)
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
    reconcile_inks(root,original)
    return root,reports
