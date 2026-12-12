"""Run from the project root with python -m tools.benchmark_parts."""
from pathlib import Path
import tempfile,time
import app
from pipeline.run import decompose,run,ET,render,metrics

cases={'Referencia tipográfica':'669a45d7c58347089480d66570641957','Papa Johns':'a31a41b1857e4964b458674fd4df20bb','Eslogan Sol':'669a45d7c58347089480d66570641957','BCR':'fc9ad68453694a998e3ab841d94a0853',
       'Banco Popular':'6930989db70743448f6d40261c0d6952','Selenios':'ee74fc43acee4af48080646c9dc53d63',
       'Soluciones Digitales':'765926d9a00a4678a9b9f0c297de0c0a'}
app.JOBS['bench']={'logs':[]}
print('|Caso y región|Motor|IoU|F1|Formas|s|Fallos de intento|')
print('|---|---|---:|---:|---:|---:|---:|')
for name,key in cases.items():
    folder=app.JOBS_DIR/key
    source=next(folder.glob('source.*'))
    if name=='BCR':
        source=Path('outputs/bcr-directo/bcr.png')
    if name=='Referencia tipográfica':
        source=Path('outputs/papa-johns/papa-johns-eslogan-tipografico.png')
    size,parts=decompose(source)
    for i,part in enumerate(parts):
        for mode in ['Potrace','Auto CPU']:
            with tempfile.TemporaryDirectory(dir=app.JOBS_DIR) as tmp:
                test=dict(part)
                if mode=='Potrace':
                    test['kind']='forma_plana'
                root=None
                start=time.monotonic()
                try:
                    root,rows=run(app,'bench',[test],size,Path(tmp),dict(tries=3,threshold=.95,font_threshold=.88,fast=True,texts={}))
                    row=rows[0]
                    count=sum(el.tag.split('}')[-1] in ('path','ellipse','rect') for el in root.iter())
                    failures=sum('error' in a for a in row['attempts'])
                    values=f"{row['iou']:.3f}|{row['f1']:.3f}|{count}|{time.monotonic()-start:.2f}|{failures}"
                except ValueError:
                    values=f"—|—|0|{time.monotonic()-start:.2f}|1"
                print(f'|{name} {i+1}|{mode}|{values}|',flush=True)
