import os, time, subprocess
from .run import run, decompose, ET, render
from .director import choose
from .typefit import ocr


def request(job, payload):
    from .managed import release
    release()
    job['reply']=None
    job['question']=payload
    deadline=time.monotonic()+600
    try:
        while job['reply'] is None:
            if job['cancel_requested']:
                raise InterruptedError()
            if time.monotonic()>deadline:
                raise ValueError('Se agotó el tiempo para revisar la propuesta.')
            time.sleep(.2)
        return job['reply']
    finally:
        job['question']=None


def process(app,job_id,raw):
    job=app.JOBS[job_id]
    from .planner import plan_image
    size,parts=(plan_image(job['input'],job['folder'],app._ask_qwen) if job['engine_requested']=='decompose' else decompose(job['input']))
    options=job['fit_options']
    single=job['engine_requested']=='font-fit'
    if single:
        from PIL import Image
        canvas=Image.new('RGBA',size)
        for part in parts:
            canvas.alpha_composite(part['crop'],tuple(part['box'][:2]))
        box=canvas.getbbox()
        if not box:
            raise ValueError('No se detectó texto.')
        parts=[dict(kind='texto_fuente',box=box,crop=canvas.crop(box))]
        options['tries']=1
    texts={}
    for i,part in enumerate(parts):
        if part['kind']=='texto_fuente':
            try:
                texts[str(i)]=ocr(part['crop'])
            except (OSError,RuntimeError,subprocess.SubprocessError):
                texts[str(i)]=''
    if texts and (single or options['confirm'] or not all(texts.values())):
        texts=request(job,dict(texts=texts))
    options['texts']=texts
    def approval(row,engine):
        return request(job,dict(region=row['id'],score=row['score'],engine=engine))['allow']
    def director(*args):
        choose(app._ask_qwen,*args)
    root,reports=run(app,job_id,parts,size,job['folder'],options,director,
                     approval if options['manual'] else None)
    from .details import enrich
    enrich(app,job_id,parts,root,reports,job)
    job['parts_report']=reports
    job['failed_region_indices']=[r['id'] for r in reports if r['score']<0]
    ET.ElementTree(root).write(raw,encoding='utf-8')
    if app._vector_issues(raw) or not render(ET.parse(raw).getroot(),*size)[:,:,3].any():
        raise ValueError('El ensamblaje está vacío o contiene elementos sin convertir.')
