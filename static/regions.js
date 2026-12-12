const MAX_EDITABLE_REGIONS = 48;
const regionElement = id => document.getElementById(id);
const regionSvg = (tag, attrs) => {
  const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [name, value] of Object.entries(attrs)) node.setAttribute(name, value);
  return node;
};

function regionOutline(region) {
  if (region.shape === 'polygon') return region.points;
  const [[x1, y1], [x2, y2]] = region.points;
  if (region.shape === 'rectangle') return [[x1,y1],[x2,y1],[x2,y2],[x1,y2]];
  return Array.from({length: 48}, (_, i) => {
    const angle = i * Math.PI / 24;
    return [(x1+x2+(x2-x1)*Math.cos(angle))/2, (y1+y2+(y2-y1)*Math.sin(angle))/2];
  });
}

function splitRegion(outline, a, b) {
  const distance = ([x,y]) => (b[0]-a[0])*(y-a[1]) - (b[1]-a[1])*(x-a[0]);
  return [1,-1].map(side => outline.flatMap((point, index) => {
    const next = outline[(index+1)%outline.length];
    const d = distance(point)*side, e = distance(next)*side;
    const result = d >= 0 ? [point] : [];
    if (d*e < 0) result.push(point.map((value, axis) => value+(next[axis]-value)*d/(d-e)));
    return result;
  }));
}

function openRegionEditor({source, regions: initial, locked = [], exact, message, onApply, onSkip, onSave, applyLabel = 'Vectorizar estas regiones', skipLabel = 'Omitir Baidu por partes'}) {
  const dialog = regionElement('regionEditor');
  const overlay = regionElement('regionOverlay');
  const reference = regionElement('regionReference');
  const tool = regionElement('regionTool');
  const addButtons = regionElement('regionAddTools').querySelectorAll('button');
  const coords = [regionElement('regionPointX'), regionElement('regionPointY')];
  const pointSelect = regionElement('regionPoint');
  const marginInput = regionElement('regionMargin');
  const marginValue = regionElement('regionMarginValue');
  const snapInkButton = regionElement('regionSnapInk');
  const marginTools = regionElement('regionMarginTools');
  const newRegionId = () => 'r' + Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
  const DEFAULT_MARGIN = .008;
  let regions = structuredClone(initial), selected = initial.length ? 0 : -1;
  regions.forEach(region => {
    if (!region.id) region.id = newRegionId();
    if (region.margin == null) region.margin = DEFAULT_MARGIN;
  });
  let draft = [], active = null, history = [], redoStack = [], vertex = 0, previewPixels, inkField, spaceHeld = false, marginSnapshot = null;
  let editorMessage = message || '';
  const remember = () => { history.push({regions: structuredClone(regions), selected}); redoStack.length = 0; };
  const undo = () => {
    if (draft.length) { draft.pop(); draw(); return; }
    const previous = history.pop();
    if (!previous) return;
    redoStack.push({regions: structuredClone(regions), selected});
    ({regions, selected} = previous);
    draw();
  };
  const redo = () => {
    const next = redoStack.pop();
    if (!next) return;
    history.push({regions: structuredClone(regions), selected});
    ({regions, selected} = next);
    draw();
  };
  const toPoints = points => points.map(([x,y]) => [x*1000,y*1000].join(',')).join(' ');
  const clamp = n => Math.min(1, Math.max(0,n));
  const locate = event => {
    const box = overlay.getBoundingClientRect();
    return [clamp((event.clientX-box.left)/box.width), clamp((event.clientY-box.top)/box.height)];
  };
  const instructions = {
    pan: 'Arrastra el lienzo para desplazarte por la imagen ampliada.',
    edit: 'Arrastra para mover o ajustar. Haz clic en el borde de un polígono para añadir un punto.',
    rectangle: 'Arrastra desde una esquina hasta la opuesta.',
    ellipse: 'Arrastra para definir el contorno de la elipse.',
    polygon: 'Marca los vértices y toca el primer punto para cerrar la máscara.',
    cut: 'Selecciona una región y arrastra una línea que la atraviese.',
  };

  function warnings() {
    const parts = [];
    if (exact && regions.length !== exact) parts.push('El número actual difiere del solicitado.');
    if (previewPixels && regions.length) {
      const {ctx,data,width,height} = previewPixels;
      const paths = [...locked, ...regions].map(region => {
        const path = new Path2D();
        regionOutline(region).forEach(([x,y], i) => i ? path.lineTo(x*width,y*height) : path.moveTo(x*width,y*height));
        path.closePath();
        return path;
      });
      const corner = Array.from(data.slice(0,3));
      let outside = 0, overlap = 0;
      for (let y=0; y<height; y++) for (let x=0; x<width; x++) {
        const i = (y*width+x)*4;
        if (Math.max(...corner.map((value,c) => Math.abs(value-data[i+c]))) < 45) continue;
        const hits = paths.filter(path => ctx.isPointInPath(path,x+.5,y+.5)).length;
        if (!hits) outside++;
        if (hits > 1) overlap++;
      }
      if (outside > 5) parts.push('Hay contenido visible fuera de las regiones.');
      if (overlap > 5) parts.push('Hay contenido compartido por varias regiones.');
    }
    regionElement('regionWarning').textContent = parts.join(' ');
  }

  function draw(refresh = true) {
    overlay.replaceChildren(...locked.map(region => regionSvg('polygon', {
      points: toPoints(regionOutline(region)), fill:'#22915a', 'fill-opacity':'.12',
      stroke:'#166138', 'stroke-dasharray':'5 4', 'stroke-width':2,
      'vector-effect':'non-scaling-stroke', 'pointer-events':'none',
    })));
    regions.map((region,index) => ({region,index}))
      .sort((a,b) => Number(a.index === selected) - Number(b.index === selected))
      .forEach(({region,index}) => {
      const outline = regionOutline(region);
      overlay.append(regionSvg('polygon', {
        points: toPoints(outline), 'data-region': index,
        fill: index === selected ? '#006b71' : '#147cc1', 'fill-opacity': '.19',
        stroke: index === selected ? '#005f63' : '#145a98', 'stroke-width': 2,
        'vector-effect': 'non-scaling-stroke',
      }));
      if (index === selected && tool.value === 'edit') {
        if (region.shape === 'polygon' && region.points.length < 100) {
          region.points.forEach(([x,y], j) => {
            const [nextX,nextY] = region.points[(j+1)%region.points.length];
            const attrs = {x1:x*1000,y1:y*1000,x2:nextX*1000,y2:nextY*1000,
              'data-edge':j, 'data-region':index, 'vector-effect':'non-scaling-stroke'};
            overlay.append(regionSvg('line', {...attrs, stroke:'transparent', 'stroke-width':18, class:'region-edge'}));
          });
        }
        const handles = region.shape === 'polygon'
          ? region.points.map((point, j) => ({point, key: String(j)}))
          : [-1,0,1].flatMap(y => [-1,0,1].filter(x => x || y).map(x => {
              const [[a,b],[c,d]] = region.points;
              return {point:[a+(c-a)*(x+1)/2,b+(d-b)*(y+1)/2], key:x+','+y};
            }));
        const box = overlay.getBoundingClientRect();
        for (const {point:[x,y], key} of handles) {
          const handle = regionSvg('ellipse', {
            cx:x*1000, cy:y*1000, rx:9000/Math.max(1,box.width), ry:9000/Math.max(1,box.height),
            fill:'#fff', stroke:'#005f63', 'stroke-width':2, 'vector-effect':'non-scaling-stroke',
            'data-region':index, 'data-point':key, class:'region-handle',
          });
          overlay.append(handle);
        }
      }
    });
    if (draft.length) overlay.append(regionSvg('polyline',{points:toPoints(draft),fill:'none',stroke:'#bb390e','stroke-width':3,'vector-effect':'non-scaling-stroke'}));
    if (draft.length >= 3 && tool.value === 'polygon') {
      const box = overlay.getBoundingClientRect();
      overlay.append(regionSvg('ellipse', {cx:draft[0][0]*1000, cy:draft[0][1]*1000,
        rx:10000/Math.max(1,box.width), ry:10000/Math.max(1,box.height), fill:'#fff',
        stroke:'#bb390e', 'stroke-width':2, 'vector-effect':'non-scaling-stroke', 'data-close-polygon':'true'}));
    }
    if (!refresh) return;
    regionElement('regionCount').textContent = regions.length+' regiones editables'+(locked.length ? ' · '+locked.length+' aprobadas y bloqueadas' : '')+(exact ? ' de '+exact+' solicitadas' : '');
    const atLimit = regions.length + locked.length >= MAX_EDITABLE_REGIONS;
    for (const button of addButtons) {
      button.disabled = atLimit;
      button.setAttribute('aria-pressed', String(button.dataset.regionShape === tool.value));
    }
    const help = atLimit && ['rectangle','ellipse','polygon'].includes(tool.value)
      ? 'Has alcanzado el máximo de 48 regiones. Puedes ajustar o eliminar una existente.'
      : instructions[tool.value];
    regionElement('regionHelp').textContent = [editorMessage, help].filter(Boolean).join(' ');
    regionElement('regionComplete').disabled = draft.length < 3 || tool.value !== 'polygon' || regions.length + locked.length >= MAX_EDITABLE_REGIONS;
    regionElement('regionApply').disabled = !regions.length;
    regionElement('regionSaveOnly').disabled = !regions.length;
    regionElement('regionUndo').disabled = !history.length && !draft.length;
    regionElement('regionDelete').disabled = selected < 0;
    const list = regionElement('regionList');
    list.replaceChildren(...regions.map((region,index) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.setAttribute('aria-pressed',String(index===selected));
      const polygon = regionOutline(region);
      const xs = polygon.map(p=>p[0]*1000), ys = polygon.map(p=>p[1]*1000);
      const left = Math.min(...xs), top = Math.min(...ys);
      const width = Math.max(1,Math.max(...xs)-left), height = Math.max(1,Math.max(...ys)-top);
      const thumbnail = regionSvg('svg',{viewBox:[left,top,width,height].join(' '),'aria-hidden':'true'});
      const clip = regionSvg('clipPath',{id:'regionClip'+index});
      clip.append(regionSvg('polygon',{points:toPoints(polygon)}));
      const sample = regionSvg('image',{href:source,width:1000,height:1000,preserveAspectRatio:'none','clip-path':'url(#regionClip'+index+')'});
      thumbnail.append(clip,sample);
      if (reference.naturalWidth) thumbnail.style.aspectRatio=(width*reference.naturalWidth)/(height*reference.naturalHeight);
      thumbnail.setAttribute('preserveAspectRatio','none');
      button.append(thumbnail,'Región '+(index+1)+' · '+({rectangle:'Rectángulo',ellipse:'Elipse',polygon:'Polígono'})[region.shape]);
      button.onclick = () => { selected=index; vertex=0; tool.value='edit'; draw(); };
      const item = document.createElement('span');
      item.className = 'region-list-item';
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.textContent = 'Eliminar';
      remove.setAttribute('aria-label', 'Eliminar máscara ' + (index+1));
      remove.onclick = () => removeRegion(index);
      item.append(button, remove);
      return item;
    }));
    const points = regions[selected]?.points || [];
    vertex = Math.min(vertex,Math.max(0,points.length-1));
    regionElement('regionPointTools').hidden = !points.length;
    const selectedRegion = regions[selected];
    marginTools.hidden = !selectedRegion;
    if (selectedRegion) {
      marginInput.value = String(Math.round((selectedRegion.margin ?? DEFAULT_MARGIN) * 1000));
      marginValue.textContent = ((selectedRegion.margin ?? DEFAULT_MARGIN) * 100).toFixed(1) + '%';
    }
    snapInkButton.disabled = !selectedRegion || !inkField;
    regionElement('regionRedo').disabled = !redoStack.length;
    pointSelect.replaceChildren(...points.map((_,j) => new Option(String(j+1),String(j))));
    pointSelect.value = String(vertex);
    coords.forEach((input,axis) => input.value=points[vertex] ? (points[vertex][axis]*100).toFixed(2) : '');
    regionElement('regionToPolygon').disabled = !regions[selected] || regions[selected].shape === 'polygon';
    regionElement('regionAddPoint').disabled = regions[selected]?.shape !== 'polygon' || points.length >= 100;
    regionElement('regionRemovePoint').disabled = regions[selected]?.shape !== 'polygon' || points.length <= 3;
    warnings();
  }

  function add(shape, points) {
    if (regions.length + locked.length >= MAX_EDITABLE_REGIONS || points.length > 100) return;
    remember();
    regions.push({shape,points,id:newRegionId(),margin:DEFAULT_MARGIN});
    selected=regions.length-1;
    vertex=0;
    draft=[];
    tool.value='edit';
    draw();
  }

  overlay.onpointerdown = event => {
    if (event.button !== 0 && event.button !== 1) return;
    if (event.button === 1 || spaceHeld) {
      event.preventDefault();
      const scroller = overlay.closest('.region-scroll');
      active = {pan:true, scroll:[scroller.scrollLeft,scroller.scrollTop], client:[event.clientX,event.clientY]};
      overlay.setPointerCapture(event.pointerId);
      return;
    }
    const point = locate(event);
    const target = event.target.dataset.region;
    if (tool.value === 'polygon') {
      if (event.target.dataset.closePolygon) { add('polygon',draft); return; }
      if (draft.length < 100) draft.push(point);
      draw();
      return;
    }
    if (tool.value === 'edit' && target === undefined) return;
    if (target !== undefined && ['edit','cut'].includes(tool.value)) selected=Number(target);
    const scroller=overlay.closest('.region-scroll');
    const edge = event.target.dataset.edge;
    if (tool.value === 'edit' && edge !== undefined) {
      remember();
      vertex = Number(edge)+1;
      regions[selected].points.splice(vertex,0,point);
    }
    active = {inserted:edge !== undefined, scroll:[scroller.scrollLeft,scroller.scrollTop], client:[event.clientX,event.clientY], start:point, point:edge !== undefined ? String(vertex) : event.target.dataset.point, original:structuredClone(regions[selected]), moved:false};
    overlay.setPointerCapture(event.pointerId);
    if (tool.value === 'edit') draw(false);
  };
  overlay.onpointermove = event => {
    if (!active) return;
    if (active.pan || tool.value === 'pan') {
      overlay.closest('.region-scroll').scrollTo(active.scroll[0]+active.client[0]-event.clientX,active.scroll[1]+active.client[1]-event.clientY);
      return;
    }
    const point=locate(event);
    if (Math.hypot(point[0]-active.start[0],point[1]-active.start[1]) < .002 && !active.moved) return;
    if (!active.moved && tool.value === 'edit' && !active.inserted) remember();
    active.moved=true;
    if (tool.value === 'edit') {
      const current=regions[selected];
      if (active.point !== undefined && current.shape === 'polygon') {
        current.points[Number(active.point)] = point;
        vertex = Number(active.point);
      } else if (active.point !== undefined) {
        const sides = active.point.split(',').map(Number);
        for (const [axis, side] of sides.entries()) {
          if (!side) continue;
          const index = side < 0 ? 0 : 1;
          const opposite = active.original.points[1-index][axis];
          const direction = Math.sign(active.original.points[index][axis]-opposite);
          current.points[index][axis] = direction < 0
            ? Math.min(point[axis], opposite-.001)
            : Math.max(point[axis], opposite+.001);
        }
      }
      else {
        const points=active.original.points;
        const delta=point.map((value,axis) => {
          const coordinates=points.map(p=>p[axis]);
          return Math.min(1-Math.max(...coordinates),Math.max(-Math.min(...coordinates),value-active.start[axis]));
        });
        current.points=points.map(p=>p.map((value,axis)=>clamp(value+delta[axis])));
      }
    } else draft=[active.start,point];
    draw(false);
  };
  overlay.onpointerup = event => {
    if (!active) return;
    const {start,moved}=active;
    active=null;
    draft=[];
    const end=locate(event);
    if (moved && tool.value === 'cut' && selected >= 0 && regions.length + locked.length < MAX_EDITABLE_REGIONS) {
      const parts=splitRegion(regionOutline(regions[selected]),start,end);
      if (parts.every(points=>points.length>=3 && points.length<=100)) {
        const margin=regions[selected].margin;
        remember();
        regions.splice(selected,1,...parts.map(points=>({shape:'polygon',points,id:newRegionId(),margin})));
      }
    }
    if (moved && ['rectangle','ellipse'].includes(tool.value) && end.every((v,i)=>Math.abs(v-start[i])>.003)) add(tool.value,[start,end]);
    draw();
  };
  overlay.onpointercancel = () => { active=null; draft=[]; draw(); };
  tool.onchange = () => { draft=[]; draw(); };
  for (const button of addButtons) {
    button.onclick = () => {
      const shape = button.dataset.regionShape;
      if (!['rectangle','ellipse','polygon'].includes(shape)) {
        tool.value = shape;
        draft = [];
        draw();
        return;
      }
      const {width,height} = overlay.getBoundingClientRect();
      if (!width || !height) return;
      const size = Math.min(60,width*.3,height*.3);
      const halfWidth = size/(2*width);
      const halfHeight = size/(2*height);
      add(shape === 'ellipse' ? 'ellipse' : 'rectangle', [
        [.5-halfWidth,.5-halfHeight], [.5+halfWidth,.5+halfHeight],
      ]);
    };
  }
  pointSelect.onchange = () => { vertex=Number(pointSelect.value); draw(); };
  coords.forEach((input,axis) => input.onchange = () => {
    if (!regions[selected] || !Number.isFinite(input.valueAsNumber)) return;
    remember(); regions[selected].points[vertex][axis]=clamp(input.valueAsNumber/100); draw();
  });
  regionElement('regionToPolygon').onclick = () => {
    const region = regions[selected];
    if (!region || region.shape === 'polygon') return;
    remember();
    const outline = regionOutline(region);
    regions[selected] = {...region, shape:'polygon', points:region.shape === 'ellipse' ? outline.filter((_,i) => i%2===0) : outline};
    tool.value = 'edit';
    vertex = 0;
    draw();
  };
  regionElement('regionAddPoint').onclick = () => {
    const points=regions[selected].points; const a=points[vertex], b=points[(vertex+1)%points.length];
    remember(); points.splice(++vertex,0,a.map((v,i)=>(v+b[i])/2)); draw();
  };
  regionElement('regionRemovePoint').onclick = () => { remember(); regions[selected].points.splice(vertex,1); draw(); };
  regionElement('regionComplete').onclick = () => add('polygon',draft);
  function removeRegion(index) {
    if (!regions[index]) return;
    remember();
    regions.splice(index,1);
    if (selected > index) selected--;
    selected = Math.min(selected,regions.length-1);
    vertex = 0;
    draw();
  }
  regionElement('regionDelete').onclick = () => removeRegion(selected);
  regionElement('regionUndo').onclick = undo;
  regionElement('regionRedo').onclick = redo;
  const rememberMarginGesture = () => { if (!marginSnapshot) marginSnapshot={regions:structuredClone(regions),selected}; };
  marginInput.onpointerdown = rememberMarginGesture;
  marginInput.onkeydown = event => { if (event.key.startsWith('Arrow') || ['Home','End','PageUp','PageDown'].includes(event.key)) rememberMarginGesture(); };
  marginInput.oninput = () => {
    if (!regions[selected]) return;
    regions[selected].margin = +marginInput.value / 1000;
    marginValue.textContent = (regions[selected].margin * 100).toFixed(1) + '%';
  };
  marginInput.onchange = () => {
    if (marginSnapshot) { history.push(marginSnapshot); redoStack.length = 0; marginSnapshot = null; }
    draw();
  };
  regionElement('regionZoom').oninput = event => { regionElement('regionCanvas').style.width=event.target.value+'%'; draw(false); };
  regionElement('regionZoom').value=100;
  regionElement('regionCanvas').style.width='100%';
  tool.value='edit';
  const buildInkField = () => {
    const canvas=document.createElement('canvas');
    canvas.width=480; canvas.height=Math.max(1,Math.round(480*reference.naturalHeight/reference.naturalWidth));
    const ctx=canvas.getContext('2d',{willReadFrequently:true});
    ctx.fillStyle='white';ctx.fillRect(0,0,canvas.width,canvas.height);
    ctx.drawImage(reference,0,0,canvas.width,canvas.height);
    const {data, width, height}=ctx.getImageData(0,0,canvas.width,canvas.height);
    const corner=[data[0],data[1],data[2]];
    const ink=new Uint8Array(width*height);
    for(let p=0,i=0;p<width*height;p++,i+=4)
      ink[p]=Math.max(Math.abs(corner[0]-data[i]),Math.abs(corner[1]-data[i+1]),Math.abs(corner[2]-data[i+2]))>=45?1:0;
    inkField={ink,width,height};
  };
  const pointInOutline = (x,y,outline) => {
    let inside=false;
    for(let i=0,j=outline.length-1;i<outline.length;j=i++){
      const [xi,yi]=outline[i],[xj,yj]=outline[j];
      if((yi>y)!==(yj>y)&&x<(xj-xi)*(y-yi)/(yj-yi)+xi)inside=!inside;
    }
    return inside;
  };
  const snapToInk = () => {
    const region=regions[selected];
    if(!region||!inkField)return;
    const {ink,width,height}=inkField;
    const label=new Int32Array(width*height).fill(-1);
    const boxes=[];
    const stack=[];
    for(let start=0;start<ink.length;start++){
      if(!ink[start]||label[start]>=0)continue;
      const id=boxes.length;
      stack.push(start);label[start]=id;
      let minX=width,minY=height,maxX=-1,maxY=-1,count=0;
      while(stack.length){
        const p=stack.pop();
        const x=p%width,y=(p-x)/width;
        count++;
        if(x<minX)minX=x;if(x>maxX)maxX=x;
        if(y<minY)minY=y;if(y>maxY)maxY=y;
        for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){
          const nx=x+dx,ny=y+dy;
          if(nx<0||ny<0||nx>=width||ny>=height)continue;
          const q=ny*width+nx;
          if(ink[q]&&label[q]<0){label[q]=id;stack.push(q);}
        }
      }
      boxes.push({minX,minY,maxX,maxY,count});
    }
    const outline=regionOutline(region).map(([x,y])=>[x*width,y*height]);
    let touched=boxes.filter(box=>{
      for(let y=box.minY;y<=box.maxY;y++)for(let x=box.minX;x<=box.maxX;x++){
        const p=y*width+x;
        if(ink[p]&&pointInOutline(x+.5,y+.5,outline))return true;
      }
      return false;
    });
    if(!touched.length){
      const xs=outline.map(point=>point[0]),ys=outline.map(point=>point[1]);
      const pad=Math.max(4,Math.round(Math.max(width,height)*.04));
      touched=boxes.filter(box=>box.maxX+pad>=Math.min(...xs)&&box.minX-pad<=Math.max(...xs)&&box.maxY+pad>=Math.min(...ys)&&box.minY-pad<=Math.max(...ys));
    }
    if(!touched.length){
      editorMessage='No hay tinta cerca de la región seleccionada.';
      regionElement('regionHelp').textContent=editorMessage;
      return;
    }
    remember();
    const minX=Math.max(0,Math.min(...touched.map(box=>box.minX))-1);
    const minY=Math.max(0,Math.min(...touched.map(box=>box.minY))-1);
    const maxX=Math.min(width-1,Math.max(...touched.map(box=>box.maxX))+1);
    const maxY=Math.min(height-1,Math.max(...touched.map(box=>box.maxY))+1);
    const denX=Math.max(1,width-1),denY=Math.max(1,height-1);
    regions[selected]={...region,shape:'rectangle',points:[[minX/denX,minY/denY],[maxX/denX,maxY/denY]]};
    tool.value='edit';
    vertex=0;
    editorMessage='Región '+(selected+1)+' ceñida al contenido visible.';
    draw();
  };
  snapInkButton.onclick=snapToInk;
  dialog.onkeydown = event => {
    if (event.key === 'Delete') {
      event.preventDefault();
      if (!event.repeat) removeRegion(selected);
      return;
    }

    if(['INPUT','SELECT','TEXTAREA'].includes(event.target.tagName))return;
    if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==='z'){event.preventDefault();event.shiftKey?redo():undo();return;}
    if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==='y'){event.preventDefault();redo();return;}
    if(event.code==='Space'&&!(event.target instanceof HTMLButtonElement)){event.preventDefault();spaceHeld=true;return;}
    const region=regions[selected];
    if(!region)return;
    if(event.key==='Backspace'){
      if(region.shape==='polygon'&&region.points.length>3){
        event.preventDefault();
        remember();
        region.points.splice(Math.min(vertex,region.points.length-1),1);
        draw();
      }
      return;
    }
    const steps={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[event.key];
    if(!steps||tool.value!=='edit')return;
    event.preventDefault();
    const amount=event.shiftKey?.01:.001;
    if(region.shape==='polygon'){
      remember();
      const index=Math.min(vertex,region.points.length-1);
      const point=region.points[index];
      point[0]=clamp(point[0]+steps[0]*amount);
      point[1]=clamp(point[1]+steps[1]*amount);
    }else{
      remember();
      region.points=region.points.map(([x,y])=>[clamp(x+steps[0]*amount),clamp(y+steps[1]*amount)]);
    }
    draw(false);
  };
  dialog.addEventListener('keyup',event=>{if(event.code==='Space')spaceHeld=false;});
  const scroller = overlay.closest('.region-scroll');
  const zoomCanvas = regionElement('regionCanvas');
  const zoom = regionElement('regionZoom');
  scroller.onwheel = event => {
    if (!event.ctrlKey || !event.deltaY) return;
    event.preventDefault();
    const before = zoomCanvas.getBoundingClientRect();
    zoom.value = String(Math.min(+zoom.max, Math.max(+zoom.min, +zoom.value - Math.sign(event.deltaY)*20)));
    zoomCanvas.style.width = zoom.value + '%';
    const after = zoomCanvas.getBoundingClientRect();
    scroller.scrollLeft += after.left + (event.clientX-before.left)*after.width/before.width - event.clientX;
    scroller.scrollTop += after.top + (event.clientY-before.top)*after.height/before.height - event.clientY;
    draw(false);
  };
  reference.onload = () => {
    const canvas=document.createElement('canvas');
    canvas.width=96; canvas.height=Math.max(1,Math.round(96*reference.naturalHeight/reference.naturalWidth));
    const ctx=canvas.getContext('2d');
    ctx.fillStyle='white';ctx.fillRect(0,0,canvas.width,canvas.height);
    ctx.drawImage(reference,0,0,canvas.width,canvas.height);
    const {data, width, height}=ctx.getImageData(0,0,canvas.width,canvas.height);
    previewPixels={ctx,data,width,height};
    buildInkField();
    draw();
  };
  reference.src=source;
  regionElement('regionApply').textContent = applyLabel;
  regionElement('regionSkip').textContent = skipLabel;
  const saveOnly = regionElement('regionSaveOnly');
  saveOnly.hidden = !onSave;
  saveOnly.onclick = onSave ? () => { dialog.close(); onSave(regions); } : null;
  regionElement('regionApply').onclick = () => { dialog.close(); onApply(regions); };
  regionElement('regionSkip').onclick = () => { dialog.close(); onSkip(regions); };
  dialog.oncancel = event => { event.preventDefault(); dialog.close(); onSkip(regions); };
  draw();
  dialog.showModal();
  draw(false);
}
