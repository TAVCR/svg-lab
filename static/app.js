const byId = (id) => document.getElementById(id);
const fileInput = byId('fileInput');
const dropzone = byId('dropzone');
const pasteButton = byId('pasteButton');
const selectedFilePanel = byId('selectedFile');
const generateButton = byId('generateButton');
const cancelButton = byId('cancelButton');
const progressBlock = byId('progressBlock');
const outputBadge = byId('outputBadge');
const emptyState = byId('emptyState');
const resultPreview = byId('resultPreview');
const resultFooter = byId('resultFooter');
const errorBox = byId('errorBox');
const engineSelect = byId('engineSelect');
const compareButton = byId('compareButton');
const recommendButton = byId('recommendButton');
let recommendation = null;
let shownEngine = null;
let finishedDirected = null;
let savedRegionPlan = null;
let feedbackKey = null;
let rejectedEngines = new Set();
let comparison = null;
let engineAvailability = {};
const SIMILARITY_TARGET = 94;
const modelSelect = byId('modelSelect');

let file = null;
let previewUrl = null;
let activeJobId = null;
let isBusy = false;

function setSystemStatus(message, state = 'checking') {
  const dot = document.querySelector('#systemStatus .status-dot');
  dot.className = `status-dot is-${state}`;
  byId('systemStatusText').textContent = message;
}

function setOutputBadge(message, state = '') {
  outputBadge.className = `output-badge${state ? ` is-${state}` : ''}`;
  outputBadge.querySelector('span').textContent = message;
}

function updateEngineDisclosure() {
  const engine = engineSelect.value;
  byId('generateLabel').textContent = ['imagegen', 'color-mask'].includes(engine) ? 'Generar PNG' : 'Generar SVG';
  byId('maskSettings').hidden = engine !== 'color-mask';
  if (engine === 'color-mask') {
    byId('engineEyebrow').textContent = 'Extracción local por color';
    byId('introText').textContent = 'Aísla el color del símbolo para conservar sus formas originales.';
    byId('privacyTitle').textContent = 'Sin envío a la nube';
    byId('privacyDetail').textContent = 'Procesamiento local';
    byId('engineHelp').textContent = 'Conserva el color elegido en un PNG transparente.';
    return;
  }
  if (engine === 'imagegen') {
    byId('imagegenOptions').open = true;
    byId('engineEyebrow').textContent = 'OpenAI · ImageGen';
    byId('introText').textContent = 'Recrea o ajusta la imagen y descarga un PNG transparente.';
    byId('privacyTitle').textContent = 'La imagen se envía a OpenAI';
    byId('privacyDetail').textContent = 'ImageGen · PNG transparente';
    byId('engineHelp').textContent = 'Usa las instrucciones adicionales para pedir cambios en la imagen.';
    return;
  }
  if (engine === 'baidu-ernie') {
    byId('engineEyebrow').textContent = 'Baidu + ERNIE';
    byId('introText').textContent = 'Reconstruye el logo por partes con modelos locales.';
    byId('privacyTitle').textContent = 'Sin envío a la nube';
    byId('privacyDetail').textContent = 'Procesamiento local';
    byId('engineHelp').textContent = 'ERNIE analiza la imagen y Unlimited-SVG dibuja las regiones.';
    return;
  }
  if (engine === 'baidu-qwen') {
    byId('engineEyebrow').textContent = 'Baidu + Qwen4';
    byId('introText').textContent = 'Reconstruye el logo por partes con modelos locales.';
    byId('privacyTitle').textContent = 'Sin envío a la nube';
    byId('privacyDetail').textContent = 'Procesamiento local';
    byId('engineHelp').textContent = 'Qwen4 selecciona las partes y Baidu dibuja cada una. Puede tardar varios minutos.';
    return;
  }
  if (['vtracer', 'flat-inks', 'curve-inks', 'baidu', 'baidu-direct'].includes(engine)) {
    const label = { vtracer: 'VTracer', 'flat-inks': 'Trazado por tintas', 'curve-inks': 'Potrace' }[engine] || 'Baidu Unlimited-SVG';
    byId('engineEyebrow').textContent = label;
    byId('introText').textContent = 'Convierte un logo o gráfico a SVG en este equipo.';
    byId('privacyTitle').textContent = 'Sin envío a la nube';
    byId('privacyDetail').textContent = 'Procesamiento local';
    byId('engineHelp').textContent = ['flat-inks', 'curve-inks'].includes(engine)
      ? 'Traza cada tinta por separado y conserva sus contornos.'
      : engine === 'vtracer'
      ? 'Traza colores, curvas y detalles finos de la imagen.'
      : engine === 'baidu-direct'
        ? 'Procesa la imagen completa en una sola pasada con Unlimited-SVG.'
        : 'Analiza el diseño y procesa el lema por separado cuando detecta dos franjas claras.';
    return;
  }
  if (engine === 'qwen') {
    byId('engineEyebrow').textContent = 'Qwen4 · llama.cpp';
    byId('introText').textContent = 'Reconstruye un logo o gráfico con Qwen4 en este equipo.';
    byId('privacyTitle').textContent = 'Sin envío a la nube';
    byId('privacyDetail').textContent = 'Procesamiento local';
    byId('engineHelp').textContent = 'Qwen4 se carga al generar. Si cancelas, la GPU se libera cuando termina la llamada local.';
    return;
  }
  const model = modelSelect.selectedOptions[0]?.textContent || modelSelect.value;
  const local = engine === 'auto';
  byId('engineEyebrow').textContent = local ? 'SVG LAB' : `OpenAI · ${model}`;
  byId('introText').textContent = local
    ? 'Vectoriza una captura, ilustración, diagrama o logo. El modo local conserva la imagen en esta PC.'
    : 'Sube una imagen y obtén un SVG estructurado con el modelo de OpenAI seleccionado.';
  byId('privacyTitle').textContent = local ? 'Sin envío a la nube' : 'La imagen se envía a OpenAI';
  byId('privacyDetail').textContent = local ? 'Procesamiento local por etapas' : engine === 'codex' ? 'Codex CLI · cuenta ChatGPT' : 'ChatGPT API';
  byId('engineHelp').textContent = local
    ? 'Prueba primero el trazado local y verifica la similitud. Usa Baidu cuando haga falta.'
    : `La imagen se envía a OpenAI para procesarla con ${model}.`;
}

function formatBytes(bytes) {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatTime(seconds) {
  const min = Math.floor(seconds / 60);
  const sec = seconds % 60;
  return `${min}:${String(sec).padStart(2, '0')}`;
}

function setBusy(value) {
  byId('mode').disabled = value;
  byId('logoLookup').disabled = value;
  isBusy = value;
  generateButton.disabled = value || !file;
  compareButton.disabled = value || !file;
  byId('directButton').disabled = value || !file;
  byId('previewRegionsButton').disabled = value || !file;
  byId('directedCloud').disabled = value;
  byId('directedApi').disabled = value || !engineAvailability.openai_api_ready;
  byId('directedApiModel').disabled = value || !engineAvailability.openai_api_ready;
  byId('initialEngine').disabled = value;
  recommendButton.disabled = value || !file;
  byId('recommendationAnalyst').disabled = value;
  byId('allowOriginal').disabled = value;
  byId('applyRecommendation').disabled = value || recommendation?.accepted === true;
  byId('rejectRecommendation').disabled = value;
  byId('rejectResult').disabled = value;
  byId('compareCloud').disabled = value;
  byId('imagegenInstructions').disabled = value;
  byId('maskColor').disabled = value;
  fileInput.disabled = value;
  byId('detailInput').disabled = value;
  byId('detailList').querySelectorAll('button').forEach(button => button.disabled = value);
  pasteButton.disabled = value;
  byId('backgroundSelect').disabled = value;
  engineSelect.disabled = value;
  modelSelect.disabled = value;
  cancelButton.hidden = !value;
  cancelButton.disabled = false;
  cancelButton.textContent = 'Cancelar';
  dropzone.setAttribute('aria-disabled', String(value));
}

function clearResult() {
  finishedDirected = null;
  byId('providerReview').hidden = byId('judgeSol').hidden = byId('judgeBatch').hidden = true;
  byId('reviewLatestRegions').hidden = true;
  byId('batchGallery').replaceChildren();
  byId('rejectResult').textContent = 'Descartar resultado y probar otro motor';
  shownEngine = null;
  byId('rejectResult').hidden = true;
  comparison = null;
  byId('compareReference').hidden = true;
  byId('compareReferenceImage').removeAttribute('src');
  byId('compareCandidateLabel').hidden = true;
  byId('compareLayout').classList.remove('is-comparing');
  byId('compareReport').hidden = true;
  byId('compareAttempts').replaceChildren();
  byId('layerAnalysis').hidden = true;
  byId('layerAnalysisList').replaceChildren();
  byId('originalBackground').disabled = true;
  if (byId('previewBackground').value === 'original') byId('previewBackground').value = 'grid';
  byId('previewBackground').dispatchEvent(new Event('change'));
  resultPreview.hidden = true;
  resultPreview.removeAttribute('src');
  emptyState.hidden = false;
  resultFooter.hidden = true;
  errorBox.hidden = true;
  progressBlock.hidden = true;
  setOutputBadge('Esperando imagen');
  byId('progressFill').style.width = '0%';
  byId('progressTrack').setAttribute('aria-valuenow', '0');
  activeJobId = null;
}

const detailFiles = [];
function renderDetails() {
  const list = byId('detailList');
  list.querySelectorAll('img').forEach(img => URL.revokeObjectURL(img.src));
  list.replaceChildren();
  detailFiles.forEach((detail, i) => {
    const row = document.createElement('div');
    row.className = 'detail-row';
    const img = new Image();
    img.alt = '';
    img.src = URL.createObjectURL(detail);
    const name = document.createElement('span');
    name.textContent = detail.name;
    const remove = document.createElement('button');
    remove.type = 'button';
    remove.textContent = 'Quitar';
    remove.setAttribute('aria-label', 'Quitar ' + detail.name);
    remove.onclick = () => {detailFiles.splice(i,1); renderDetails();};
    row.append(img,name,remove);
    list.append(row);
  });
}
function resetDetails() {
  detailFiles.length = 0;
  renderDetails();
}
byId('detailInput').addEventListener('change', event => {
  const added = Array.from(event.target.files);
  event.target.value = '';
  if (!file) return showError('Elige primero la imagen principal.');
  const all = detailFiles.concat(added);
  if (all.length > 6 || all.some(d => d.size > 25*1024*1024) ||
      all.reduce((sum,d) => sum+d.size,0)>50*1024*1024)
    return showError('Admite hasta seis detalles de 25 MB cada uno y 50 MB en total.');
  detailFiles.push(...added);
  renderDetails();
});

function clearFile() {
  if (isBusy) return;
  resetDetails();
  file = null;
  byId('logoLookup').hidden = true;
  feedbackKey = null;
  rejectedEngines = new Set();
  fileInput.value = '';
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = null;
  selectedFilePanel.hidden = true;
  dropzone.hidden = false;
  generateButton.disabled = true;
  compareButton.disabled = true;
  byId('directButton').disabled = true;
  byId('previewRegionsButton').disabled = true;
  byId('regionPlanStatus').hidden = true;
  savedRegionPlan = null;
  recommendButton.disabled = true;
  recommendation = null;
  byId('recommendationPanel').hidden = true;
  clearResult();
}

async function chooseFile(nextFile) {
  if (isBusy || !nextFile) return;
  if (!nextFile.type.startsWith('image/')) {
    showError('Ese archivo no parece ser una imagen. Elige PNG, JPG, WEBP, BMP o TIFF.');
    return;
  }
  if (nextFile.size > 25 * 1024 * 1024) {
    showError('La imagen supera el límite de 25 MB.');
    return;
  }
  clearResult();
  resetDetails();
  file = nextFile;
  byId('logoLookup').hidden = false;
  byId('logoBrand').value = '';
  byId('lookupResults').replaceChildren();
  savedRegionPlan = null;
  byId("regionPlanStatus").hidden = true;
  feedbackKey = null;
  rejectedEngines = new Set();
  recommendation = null;
  byId('recommendationPanel').hidden = true;
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = URL.createObjectURL(file);
  byId('sourceThumb').src = previewUrl;
  byId('sourceName').textContent = file.name;
  const meta = await new Promise((resolve) => {
    const image = new Image();
    image.onload = () => resolve(`${file.type.split('/')[1]?.toUpperCase() || 'IMAGEN'} · ${image.naturalWidth} × ${image.naturalHeight} px · ${formatBytes(file.size)}`);
    image.onerror = () => resolve(`${formatBytes(file.size)} · formato por verificar`);
    image.src = previewUrl;
  });
  byId('sourceMeta').textContent = meta;
  if (globalThis.crypto?.subtle) {
    try {
      const digest = await crypto.subtle.digest('SHA-256', await nextFile.arrayBuffer());
      if (file !== nextFile) return;
      feedbackKey = 'svg-lab-rejected-' + Array.from(new Uint8Array(digest), (value) => value.toString(16).padStart(2, '0')).join('');
      rejectedEngines = new Set(JSON.parse(localStorage.getItem(feedbackKey) || '[]'));
    } catch (_) {
      // Storage is optional; feedback still applies to the current image.
    }
  }
  if (file !== nextFile) return;
  dropzone.hidden = true;
  selectedFilePanel.hidden = false;
  generateButton.disabled = false;
  compareButton.disabled = false;
  byId('directButton').disabled = false;
  byId('previewRegionsButton').disabled = false;
  recommendButton.disabled = false;
}

function clipboardImage(items) {
  const supported = new Set(['image/png', 'image/jpeg', 'image/webp', 'image/bmp', 'image/tiff']);
  for (const item of Array.from(items || [])) {
    if (item.kind !== 'file' || !supported.has(item.type)) continue;
    const blob = item.getAsFile?.();
    if (blob) return blob;
  }
  return null;
}

function asClipboardFile(blob) {
  const extension = ({ 'image/jpeg': 'jpg', 'image/webp': 'webp', 'image/bmp': 'bmp', 'image/tiff': 'tiff' })[blob.type] || 'png';
  return new File([blob], `imagen-portapapeles.${extension}`, { type: blob.type || 'image/png' });
}

async function pasteFromClipboard() {
  if (isBusy) return;
  if (!navigator.clipboard?.read) {
    showError('Tu navegador no permite leer el portapapeles desde el botón. Usa Ctrl + V con la página activa.');
    return;
  }
  pasteButton.disabled = true;
  try {
    const items = await navigator.clipboard.read();
    for (const item of items) {
      const type = item.types.find((entry) => ['image/png', 'image/jpeg', 'image/webp', 'image/bmp', 'image/tiff'].includes(entry));
      if (type) {
        const blob = await item.getType(type);
        await chooseFile(asClipboardFile(blob));
        return;
      }
    }
    showError('No hay una imagen en el portapapeles. Copia la imagen y vuelve a intentarlo.');
  } catch (error) {
    showError(error.name === 'NotAllowedError'
      ? 'El navegador bloqueó el acceso al portapapeles. Permite el acceso o usa Ctrl + V con la página activa.'
      : 'No se pudo leer el portapapeles. Copia la imagen y vuelve a intentarlo.');
  } finally {
    pasteButton.disabled = isBusy;
  }
}

window.addEventListener('paste', (event) => {
  if (isBusy) return;
  const target = event.target;
  if (target instanceof HTMLElement && target.closest('input:not([type="file"]), textarea, [contenteditable="true"]')) return;
  const image = clipboardImage(event.clipboardData?.items);
  if (!image) {
    const hasOtherImage = Array.from(event.clipboardData?.items || []).some((item) => item.kind === 'file' && item.type?.startsWith('image/'));
    if (hasOtherImage) {
      event.preventDefault();
      showError('Ese formato del portapapeles no es compatible. Usa PNG, JPG, WEBP, BMP o TIFF.');
    }
    return;
  }
  event.preventDefault();
  chooseFile(asClipboardFile(image));
});

function showError(message) {
  errorBox.textContent = message;
  errorBox.hidden = false;
}

async function postJob(form) {
  const engine = form.get('engine');
  const remote = ['cloud-llm','review-cloud','gemini','anthropic','openai','imagegen','codex','review-sol','recommend-sol'].includes(engine)
    || ['region_retry_engines','region_retry_engine'].some(key => /(?:codex|openai|gemini|anthropic):/.test(form.get(key) || ''));
  if (remote) {
    if (byId('mode').value === 'local') throw Error('Activa el modo híbrido o experimental para usar IA externa.');
    const provider = engine === 'baidu-qwen'
      ? [...new Set(Object.values(JSON.parse(form.get('region_retry_engines') || '{}')).filter(x=>x.includes(':')).map(x=>x.split(':')[0]))].join(', ')
      : form.get('provider_name') || ({gemini:'Google Gemini', anthropic:'Anthropic'})[engine] || 'OpenAI';
    const message = document.documentElement.lang === 'en'
      ? 'Send the image, selected crops or comparison to OpenAI for this job? API charges may apply.'
      : '¿Enviar la imagen, los recortes elegidos o la comparación a OpenAI para este trabajo? La API puede generar cargos.';
    if (!window.confirm(engine + ' · ' + message.replace('OpenAI',provider))) throw Error('Envío cancelado');
    form.set('cloud_consent','true');
    byId('privacyTitle').textContent = provider;
  }
  if (!remote) byId('privacyTitle').textContent = 'Sin envío a la nube';
  byId('privacyDetail').textContent = engine;
  return fetch('/api/jobs', {method:'POST', body:form});
}

async function parseResponse(response) {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || `Error ${response.status}`);
  return data;
}

async function startGeneration() {
  if (!file || isBusy) return;
  if (engineSelect.value === 'baidu-qwen') return startDirected(['baidu-qwen']);
  if (engineSelect.value === 'auto' || (recommendation?.accepted && engineSelect.value === recommendation.engine)) {
    return startComparison();
  }
  clearResult();
  errorBox.hidden = true;
  setBusy(true);
  progressBlock.hidden = false;
  setOutputBadge('Preparando', 'running');
  byId('progressStage').textContent = 'Subiendo imagen';
  byId('progressCaption').textContent = 'Preparando la generación local.';
  try {
    const form = new FormData();
    form.append('file', file, file.name);
    form.append('background', byId('backgroundSelect').value);
    form.append('engine', byId('engineSelect').value);
    form.append('exact_regions', byId('baiduExact').value);
  form.append('segmentation_intent', byId('segmentationIntent').value.trim());
    if (engineSelect.value === 'imagegen') form.append('imagegen_instructions', byId('imagegenInstructions').value.trim());
    if (engineSelect.value === 'color-mask') form.append('mask_color', byId('maskColor').value);
    form.append('model', modelSelect.value);
    const job = await parseResponse(await postJob(form));
    activeJobId = job.id;
    await pollJob(job.id);
  } catch (error) {
    setBusy(false);
    progressBlock.hidden = true;
    setOutputBadge('Revisa la configuración', 'error');
    showError(error.message || 'No se pudo iniciar la generación.');
    setSystemStatus('Revisa la GPU local', 'error');
  }
}

function showCandidate(result) {
  shownEngine = result.requested_engine || null;
  byId('rejectResult').hidden = !shownEngine;
  const bitmap = result.format === 'png';
  byId('layerAnalysis').hidden = true;
  byId('layerAnalysisList').replaceChildren();
  if (byId('previewBackground').value === 'original' && !result.detected_background) {
    byId('previewBackground').value = 'grid';
  }
  const analysis = result.layer_analysis;
  if (analysis) {
    const kindNames = { text: 'Texto', symbol: 'Símbolo', image: 'Imagen' };
    const rows = [];
    const background = [analysis.background.description, analysis.background.color].filter(Boolean);
    if (background.length) rows.push(['Fondo', ...background].join(' · '));
    for (const [index, part] of analysis.parts.entries()) {
      const elements = part.elements.map((element) =>
        [kindNames[element.kind], element.text || element.label, element.typography_group,
          element.typography_style].filter(Boolean).join(' · '));
      rows.push(`Parte ${index + 1} · ${elements.filter(Boolean).join(' / ') || 'Elemento gráfico'}`);
    }
    byId('layerAnalysisList').replaceChildren(...rows.map((row) => {
      const item = document.createElement('li');
      item.textContent = row;
      return item;
    }));
    byId('layerAnalysis').hidden = false;
  }
  const detected = result.detected_background;
  byId('originalBackground').disabled = !detected;
  byId('vectorStage').dataset.detectedColor = detected || '';
  const comparing = byId('compareLayout').classList.contains('is-comparing');
  if (comparing) byId('compareReferenceImage').src = result.comparison_reference_url || previewUrl;
  const candidateUrl = (comparing && result.comparison_candidate_url) || result.preview_png_url;
  resultPreview.src = `${candidateUrl}?v=${Date.now()}`;
  resultPreview.hidden = false;
  emptyState.hidden = true;
  resultFooter.hidden = false;
  byId('resultName').textContent = result.filename;
  const backgroundText = result.transparent ? 'fondo transparente' : 'fondo conservado';
  byId('resultStats').textContent = `${bitmap ? 'Imagen raster' : `${result.shapes} formas`} · ${backgroundText} · lienzo ${result.viewBox} · ${result.engine || 'Unlimited-SVG'}`;
  if (result.local_corrections?.length) {
    const en = document.documentElement.lang === 'en';
    const heading = en ? 'Local Potrace corrections (source pixels, RGB error reduction)' : 'Ajustes locales con Potrace (píxeles del original y reducción del error RGB)';
    byId('resultStats').textContent += ' · ' + heading + ' ' + result.local_corrections.map(({box, reduction}) => '[' + box.join(', ') + '] −' + reduction + '%').join(' · ');
  }
  byId('downloadButton').href = result.download_url;
  byId('downloadButton').download = result.filename;
  byId('downloadButton').hidden = Boolean(result.vector_issues?.length);
  const pngExport = byId('downloadPng4k');
  const pngUrl = result.export_png_url || (typeof result.preview_url === 'string'
    ? result.preview_url.replace(/\/preview\.svg$/, '/export-3840.png') : null);
  const hasPngExport = !bitmap && !result.vector_issues?.length && pngUrl?.endsWith('/export-3840.png');
  pngExport.hidden = !hasPngExport;
  if (hasPngExport) pngExport.href = pngUrl;
  else pngExport.removeAttribute('href');
  const maskVectorDownload = byId('maskVectorDownload');
  maskVectorDownload.hidden = !result.vector_download_url;
  if (result.vector_download_url) maskVectorDownload.href = result.vector_download_url;
  byId('downloadButton').textContent = bitmap ? 'Descargar PNG ↓' : 'Descargar SVG ↓';
  resultPreview.alt = bitmap ? 'Vista previa del PNG transparente' : 'Vista previa del SVG generado';
  const ready = bitmap ? 'PNG listo' : 'SVG listo';
  const belowTarget = Number.isFinite(result.similarity) && result.similarity < SIMILARITY_TARGET;
  setOutputBadge(belowTarget ? 'Requiere revisión' : ready, belowTarget ? 'error' : 'ready');
  byId('progressCaption').textContent = belowTarget
    ? `Similitud de ${result.similarity}/100. Revisa el resultado frente a la referencia antes de usarlo.`
    : 'Resultado disponible para descargar.';
  setSystemStatus(`${ready} · ${result.engine || 'motor local'}`, 'ready');

  byId('previewBackground').dispatchEvent(new Event('change'));
}

const DIRECTED_ROUTES = [
  ['baidu-direct', 'Baidu · imagen completa'],
  ['baidu-qwen', 'Baidu por partes · segmentación local con Qwen4'],
  ['decompose', 'Descomposición local · ruta automática con Qwen'],
  ['font-fit', 'Tipografía local · una línea de texto'],
  ['curve-inks', 'Potrace local'],
  ['vtracer', 'VTracer local'],
  ['qwen', 'Qwen4 local (evaluación)'],
  ['omnisvg', 'OmniSVG 1.1 4B local'],
  ['openai', 'OpenAI API'],
  ['codex', 'Sol por Codex CLI'],
  ['codex-astra', 'Astra por Codex CLI'],
];

function directedEngineLabel(id) {
  if (id === 'openai') {
    const model = byId('directedApiModel').selectedOptions[0]?.textContent || byId('directedApiModel').value;
    return model ? `OpenAI API · ${model}` : 'OpenAI API';
  }
  return DIRECTED_ROUTES.find(([engine]) => engine === id)?.[1] || id;
}

function currentRegionPlan() {
  return savedRegionPlan?.file === file && savedRegionPlan.exact === byId('baiduExact').value
    && savedRegionPlan.intent === byId('segmentationIntent').value.trim()
    ? savedRegionPlan.regions : null;
}

function storeRegionPlan(regions) {
  savedRegionPlan = {file, exact: byId('baiduExact').value, intent: byId('segmentationIntent').value.trim(), regions};
  const choices = byId('engineChoices');
  const direct = choices.querySelector('input[value="baidu-direct"]');
  if (!direct.dataset.explicit) direct.checked = false;
  const automatic = choices.querySelector('input[value="decompose"]');
  if (!automatic.dataset.explicit) automatic.checked = false;
  choices.querySelector('input[value="baidu-qwen"]').checked = true;
  updateAllEngines();
}

function finishRegionPreview(message) {
  comparison = null;
  activeJobId = null;
  setBusy(false);
  byId('regionPlanStatus').textContent = message;
  byId('regionPlanStatus').hidden = false;
  byId('progressStage').textContent = message;
  byId('progressTrack').classList.remove('is-indeterminate');
  byId('progressCaption').textContent = 'Puedes continuar desde los controles de generación.';
  setOutputBadge('Vista de regiones', 'ready');
}

function previewRegions() {
  if (isBusy || !file) return;
  comparison = { directed: true, previewRegionsOnly: true };
  setBusy(true);
  const cached = currentRegionPlan();
  if (cached) return handleDirected({segmentation: cached});
  progressBlock.hidden = false;
  byId('progressStage').textContent = 'Qwen4 está proponiendo regiones';
  setOutputBadge('Analizando regiones', 'running');
  void submitDirected('plan-baidu');
}

let lookupController = null;
async function findLogo(recreate) {
  if (!file || isBusy) return;
  const original = file;
  const controller = new AbortController();
  lookupController = controller;
  const {signal} = controller;
  const results = byId('lookupResults');
  const input = byId('logoBrand');
  let name = input.value.trim();
  setBusy(true);
  const link = (parent, title, url) => {
    const a = document.createElement('a');
    a.href = url;
    a.target = '_blank';
    a.rel = 'noopener noreferrer';
    a.textContent = title;
    parent.append(a);
  };
  try {
    if (!name) {
      results.textContent = 'Identificando la marca con Qwen local…';
      const body = new FormData();
      body.append('file', original);
      const response = await fetch('/api/logo-name', {method:'POST', body, signal});
      if (!response.ok) throw Error();
      name = (await response.json()).brand;
      input.value = name;
    }
    if (!name) {
      results.textContent = 'Escribe la marca para buscarla.';
    } else {
      results.textContent = 'Buscando logos en Wikidata…';
      const response = await fetch('/api/logo-search?brand=' + encodeURIComponent(name), {signal});
      if (!response.ok) throw Error();
      const {matches} = await response.json();
      results.textContent = matches.length ? 'Posibles versiones en Wikimedia. Comprueba la variante y su procedencia.' : 'Sin archivos coincidentes. Prueba otro nombre.';
      for (const item of matches) {
        const row = document.createElement('p');
        row.append(item.label + ' · ');
        if (item.official) {
          link(row, 'Archivo oficial', item.official);
          row.append(' · ');
        }
        link(row, item.format, item.file);
        row.append(' · ');
        link(row, 'Fuente y licencia', item.source);
        if (item.site) {
          row.append(' · ');
          link(row, 'Sitio oficial', item.site);
        }
        results.append(row);
      }
    }
  } catch {
    results.textContent = signal.aborted ? 'Búsqueda cancelada' : 'Búsqueda no disponible. Puedes vectorizar en local.';
  } finally {
    lookupController = null;
    setBusy(false);
  }
  if (!signal.aborted && original === file && recreate) startDirected(['decompose']);
}
byId('lookupStart').onclick = () => findLogo(true);
byId('lookupOnly').onclick = () => findLogo(false);

async function startDirected(selectedEngines) {
  if (!file || isBusy) return;
  const queue = selectedEngines || Array.from(byId('engineChoices').querySelectorAll('input:checked'), input => input.value);
  if (!queue.length) return showError('Selecciona al menos un motor.');
  clearResult();
  setBusy(true);
  comparison = {
    queue, candidates: [], cards: new Map(queue.map(id => [id, createBatchCard(id)])),
    directed: true, phase: 'generate', stopped: false, best: null, bestReviewed: null, reviews: [],
    attemptCount: 0, engines: DIRECTED_ROUTES,
    allowCloud: byId('directedCloud').checked,
    allowApi: byId('directedApi').checked && engineAvailability.openai_api_ready,
  };
  byId('compareReferenceImage').src = previewUrl;
  byId('compareReference').hidden = false;
  byId('compareCandidateLabel').hidden = false;
  byId('compareLayout').classList.add('is-comparing');
  byId('compareReport').hidden = false;
  progressBlock.hidden = false;
  directedNext(queue.shift());
}

async function submitDirected(engine, fields = {}) {
  const run = comparison;
  if (!run?.directed || run.stopped) return;
  const form = new FormData();
  form.append('file', file, file.name);
  if (engine.startsWith('provider:')) {
    form.set('provider_name', engine.slice(9));
    engine = 'cloud-llm';
  }
  form.append('engine', engine);
  if (engine === 'openai') form.append('model', byId('directedApiModel').value || modelSelect.value);
  if (engine === 'decompose') {
    if (byId('learnLocal').checked) form.set('preferences', localStorage.getItem('svg-engine-counts') || '{}');
    form.set('font_threshold', String(byId('fontThreshold').valueAsNumber / 100));
    form.set('fit_threshold', String(byId('fitThreshold').valueAsNumber / 100));
    form.set('fit_tries', byId('fitTries').value);
    form.set('fit_confirm', byId('fitConfirm').checked);
    detailFiles.forEach(detail => form.append('details',detail,detail.name));
    form.set('fit_manual', byId('fitManual').checked);
  }
  form.append('exact_regions', byId('baiduExact').value);
  form.append('segmentation_intent', byId('segmentationIntent').value.trim());
  form.append('background', byId('backgroundSelect').value);
  form.append('compare', 'true');
  Object.entries(fields).forEach(([key, value]) => form.append(key, value));
  try {
    const job = await parseResponse(await postJob(form));
    if (comparison !== run || run.stopped) {
      await fetch(`/api/jobs/${job.id}/cancel`, { method: 'POST' });
      if (comparison === run) finishDirected('Flujo detenido.');
      return;
    }
    activeJobId = job.id;
    await pollJob(job.id);
  } catch (error) {
    if (comparison === run) handleDirected({ error: error.message });
  }
}

function directedOptions(run) {
  return run.engines.filter(([id]) => {
    if ((id.startsWith('provider:') || ['codex','codex-astra','openai','gemini','anthropic'].includes(id)) && (byId('mode').value !== 'lab' || engineAvailability.cloud_enabled === false)) return false;
    if (id.startsWith('codex') && !run.allowCloud) return false;
    if (id === 'openai' && !run.allowApi) return false;
    return true;
  });
}

async function explainComparison(result, target) {
  if (!result.comparison_reference_url || !result.comparison_candidate_url) return;
  const loadPixels = async url => {
    const image = new Image();
    image.src = url;
    await image.decode();
    const canvas = document.createElement('canvas');
    canvas.width = image.naturalWidth;
    canvas.height = image.naturalHeight;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(image, 0, 0);
    return ctx.getImageData(0, 0, canvas.width, canvas.height);
  };
  try {
    const [a, b] = await Promise.all([result.comparison_reference_url, result.comparison_candidate_url].map(loadPixels));
    if (a.width !== b.width || a.height !== b.height) return;
    const zones = [0, 0, 0];
    for (let i = 0; i < a.data.length; i += 4) {
      const x = (i / 4) % a.width;
      zones[Math.floor(3 * x / a.width)] += Math.max(...[0, 1, 2].map(c => Math.abs(a.data[i+c] - b.data[i+c])));
    }
    const sum = zones.reduce((x, y) => x+y, 0);
    const names = ['izquierdo', 'central', 'derecho'];
    const largest = Math.max(...zones);
    target.textContent = sum
      ? `El tercio ${names[zones.indexOf(largest)]} concentra el ${Math.round(100 * largest / sum)} % de la diferencia RGB entre las vistas alineadas. La puntuación mide variaciones de color píxel a píxel en el primer plano; también responde a pequeños desplazamientos de bordes.`
      : 'Los dos renders de comparación coinciden píxel por píxel.';
  } catch {
    target.textContent = 'No se pudieron cargar las imágenes para localizar las diferencias.';
  }
}

function directedNext(selected = "baidu-direct") {
  const run = comparison;
  if (!run?.directed || run.stopped) return;
  byId('rejectResult').disabled = true;
  const engine = selected;
  const label = directedEngineLabel(engine);
  run.currentCard = run.cards.get(engine);
  run.currentCard.score.textContent = 'Generando…';
  run.attemptCount += 1;
  run.phase = 'generate';
  run.label = label;
  if (engine === 'baidu-qwen') {
    const regions = currentRegionPlan();
    if (regions) return void submitDirected('baidu-qwen', { directed: 'true', approved_regions: JSON.stringify(regions) });
    run.phase = 'segment';
    run.currentCard.score.textContent = 'Qwen4 está delimitando regiones';
    return void submitDirected('plan-baidu');
  }
  byId('compareSummary').textContent = `Intento ${run.attemptCount} · ${label}`;
  setOutputBadge('Generando', 'running');
  const cloudEngine = engine === 'codex' || engine === 'codex-astra';

  void submitDirected(cloudEngine ? 'codex' : engine, cloudEngine ? {
    model: engine === 'codex-astra' ? 'gpt-6.2-astra' : 'gpt-6.2-sol',
    directed: 'true',
    vector_feedback: run.feedback || '',
    compare: 'true',
  } : { directed: 'true' });
}

function finishDirected(message, approved = false) {
  comparison.best = comparison.bestReviewed || comparison.best;
  const hasResult = !!comparison.best;
  finishedDirected = comparison;
  finishComparison(message);
  byId('rejectResult').hidden = true;
  byId('judgeBatch').hidden = !finishedDirected.candidates.length;
  byId('providerReview').hidden = byId('judgeBatch').hidden || byId('mode').value === 'local' || !byId('providerJudge').options.length;
  byId('judgeSol').hidden = byId('judgeBatch').hidden || !engineAvailability.codex_cli_ready || byId('mode').value === 'local';
  const latestRegions = [...finishedDirected.candidates].reverse().find(candidate => candidate.result.regions?.length);
  const reviewRegions = byId('reviewLatestRegions');
  reviewRegions.hidden = !latestRegions;
  const finished = finishedDirected;
  reviewRegions.onclick = latestRegions ? () => openRegionReview(finished, latestRegions) : null;
  byId('progressCaption').textContent = approved
    ? 'SVG vectorial revisado frente a la referencia.'
    : hasResult ? 'Puedes comparar y descargar el mejor SVG disponible.' : 'Aún no hay un SVG para descargar.';
  const parts = finishedDirected.best?.result?.parts_report;
  if (parts?.length && !approved && !finishedDirected.bestReviewed) {
    const accepted = parts.every(part => part.accepted);
    setOutputBadge(accepted ? 'Umbrales locales alcanzados' : 'Revisar regiones', accepted ? 'ready' : 'error');
    byId('progressCaption').textContent = accepted ? 'SVG listo para descargar.' : 'Revisa el detalle de cada región antes de descargar.';
    return;
  }
  if (hasResult) setOutputBadge(approved ? '✓ ' + finishedDirected.judge : 'Requiere revisión', approved ? 'ready' : 'error');
}

function downloadSelectedSvg(result) {
  if (result.download_url && result.format !== 'png' && !result.vector_issues?.length) {
    byId('downloadButton').click();
  }
}

function showAttemptReview(engine, score, detail) {
  byId('attemptReviewTitle').textContent = engine;
  byId('attemptReviewScore').textContent = score;
  byId('attemptReviewDetail').textContent = detail;
  const dialog = byId('attemptReview');
  if (!dialog.open) dialog.showModal();
}

function createBatchCard(id, titleOverride) {
  const card = document.createElement('article');
  card.className = 'batch-card';
  const title = document.createElement('h3');
  title.textContent = titleOverride || directedEngineLabel(id);
  const image = document.createElement('img');
  image.alt = 'Vista previa de ' + title.textContent;
  image.hidden = true;
  const score = document.createElement('strong');
  score.textContent = 'En espera';
  const detail = document.createElement('p');
  card.append(title, image, score, detail);
  byId('batchGallery').append(card);
  return { image, score, detail, card };
}

function finishGeneration(run) {
  if (run.queue.length) return directedNext(run.queue.shift());
  finishDirected('Generación terminada. Pulsa «Comparar en local» para evaluar los SVG.');
}

function reviewBatchNext(run) {
  const candidate = run.reviewQueue.shift();
  if (!candidate) {
    const winner = run.bestReviewed;
    const message = winner
      ? run.judge + ' · ' + winner.label + '. ' + winner.verdict
      : 'Evaluación no disponible';
    finishDirected(message, Boolean(winner?.accepted));
    if (winner) winner.card.score.append(run.reviewFailed ? ' · Mejor de los evaluados' : ' · Ganador');
    if (winner) showAttemptReview(winner.label, (run.reviewFailed ? 'Mejor de los evaluados · ' : 'Ganador · ') + winner.quality + '/100', winner.verdict);
    return;
  }
  run.pending = candidate;
  run.label = candidate.label;
  run.phase = 'review';
  byId('compareSummary').textContent = run.judge + ' · ' + candidate.label;
  void submitDirected(run.provider ? 'review-cloud' : run.useSol ? 'review-sol' : 'review-local', {provider_name: run.provider || '', candidate_id: candidate.id, incumbent_id: run.bestReviewed?.id || ''});
}

byId('judgeBatch').onclick = () => judgeResults(false);
byId('judgeSol').onclick = () => judgeResults(true);
byId('judgeProvider').onclick = () => judgeResults(true, byId('providerJudge').value);
function judgeResults(cloud, provider = '') {
  if (!finishedDirected || isBusy) return;
  comparison = finishedDirected;
  finishedDirected = null;
  comparison.bestReviewed = null;
  comparison.provider = provider;
  comparison.useSol = cloud && !provider;
  comparison.judge = provider || (cloud ? 'Sol' : engineAvailability.local_model || 'Local');
  comparison.reviewFailed = false;
  comparison.reviewQueue = [...comparison.candidates];
  for (const candidate of comparison.reviewQueue) candidate.card.score.textContent = 'Pendiente de evaluar';
  comparison.stopped = false;
  byId('providerReview').hidden = byId('judgeSol').hidden = byId('judgeBatch').hidden = true;
  setBusy(true);
  reviewBatchNext(comparison);
};

function openRegionReview(run, candidate) {
  const dialog = byId('regionReview');
  const regions = candidate.result.regions;
  const approved = candidate.approvedRegions;
  const maskDrafts = candidate.maskDrafts ??= new Map();
  const retry = byId('retryPendingRegions');
  const engineSelects = new Map();
  const notes = new Map();
  const smallTextModes = new Map();
  const perRegionButtons = [];
  const update = () => {
    byId('regionReviewStatus').textContent = (regions.length - approved.size) + ' para regenerar · ' + approved.size + ' para conservar';
    retry.textContent = 'Regenerar secciones seleccionadas (' + (regions.length - approved.size) + ')';
    retry.disabled = approved.size === regions.length || isBusy;
    byId('editPendingRegions').disabled = retry.disabled;
    for (const button of perRegionButtons) button.disabled = isBusy;
  };
  byId('regionReviewCards').replaceChildren(...regions.map(region => {
    const card = document.createElement('article');
    card.className = 'batch-card';
    const heading = document.createElement('h3');
    heading.textContent = 'Región ' + (region.index + 1) + (region.score != null ? ' · similitud ' + region.score + '/100' : '');
    const pair = document.createElement('div');
    pair.className = 'region-review-pair';
    for (const [label, url] of [['Recorte original', region.reference_url], ...(region.failed ? [] : [['Resultado vectorial', region.preview_url]])]) {
      const figure = document.createElement('figure');
      const caption = document.createElement('figcaption');
      caption.textContent = label;
      const image = document.createElement('img');
      image.src = url;
      image.alt = label + ' de la región ' + (region.index + 1);
      figure.append(caption, image);
      pair.append(figure);
    }
    const label = document.createElement('label');
    const checkbox = document.createElement('input');
    checkbox.type = 'checkbox';
    checkbox.checked = !approved.has(region.index);
    checkbox.onchange = () => {
      if (checkbox.checked) approved.delete(region.index);
      else approved.add(region.index);
      update();
    };
    label.append(checkbox, ' Regenerar esta región');
    if (region.failed) {
      approved.delete(region.index);
      checkbox.checked = true;
      checkbox.disabled = true;
      const note = document.createElement('p');
      note.className = 'region-review-failed';
      note.textContent = 'Esta región falló en el último intento: no hay vector que conservar. Déjala pendiente y regénerala.';
      card.append(note);
    }
    const engineRow = document.createElement('label');
    engineRow.className = 'region-engine-row';
    const engineSelect = document.createElement('select');
    engineSelect.className = 'region-engine-select';
    for (const [value, text] of [['baidu', 'Unlimited-SVG (complejos o degradados)'], ['potrace', 'Potrace (tinta plana)'], ['vtracer', 'VTracer local'], ['font-fit', 'Tipografía local · ajustar fuente']]) {
      const option = document.createElement('option');
      option.value = value;
      option.textContent = text;
      engineSelect.append(option);
    }
    for (const [provider, label, ready] of [
      ['codex', 'Codex CLI', engineAvailability.codex_cli_ready],
      ['openai', 'OpenAI API', engineAvailability.openai_api_ready],
    ]) {
      if (!ready || byId('mode').value === 'local') continue;
      const group = document.createElement('optgroup');
      group.label = label + ' · envía el recorte a OpenAI';
      const models = new Map((engineAvailability.openai_models || []).map(model => [model.id, model.label]));
      if (modelSelect.value) models.set(modelSelect.value, modelSelect.selectedOptions[0]?.textContent || modelSelect.value);
      for (const [id, name] of models) group.append(new Option(name, provider + ':' + id));
      engineSelect.append(group);
    }
    for (const [provider, model] of Object.entries(byId('mode').value === 'local' ? {} : engineAvailability.vision_providers || {})) {
      engineSelect.append(new Option(provider + ' API · ' + model, provider + ':' + model));
    }
    engineSelect.value = region.engine_hint || byId('pendingRegionEngine').value;
    engineSelects.set(region.index, engineSelect);
    engineRow.append('Elige cómo regenerar esta región: ', engineSelect);
    if (region.engine_hint) {
      const hint = document.createElement('p');
      hint.className = 'region-engine-hint';
      hint.textContent = region.small_text
        ? 'Texto pequeño detectado. Prueba Tipografía local con el texto exacto, Potrace o elige un modelo CLI/API y activa «Texto pequeño · identificar fuente».'
        : region.engine_hint === 'potrace'
        ? 'Sugerencia: tinta plana detectada; Potrace conserva contornos exactos sin reinterpretar.'
        : 'Sugerencia: contenido complejo o degradados; Unlimited-SVG suele fidelizar mejor.';
      card.append(hint);
    }
    const instructionsLabel = document.createElement('label');
    instructionsLabel.className = 'region-instructions';
    const instructionsInput = document.createElement('textarea');
    instructionsInput.rows = 2;
    instructionsInput.maxLength = 400;
    instructionsInput.placeholder = 'Opcional. Para CLI o API, escribe el texto exacto entre comillas e indica el estilo. Para motores locales, describe el ajuste del recorte.';
    instructionsInput.setAttribute('aria-label', 'Instrucciones de la región ' + (region.index + 1));
    notes.set(region.index, instructionsInput);
    instructionsLabel.append('Instrucciones de la región: ', instructionsInput);
    const typographyLabel = document.createElement('label');
    const typography = document.createElement('input');
    typography.type = 'checkbox';
    typographyLabel.append(typography, ' Texto pequeño · identificar fuente');
    const updateTypography = () => {
      typographyLabel.hidden = !/^(codex|openai|gemini|anthropic):/.test(engineSelect.value);
      if (typographyLabel.hidden) typography.checked = false;
      instructionsInput.maxLength = typography.checked ? 389 : 400;
    };
    typographyLabel.style.display = 'none';
    const normalHint = instructionsInput.placeholder;
    const showTypography = () => {
      const fit = engineSelect.value === 'font-fit';
      instructionsLabel.firstChild.textContent = fit ? 'Texto exacto que debe aparecer en esta región' : 'Instrucciones de la región';
      instructionsInput.placeholder = fit ? 'Ejemplo: Better Ingredients. Better Pizza.' : normalHint;
      instructionsInput.setCustomValidity('');
      updateTypography();
      typographyLabel.style.display = typographyLabel.hidden ? 'none' : '';
    };
    engineSelect.addEventListener('change', showTypography);
    typography.addEventListener('change', updateTypography);
    showTypography();
    smallTextModes.set(region.index, typography);

    const actions = document.createElement('div');
    actions.className = 'region-review-actions';
    const regenOne = document.createElement('button');
    regenOne.type = 'button';
    regenOne.className = 'primary-button';
    regenOne.textContent = 'Regenerar solo esta sección';
    regenOne.onclick = () => submitRetry(new Set([region.index]));
    const editOne = document.createElement('button');
    editOne.type = 'button';
    editOne.className = 'secondary-button';
    editOne.textContent = 'Editar máscara';
    editOne.onclick = () => {
      const pendingIndices = [region.index];
      dialog.close();
      openRegionEditor({
        source: previewUrl,
        regions: maskDrafts.get(String(region.index)) ?? [shapeOnly(region)],
        locked: regions.filter(other => other.index !== region.index).map(shapeOnly),
        exact: 0,
        message: 'Ajusta solo la máscara de la región ' + (region.index + 1) + '. El resto queda protegido.',
        applyLabel: 'Regenerar con esta máscara', skipLabel: 'Volver a la revisión',
        onApply: edited => {
          maskDrafts.set(String(region.index), edited);
          submitRetry(
            new Set(pendingIndices),
            new Map(pendingIndices.map((index, position) => [index, edited.length === pendingIndices.length ? edited[position] : null])),
          );
        },
        onSkip: edited => {
          maskDrafts.set(String(region.index), edited);
          openRegionReview(run, candidate);
        },
      });
    };
    actions.append(regenOne, editOne);
    perRegionButtons.push(regenOne, editOne);
    const howto = document.createElement('p');
    howto.className = 'field-help';
    howto.textContent = 'Texto pequeño: elige Tipografía local, escribe exactamente lo que dice la imagen y pulsa «Regenerar solo esta sección». Para formas o ilustraciones, usa Unlimited-SVG. Potrace funciona mejor con tintas planas.';
    howto.hidden = engineSelect.value !== 'font-fit';
    engineSelect.addEventListener('change', () => { howto.hidden = engineSelect.value !== 'font-fit'; });
    card.append(heading, pair, label, engineRow, howto, typographyLabel, instructionsLabel, actions);
    return card;
  }));
  const shapeOnly = ({shape, points, id, margin, text_region}) => ({shape, points, ...(text_region ? {text_region} : {}), ...(id ? {id} : {}), ...(margin != null ? {margin} : {})});
  const submitRetry = (pending, overrides = new Map(), layout = null) => {
    if (finishedDirected !== run) return;
    if (isBusy) return showError('Hay una generación en curso; espera a que termine para regenerar.');
    if (!pending.size && !layout) return;
    if ([...overrides.values()].some(region => !region)) {
      showError('Edita una máscara por sección seleccionada para poder regenerarla.');
      return;
    }
    const entries = layout || regions.map(region => ({
      original: region.index, mask: overrides.get(region.index) ?? shapeOnly(region),
    }));
    const nextPending = new Set();
    const keep = [];
    entries.forEach(({original}, index) => {
      if (original == null || pending.has(original)) nextPending.add(index);
      else keep.push(original);
    });
    for (const index of nextPending) {
      const original = entries[index].original;
      if (engineSelects.get(original)?.value !== 'font-fit') continue;
      const field = notes.get(original);
      const literal = field.value.trim();
      field.setCustomValidity(!literal || literal.includes('\n') ? 'Escribe el texto exacto de una sola línea.' : '');
      field.oninput = () => field.setCustomValidity('');
      if (!field.reportValidity()) return;
    }
    if (dialog.open) dialog.close();
    comparison = run;
    finishedDirected = null;
    run.stopped = false;
    run.phase = 'generate';
    run.regionDraft = { pending: nextPending, candidate };
    run.label = 'Baidu por partes · revisión ' + (++run.attemptCount);
    run.currentCard = createBatchCard('baidu-qwen', run.label);
    run.currentCard.score.textContent = 'Regenerando ' + nextPending.size + ' de ' + entries.length + ' regiones…';
    setBusy(true);
    byId('providerReview').hidden = byId('judgeSol').hidden = byId('judgeBatch').hidden = true;
    byId('reviewLatestRegions').hidden = true;
    const globalEngine = byId('pendingRegionEngine').value;
    const engines = {};
    const instructions = {};
    for (const index of nextPending) {
      const original = entries[index].original;
      const select = engineSelects.get(original);
      const value = select ? select.value : globalEngine;
      engines[index] = value;
      const text = (notes.get(original)?.value || '').trim();
      const manuallyEdited = Boolean(layout) || overrides.has(original);
      const cloud = /^(codex|openai|gemini|anthropic):/.test(value);
      if (cloud && smallTextModes.get(original)?.checked) instructions[index] = 'SMALL_TEXT:' + text.slice(0,389);
      else if (text && (!manuallyEdited || cloud || value === 'font-fit')) instructions[index] = text;
    }
    void submitDirected('baidu-qwen', {
      directed: 'true',
      approved_regions: JSON.stringify(entries.map(entry => entry.mask)),
      region_source_id: candidate.id,
      keep_region_indices: JSON.stringify(keep),
      region_retry_engine: 'potrace',
      ...(Object.keys(engines).length ? { region_retry_engines: JSON.stringify(engines) } : {}),
      ...(Object.keys(instructions).length ? { region_instructions: JSON.stringify(instructions) } : {}),
    });
  };
  retry.onclick = () => submitRetry(new Set(regions.filter(region => !approved.has(region.index)).map(region => region.index)));
  byId('editPendingRegions').onclick = () => {
    const kept = regions.filter(region => approved.has(region.index)).map(shapeOnly);
    const pendingRegions = regions.filter(region => !approved.has(region.index));
    const draftKey = pendingRegions.map(region => region.index).join(",");
    const editingIds = new Map(pendingRegions.map(region => [region.index, region.id || 'edit-region-' + region.index]));
    dialog.close();
    openRegionEditor({
      source: previewUrl, regions: maskDrafts.get(draftKey) ?? pendingRegions.map(region => ({...shapeOnly(region), id: editingIds.get(region.index)})), locked: kept, exact: 0,
      message: 'Ajusta las máscaras seleccionadas. Las regiones verdes están protegidas.',
      applyLabel: 'Regenerar todas las regiones editadas', skipLabel: 'Volver a la revisión',
      onApply: edited => {
        maskDrafts.set(draftKey, edited);
        const geometry = region => JSON.stringify([region.shape, region.points, region.margin ?? .008]);
        const remaining = new Set(pendingRegions);
        const layout = regions.filter(region => approved.has(region.index))
          .map(region => ({original: region.index, mask: shapeOnly(region)}));
        const modified = new Set();
        for (const mask of edited) {
          const original = [...remaining].find(region => editingIds.get(region.index) === mask.id)
            || [...remaining].find(region => geometry(region) === geometry(mask));
          if (original) remaining.delete(original);
          if (original && geometry(original) !== geometry(mask)) modified.add(original.index);
          layout.push({original: original?.index, mask: original && !modified.has(original.index) ? shapeOnly(original) : mask});
        }
        if (!modified.size && !layout.some(entry => entry.original == null)) {
          openRegionReview(run, candidate);
          return showError(remaining.size ? 'Añade o modifica una máscara para previsualizar la regeneración.' : 'Todavía no hay cambios en las máscaras.');
        }
        submitRetry(modified, new Map(), layout);
      },
      onSkip: edited => {
        maskDrafts.set(draftKey, edited);
        openRegionReview(run, candidate);
      },
    });
  };
  update();
  dialog.showModal();
}

function handleDirected(job) {
  const run = comparison;
  activeJobId = null;
  if (run.previewRegionsOnly) {
    if (run.stopped || job.status === 'cancelled') return finishRegionPreview('Previsualización cancelada.');
    openRegionEditor({
      source: previewUrl,
      regions: job.segmentation || [],
      exact: Number(byId('baiduExact').value),
      message: job.error || job.mask_quality?.message || '',
      applyLabel: 'Guardar regiones',
      skipLabel: 'Cerrar sin guardar',
      onApply: regions => {
        storeRegionPlan(regions);
        finishRegionPreview('Regiones guardadas. Baidu por partes usará estos recortes al generar.');
      },
      onSkip: () => finishRegionPreview('Previsualización cerrada.'),
    });
    return;
  }
  if (run.stopped || job.status === 'cancelled') return finishDirected('Flujo detenido.');
  if (run.phase === 'segment') {
    openRegionEditor({
      source: previewUrl,
      regions: job.segmentation || [],
      exact: Number(byId('baiduExact').value),
      message: job.error || job.mask_quality?.message || '',
      onSave: regions => {
        storeRegionPlan(regions);
        run.currentCard.score.textContent = 'Regiones guardadas';
        const message = 'Regiones guardadas. Pulsa «Generar SVG seleccionados» para usarlas.';
        finishDirected(message);
        byId('regionPlanStatus').textContent = message;
        byId('regionPlanStatus').hidden = false;
      },
      onApply: regions => {
        run.phase = 'generate';
        run.currentCard.score.textContent = 'Vectorizando regiones aprobadas…';
        void submitDirected('baidu-qwen', { directed: 'true', approved_regions: JSON.stringify(regions) });
      },
      onSkip: () => {
        run.currentCard.score.textContent = 'Omitido';
        finishGeneration(run);
      },
    });
    return;
  }
  const row = document.createElement('li');
  byId('compareAttempts').append(row);
  if (run.phase === 'generate') {
    const result = job.result;
    if (!result || result.format === 'png') {
      const failedDraft = run.regionDraft;
      run.regionDraft = null;
      row.textContent = `${run.label} · ${job.error || 'Sin SVG válido'}`;
      run.currentCard.score.textContent = "Sin SVG";
      run.currentCard.detail.textContent = row.textContent;
      if (failedDraft) {
        const retry = document.createElement('button');
        retry.className = 'secondary-button';
        retry.textContent = 'Volver a las secciones';
        retry.onclick = () => { if (!isBusy) openRegionReview(run, failedDraft.candidate); };
        run.currentCard.card.append(retry);
      }
      return finishGeneration(run);
    }
    const card = run.currentCard;
    for (const ref of result.parts_report?.[0]?.references || []) {
      const summary = document.createElement('p');
      summary.style.overflowWrap = 'anywhere';
      summary.textContent = ref.name + (ref.region ? ' · Región ' + ref.region : '') +
        ' · ' + ref.status + (ref.width ? ' · ' + ref.width + ' × ' + ref.height + ' px' : '');
      card.card.append(summary);
    }
    for (const part of result.parts_report || []) {
      const roles = {art:'Ilustración', font:'Texto tipográfico', script:'Rotulación', flat:'Forma plana', mark:'Símbolo'};
      const engineNames = {smooth:'Curvas de tinta plana', palette:'Trazado por paleta', registro: '® reconstruido', rotulo: 'Rótulo de alta precisión', tipografia: 'Tipografía local'};
      const line = document.createElement('p');
      const pct = value => Math.round(value * 100) + '%';
      line.textContent = 'Región ' + (part.id+1) + ' · ' + (part.role ? part.planner + ' · ' + roles[part.role] + ' (' + part.pieces + ') · ' : '') + (engineNames[part.engine] || part.engine || 'Falló') +
        (part.inferred_symbol ? ' · Símbolo inferido a baja resolución, revisa el detalle' : '') +
        (part.engine === 'tipografia' ? ' · ' + part.font : '') +
        ' · ' + part.attempts.length + (part.attempts.length === 1 ? ' intento · ' : ' intentos · ') + part.seconds + ' s' +
        (part.engine ? ' · IoU ' + pct(part.iou) + ' · F1 ' + pct(part.f1) + ' · cobertura ' + pct(part.coverage) +
        (part.holes ? ' · huecos conservados' : ' · cambiaron los huecos') : '') +
        ' · mínimo ' + pct(part.threshold) + (part.accepted ? ' · Aceptada' : ' · Revisar');
      card.card.append(line);
    }
    const plannerWarning = result.parts_report?.find(part => part.planner_warning)?.planner_warning;
    if (plannerWarning) {
      const warning = document.createElement('p');
      warning.className = 'error-box';
      warning.textContent = plannerWarning;
      card.card.append(warning);
    }
    const candidate = { id: job.id, label: run.label, result, card };
    const draft = run.regionDraft;
    run.regionDraft = null;
    if (draft) {
      const review = document.createElement('div');
      const changed = result.regions?.filter(region => draft.pending.has(region.index)) || [];
      for (const region of changed) {
        const title = document.createElement('p');
        title.textContent = 'Región ' + (region.index + 1) + (region.failed ? ' · Falló la prueba' : ' · Original y prueba');
        const pair = document.createElement('div');
        pair.className = 'region-review-pair';
        for (const [url, alt] of [[region.reference_url, 'Original'], [region.preview_url, 'Prueba']]) {
          if (alt === 'Prueba' && region.failed) continue;
          const img = document.createElement('img');
          img.src = url;
          img.alt = alt;
          pair.append(img);
        }
        review.append(title, pair);
      }
      const apply = document.createElement('button');
      apply.className = 'primary-button';
      apply.type = 'button';
      apply.textContent = 'Aplicar al SVG completo';
      apply.disabled = !changed.length || changed.some(region => region.failed) || Boolean(result.vector_issues?.length);
      const discard = document.createElement('button');
      discard.className = 'secondary-button';
      discard.type = 'button';
      discard.textContent = 'Descartar prueba';
      apply.onclick = () => {
        if (isBusy || finishedDirected !== run) return;
        review.remove();
        row.remove();
        comparison = run;
        finishedDirected = null;
        handleDirected(job);
        showCandidate(result);
      };
      discard.onclick = () => { card.card.remove(); row.remove(); };
      const retrySection = document.createElement('button');
      retrySection.className = 'secondary-button';
      retrySection.type = 'button';
      retrySection.textContent = 'Volver a regenerar una sección';
      retrySection.onclick = () => {
        if (isBusy || finishedDirected !== run) return;
        discard.click();
        const revision = {
          ...draft.candidate, id: job.id, result, maskDrafts: new Map(),
          approvedRegions: new Set(result.regions.filter(region =>
            !region.failed && !draft.pending.has(region.index)).map(region => region.index)),
        };
        openRegionReview(run, revision);
        const first = changed[0]?.index;
        if (first != null) byId('regionReviewCards').children[first]?.scrollIntoView({block: 'nearest'});
      };
      review.append(apply, retrySection, discard);
      card.card.append(review);
      card.score.textContent = 'Prueba de regiones pendiente de aplicar';
      return finishDirected('Revisa las regiones regeneradas antes de aplicarlas al SVG.', false);
    }

    if (result.regions?.length) {
      candidate.approvedRegions = new Set(result.regions.filter(region => !region.failed).map(region => region.index));
      const reviewRegions = document.createElement('button');
      reviewRegions.type = 'button';
      reviewRegions.className = 'secondary-button';
      reviewRegions.textContent = 'Regenerar por secciones';
      reviewRegions.onclick = () => openRegionReview(run, candidate);
      card.card.append(reviewRegions);
    }
    card.image.src = result.comparison_candidate_url || result.preview_png_url;
    card.image.hidden = false;
    card.score.textContent = result.parts_report
      ? result.parts_report.filter(part => part.accepted).length + ' de ' + result.parts_report.length + ' regiones aceptadas'
      : 'Similitud automática de píxeles · ' + (result.similarity ?? '—') + '/100';
    if (result.vector_issues?.length) {
      card.detail.textContent = 'SVG con limitaciones · ' + result.vector_issues.join(', ');
      const sourceDownload = document.createElement('a');
      sourceDownload.href = result.download_url;
      sourceDownload.download = result.filename;
      sourceDownload.className = 'secondary-button';
      sourceDownload.textContent = 'Descargar SVG original del motor';
      const pngDownload = document.createElement('a');
      pngDownload.href = result.preview_png_url;
      pngDownload.download = result.filename.replace(/\.svg$/i, '.png');
      pngDownload.className = 'secondary-button';
      pngDownload.textContent = 'Descargar vista PNG';
      card.card.append(sourceDownload, ' ', pngDownload);
    } else {
      const download = document.createElement('a');
      download.href = result.download_url;
      download.download = result.filename;
      download.className = 'download-button';
      download.textContent = result.regions?.length ? 'Descargar SVG ensamblado' : 'Descargar SVG';
      const prefer = document.createElement('button');
      prefer.type = 'button';
      prefer.className = 'secondary-button';
      prefer.textContent = 'Elegir este SVG';
      prefer.addEventListener('click', () => {
        if (byId('learnLocal').checked && result.parts_report && prefer.getAttribute('aria-pressed') !== 'true') {
          try {
            const counts = JSON.parse(localStorage.getItem('svg-engine-counts') || '{}');
            for (const part of result.parts_report.filter(p => p.accepted)) {
              const key = [part.role || part.kind, part.engine].join('/');
              counts[key] = Math.min(10000, (counts[key] || 0) + 1);
            }
            localStorage.setItem('svg-engine-counts', JSON.stringify(counts));
          } catch {}
        }
        for (const button of byId('batchGallery').querySelectorAll('[aria-pressed]')) {
          button.setAttribute('aria-pressed', String(button === prefer));
          button.textContent = button === prefer ? 'Tu elección' : 'Elegir este SVG';
        }
        showCandidate(result);
        byId('rejectResult').hidden = true;
        byId('compareCandidateLabel').textContent = 'Tu elección · ' + candidate.label;
      });
      prefer.setAttribute('aria-pressed', 'false');
      card.card.append(download, ' ', prefer);
    }
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'secondary-button';
    button.title = 'Mostrar este resultado y descargar su SVG si está disponible';
    button.textContent = `${run.label} · similitud visual ${result.similarity ?? '—'}/100`;
    button.addEventListener('click', () => {
      showCandidate(result);
      byId('rejectResult').hidden = true;
      byId('compareCandidateLabel').textContent = candidate.label;
      if (candidate.review && !candidate.review.accepted) setOutputBadge('Requiere revisión', 'error');
      downloadSelectedSvg(result);
    });
    const explanation = document.createElement('p');
    explanation.className = 'field-help';
    row.append(button, explanation);
    if (result.vector_issues?.length) {
      const unavailable = document.createElement('p');
      unavailable.className = 'field-help';
      unavailable.textContent = 'Limitaciones del SVG: ' + result.vector_issues.join(', ');
      row.append(unavailable);
    }
    void explainComparison(result, explanation);
    if (!result.vector_issues?.length) {
      run.candidates.push(candidate);
      if (!run.best || result.similarity > run.best.result.similarity) run.best = candidate;
    }
    showCandidate(result);
    byId('rejectResult').hidden = true;
    return finishGeneration(run);
  }
  const review = job.review;
  if (!review) {
    row.textContent = job.error || 'No se pudo completar la revisión.';
    run.pending.card.score.textContent = 'Evaluación no disponible';
    run.pending.card.detail.textContent = row.textContent;
    run.reviewFailed = true;
    return reviewBatchNext(run);
  }
  run.feedback = `${review.detail} ${review.strategy}`.trim();
  run.reviews.push(`${run.label}: ${review.detail}`);
  row.textContent = `${run.judge} · ${run.feedback}`;
  if (review.preview_url) {
    const link = document.createElement('a');
    link.href = review.preview_url;
    link.target = '_blank';
    link.rel = 'noopener';
    link.textContent = 'Ver comparación ampliada';
    row.append(document.createElement('br'), link);
  }
  run.pending.review = review;
  run.pending.card.score.textContent = (review.judge_model || run.judge) + ' · ' + review.quality + '/100 · px ' + (run.pending.result.similarity ?? '—') + '/100';
  run.pending.card.detail.textContent = review.detail;
  if (review.localized_details?.length) {
    const locations = document.createElement('p');
    locations.className = 'field-help';
    const en = document.documentElement.lang === 'en';
    locations.textContent = (en ? 'Magnified areas in source pixels' : 'Zonas ampliadas en píxeles del original') + ' · ' + review.localized_details.map((item, i) => `${i + 1} (${(item.source_box || item.box).join(', ')})`).join(' · ');
    run.pending.card.detail.after(locations);
  }
  const winner = review.winner === 'previous' ? run.bestReviewed : run.pending;
  if (winner) run.bestReviewed = {...winner, verdict: run.feedback, quality: review.winner === 'previous' ? winner.quality : review.quality, accepted: review.accepted};
  reviewBatchNext(run);
}

async function startComparison() {
  if (!file || isBusy) return;
  if (engineSelect.value === 'baidu-qwen') return startDirected(['baidu-qwen']);
  clearResult();
  setBusy(true);
  const extractColor = engineSelect.value === 'color-mask';
  const maskColor = byId('maskColor').value;
  const engines = extractColor ? [['color-mask', 'Extracción por color · local']] : [
    ['curve-inks', 'Potrace · contornos por tinta'],
    ['flat-inks', 'Trazado local por tintas'],
    ['vtracer', 'VTracer'],
    ['baidu', 'Baidu por franjas'],
    ['baidu-direct', 'Baidu en una pasada'],
    ['qwen', 'Qwen4 directo'],
  ];
  if (!extractColor && engineSelect.value === 'baidu-ernie' && engineAvailability.ernie_ready) engines.push(['baidu-ernie', 'Baidu por partes con ERNIE']);
  if (!extractColor) {
    const index = engines.findIndex(([engine]) => engine === engineSelect.value);
    if (index > 0) engines.unshift(...engines.splice(index, 1));
  }
  if (byId('compareCloud').checked) {
    const cloud = engineAvailability.codex_cli_ready ? 'codex' : engineAvailability.openai_api_ready ? 'openai' : null;
    if (cloud && !extractColor) {
      for (const model of ['gpt-6.2-sol', 'gpt-6.2-astra']) {
        if (engineAvailability.openai_models?.some((entry) => entry.id === model)) engines.push([cloud, model, model]);
      }
    }
    if (engineAvailability.openai_api_ready) engines.push(['imagegen', 'ImageGen · PNG transparente']);
  }
  comparison = {
    engines: engines.filter(([engine]) => !rejectedEngines.has(engine)),
    index: 0, best: null, stopped: false, maskColor, extractColor,
    imagegenInstructions: [extractColor ? `Aísla solo el color ${maskColor} del símbolo y sus bordes, elimina los demás colores y conserva los huecos con transparencia.` : '',
      byId('imagegenInstructions').value.trim()].filter(Boolean).join(' ').slice(0, 2000),
  };
  byId('compareReferenceImage').src = previewUrl;
  byId('compareReference').hidden = false;
  byId('compareCandidateLabel').hidden = false;
  byId('compareLayout').classList.add('is-comparing');
  byId('compareReport').hidden = false;
  progressBlock.hidden = false;
  await nextComparisonAttempt();
}

function finishComparison(message) {
  const best = comparison.best;
  comparison = null;
  activeJobId = null;
  setBusy(false);
  byId('compareSummary').textContent = message;
  byId('progressTrack').classList.remove('is-indeterminate');
  if (best) {
    showCandidate(best.result);
    byId('compareCandidateLabel').textContent = `Resultado seleccionado · ${best.label}`;
    byId('progressStage').textContent = 'Comparación terminada';
  } else {
    setOutputBadge('Sin resultado disponible', 'error');
    byId('progressStage').textContent = 'Comparación terminada';
  }
}

async function nextComparisonAttempt() {
  if (!comparison) return;
  if (comparison.stopped || comparison.index >= comparison.engines.length) {
    const best = comparison.best;
    finishComparison(comparison.stopped ? 'Comparación detenida.' : best
      ? `Mejor intento: ${best.label}, ${best.result.similarity}/100. Ningún motor alcanzó el umbral de ${SIMILARITY_TARGET}.`
      : 'Ningún motor generó un SVG para comparar.');
    return;
  }
  const [engine, label, model] = comparison.engines[comparison.index];
  byId('compareSummary').textContent = `Intento ${comparison.index + 1} de ${comparison.engines.length} · ${label} · umbral ${SIMILARITY_TARGET}/100`;
  byId('progressStage').textContent = `Preparando ${label}`;
  setOutputBadge('Comparando', 'running');
  const form = new FormData();
  form.append('file', file, file.name);
  form.append('background', byId('backgroundSelect').value);
  form.append('engine', engine);
  form.append('exact_regions', byId('baiduExact').value);
  form.append('segmentation_intent', byId('segmentationIntent').value.trim());
  form.append('compare', 'true');
  if (engine === 'imagegen') form.append('imagegen_instructions', comparison.imagegenInstructions);
  if (engine === 'color-mask') form.append('mask_color', comparison.maskColor);
  if (model) form.append('model', model);
  try {
    const job = await parseResponse(await postJob(form));
    activeJobId = job.id;
    if (comparison.stopped) await fetch(`/api/jobs/${job.id}/cancel`, { method: 'POST' });
    await pollJob(job.id);
  } catch (error) {
    if (!comparison) return;
    recordComparisonAttempt({ status: 'error', error: error.message });
  }
}

function recordComparisonAttempt(job) {
  const [, label] = comparison.engines[comparison.index];
  const result = job.result;
  const row = document.createElement('li');
  if (result && (Number.isFinite(result.similarity) || comparison.extractColor)) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'secondary-button';
    button.textContent = comparison.extractColor ? label : `${label} · ${result.similarity}/100${result.engine?.includes('respaldo') ? ' · VTracer de respaldo' : ''}`;
    const previewCandidate = () => {
      showCandidate(result);
      byId('compareCandidateLabel').textContent = `Resultado generado · ${label}`;
    };
    button.title = 'Mostrar este resultado y descargar su SVG si está disponible';
    button.addEventListener('click', () => {
      previewCandidate();
      downloadSelectedSvg(result);
    });
    row.append(button);
    previewCandidate();
    if (!comparison.best || result.similarity > comparison.best.result.similarity) comparison.best = { label, result };
  } else {
    row.textContent = `${label} · ${job.status === 'cancelled' ? 'Cancelado' : job.error || 'Sin SVG válido'}`;
  }
  byId('compareAttempts').append(row);
  activeJobId = null;
  if (result && comparison.extractColor && !comparison.stopped) {
    finishComparison(`Extracción lista: ${label}. Revisa los contornos y huecos frente al original.`);
    return;
  }
  if (result?.similarity >= SIMILARITY_TARGET && !comparison.stopped) {
    finishComparison(`Umbral alcanzado: ${label}, ${result.similarity}/100. Comprueba el resultado frente a la referencia.`);
    return;
  }
  comparison.index += 1;
  window.setTimeout(nextComparisonAttempt, 350);
}

async function answerFit(job) {
  const dialog = byId('fitDialog');
  const fields = byId('fitFields');
  const q = job.question;
  fields.replaceChildren();
  byId('fitTitle').textContent = q.texts ? 'Confirma cada línea de texto' :
    'Región ' + (q.region+1) + ' · ' + (q.score < 0 ? 'Intento fallido' : Math.round(q.score*100) + '% de ajuste');
  for (const [id, value] of Object.entries(q.texts || {})) {
    const label = document.createElement('label');
    const input = document.createElement('input');
    input.name = id;
    input.required = true;
    input.maxLength = 400;
    input.value = value;
    input.className = 'select-control';
    label.append('Región ' + (Number(id)+1), input);
    fields.append(label);
  }
  byId('fitYes').textContent = q.texts ? 'Confirmar y generar' : 'Probar ' + q.engine;
  byId('fitNo').textContent = q.texts ? 'Cancelar' : 'Conservar el mejor intento';
  const allow = await new Promise(resolve => {
    byId('fitForm').onsubmit = event => { event.preventDefault(); resolve(true); };
    byId('fitNo').onclick = () => resolve(false);
    dialog.oncancel = () => resolve(false);
    dialog.showModal();
  });
  dialog.close();
  if (!allow && q.texts) {
    await fetch('/api/jobs/' + job.id + '/cancel', {method:'POST'});
    return;
  }
  const body = q.texts ? Object.fromEntries(new FormData(byId('fitForm'))) : {allow};
  await parseResponse(await fetch('/api/jobs/' + job.id + '/answer', {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)
  }));
}

async function pollJob(jobId) {
  if (!activeJobId || activeJobId !== jobId) return;
  try {
    const job = await parseResponse(await fetch(`/api/jobs/${jobId}`, { cache: 'no-store' }));
    if (job.question) await answerFit(job);
    const pct = Math.max(0, Math.min(100, Number(job.progress) || 0));
    const estimated = job.progress_is_estimate;
    const progressTrack = byId('progressTrack');
    const imagegen = job.stage === 'imagegen';
    const analysis = ['recommend', 'recommend-sol', 'review-sol', 'review-local', 'review-cloud', 'plan-baidu'].includes(job.requested_engine);
    const waiting = imagegen || (analysis && job.status === 'running');
    progressTrack.classList.toggle('is-indeterminate', waiting || (estimated && ['generating', 'codex', 'openai'].includes(job.stage) && pct >= 88));
    byId('progressPercent').textContent = waiting ? '—' : `${estimated ? '≈' : ''}${pct}%`;
    byId('progressFill').style.width = `${pct}%`;
    if (waiting) progressTrack.removeAttribute('aria-valuenow');
    else progressTrack.setAttribute('aria-valuenow', String(pct));
    byId('progressStage').textContent = job.stage_label;
    byId('elapsedTime').textContent = formatTime(job.elapsed_seconds || 0);
    byId('progressCaption').textContent = imagegen
      ? 'ImageGen no informa el avance interno. La app comprobará la transparencia al recibir el PNG.'
      : analysis && job.status === 'running'
      ? 'El analista todavía está revisando la imagen.'
      : estimated
      ? ['generating', 'codex', 'openai'].includes(job.stage) && pct >= 88
        ? `${job.stage === 'codex' ? 'Codex' : job.stage === 'openai' ? 'ChatGPT' : 'El modelo local'} sigue trabajando; no informa el avance interno. El porcentaje es orientativo y la barra permanece animada.`
        : job.stage === 'fallback'
          ? 'La salida del modelo no fue utilizable; el trazado local está vectorizando la imagen como respaldo.'
          : ['codex', 'openai'].includes(job.stage)
            ? 'La IA está analizando la imagen; esta etapa no comunica un porcentaje interno.'
            : 'Porcentaje aproximado durante la carga o el trazado; 100% llega tras validar el SVG.'
      : 'El porcentaje refleja la etapa actual del proceso.';

    if (job.status === 'running') {
      setOutputBadge(analysis ? 'Analizando' : 'Generando', 'running');
      window.setTimeout(() => pollJob(jobId), 850);
      return;
    }

    if (comparison?.directed) {
      handleDirected(job);
      return;
    }
    if (comparison) {
      recordComparisonAttempt(job);
      return;
    }
    setBusy(false);
    if (job.recommendation) {
      const keepOriginal = job.recommendation.engine === 'keep-original';
      recommendation = { ...job.recommendation, accepted: !keepOriginal, previousEngine: engineSelect.value };
      if (!keepOriginal) {
        engineSelect.value = recommendation.engine;
        engineSelect.dispatchEvent(new Event('change'));
      }
      updateRecommendationCard();
      byId('recommendationPanel').hidden = false;
      byId('progressStage').textContent = 'Análisis del motor completado';
      byId('progressCaption').textContent = keepOriginal
        ? 'Puedes descargar la referencia tal como la cargaste o generar un SVG si lo necesitas.'
        : 'Todavía no hay un SVG. Pulsa «Vectorizar con Sol» para generar y revisar, o «Generar SVG» para usar el motor recomendado.';
      setOutputBadge('Recomendación lista', 'ready');
      activeJobId = null;
      return;
    }
    if (job.status === 'done' && job.result) {
      showCandidate(job.result);
      return;
    }
    if (job.status === 'cancelled') {
      setOutputBadge('Cancelada');
      byId('progressCaption').textContent = 'La generación se detuvo y liberó el proceso de GPU.';
      return;
    }
    byId('progressPercent').textContent = '—';
    byId('progressTrack').classList.remove('is-indeterminate');
    byId('progressTrack').setAttribute('aria-valuenow', '0');
    byId('progressFill').style.width = '0%';
    setOutputBadge(analysis ? 'Análisis no completado' : 'No se pudo generar', 'error');
    if (analysis) byId('progressStage').textContent = 'No se pudo recomendar un motor';
    const incompleteSvg = (job.error || '').includes('Incomplete SVG');
    showError(incompleteSvg
      ? 'El modelo terminó sin completar el SVG. Puede ocurrir con imágenes muy detalladas o con muchos elementos y texto. Prueba recortar la imagen al elemento que necesitas vectorizar y vuelve a pegarla.'
      : job.error || 'La generación terminó con un error.');
  } catch (error) {
    if (comparison?.previewRegionsOnly) {
      finishRegionPreview('No se pudo consultar la propuesta de Qwen4.');
      return;
    }
    if (comparison?.directed) {
      finishDirected('Se interrumpió la conexión durante la generación o revisión.');
      return;
    }
    if (comparison) {
      finishComparison('Se interrumpió la conexión. Se conservan los intentos disponibles.');
      return;
    }
    setBusy(false);
    setOutputBadge('Conexión interrumpida', 'error');
    showError(error.message || 'No se pudo consultar el avance. Recarga la app si el servidor se detuvo.');
  }
}

async function cancelGeneration() {
  if (lookupController) {
    lookupController.abort();
    return;
  }
  if (comparison) comparison.stopped = true;
  if (!activeJobId) return;
  cancelButton.disabled = true;
  cancelButton.textContent = 'Deteniendo…';
  try {
    await fetch(`/api/jobs/${activeJobId}/cancel`, { method: 'POST' });
  } catch (_) {
    // Polling reports the final state if the connection returns.
  }
}

byId('checkAiSetup').addEventListener('click', checkHealth);

async function checkHealth() {
  const setupStatus = byId('aiSetupStatus');
  setupStatus.textContent = 'Comprobando…';
  try {
    const response = await fetch('/api/health', { cache: 'no-store' });
    setupStatus.textContent = 'Codex no disponible o sin sesión';
    const data = await response.json();
    engineAvailability = data;
    const en = document.documentElement.lang === 'en';
    byId('providerStatus').textContent = data.config_error || ((en ? 'Local model · ' : 'Modelo local · ') + data.local_model);
    for (let i = DIRECTED_ROUTES.length - 1; i >= 0; i--) {
      if (DIRECTED_ROUTES[i][0].startsWith('provider:')) DIRECTED_ROUTES.splice(i,1);
    }
    const judges = byId('providerJudge');
    judges.replaceChildren();
    for (const [key, model] of Object.entries(data.provider_models || {})) {
      const label = key + ' · ' + model;
      DIRECTED_ROUTES.push(['provider:' + key, 'API · ' + label]);
      judges.append(new Option(label, key, false, data.preferred_judge === key));
    }
    for (const [key, title] of [['gemini','Gemini API'],['anthropic','Claude API']]) {
      const index = DIRECTED_ROUTES.findIndex(([id]) => id === key);
      if (index >= 0) DIRECTED_ROUTES.splice(index, 1);
      if (data.vision_providers?.[key]) DIRECTED_ROUTES.push([key, title + ' · ' + data.vision_providers[key]]);
    }
    setupStatus.textContent = data.codex_cli_ready ? 'Codex conectado' : 'Codex no disponible o sin sesión';
    byId('solAnalyst').disabled = !data.codex_cli_ready ||
      !data.openai_models?.some((model) => model.id === 'gpt-6.2-sol');
    if (byId('recommendationAnalyst').value === 'recommend-sol') {
      byId('analystHelp').textContent = byId('solAnalyst').disabled
        ? 'Sol no está disponible en la sesión de Codex. Puedes elegir Qwen4 para analizar en local.'
        : 'Al recomendar con Sol, la imagen se envía a OpenAI a través de tu sesión de Codex.';
    }
    byId('imagegenEngine').disabled = !data.openai_api_ready;
    byId('imagegenEngine').textContent = data.openai_api_ready
      ? 'ImageGen · PNG transparente'
      : 'ImageGen · PNG transparente (requiere clave)';
    byId('imagegenAvailability').textContent = data.openai_api_ready
      ? 'ImageGen es el último intento y entrega PNG transparente.'
      : 'ImageGen requiere una clave de OpenAI para habilitarse.';
    const codexOption = byId('codexEngine');
    const ernieOption = byId('ernieEngine');
    ernieOption.disabled = !data.ernie_ready;
    if (!data.ernie_ready) ernieOption.textContent = 'Baidu por partes · ERNIE (instalación pendiente)';
    else ernieOption.textContent = 'Baidu por partes · ERNIE AWQ 4 bits (experimental)';
    codexOption.disabled = !data.codex_cli_ready;
    codexOption.textContent = data.codex_cli_ready
      ? 'Codex CLI · cuenta ChatGPT conectada'
      : 'Codex CLI · inicia sesión para habilitar';
    const openaiOption = byId('openaiEngine');
    openaiOption.disabled = !data.openai_api_ready;
    openaiOption.textContent = data.openai_api_ready
      ? `ChatGPT API · ${data.openai_model}`
      : 'ChatGPT API · configura OPENAI_API_KEY';
    const previousModel = modelSelect.value;
    const availableModels = Array.isArray(data.openai_models) ? data.openai_models : [];
    modelSelect.replaceChildren(...availableModels.map((model) => {
      const option = document.createElement('option');
      option.value = model.id;
      option.textContent = model.label;
      return option;
    }));
    if (availableModels.some((model) => model.id === previousModel)) modelSelect.value = previousModel;
    else if (availableModels.some((model) => model.id === data.default_model)) modelSelect.value = data.default_model;
    const directedModel = byId('directedApiModel');
    const previousDirectedModel = directedModel.value;
    directedModel.replaceChildren(...availableModels.map((model) => new Option(model.label, model.id)));
    if (availableModels.some((model) => model.id === previousDirectedModel)) directedModel.value = previousDirectedModel;
    else if (availableModels.some((model) => model.id === modelSelect.value)) directedModel.value = modelSelect.value;
    else if (availableModels.some((model) => model.id === data.default_model)) directedModel.value = data.default_model;
    byId('directedApi').disabled = !data.openai_api_ready;
    byId('directedApiModel').disabled = !data.openai_api_ready;
    byId('directedApiHelp').textContent = data.openai_api_ready
      ? 'La imagen se enviará a OpenAI solo cuando selecciones este motor. El uso de API puede generar cargos según tu cuenta.'
      : 'Configura OPENAI_API_KEY en el entorno local para habilitar esta opción. La imagen se enviará a OpenAI solo si seleccionas este motor.';
    byId('directedApiSettings').hidden = !byId('directedApi').checked;
    refreshMode();
    byId('engineModelSettings').hidden = !['codex', 'openai'].includes(engineSelect.value);
    byId('modelHelp').textContent = data.openai_models?.length
      ? engineSelect.value === 'codex'
        ? 'Codex CLI usará exactamente este modelo de tu cuenta ChatGPT.'
        : 'La API usará este modelo con tu clave de OpenAI.'
      : 'No se pudo consultar el catálogo de modelos de Codex CLI.';
    updateEngineDisclosure();
    const selectedEngine = engineSelect.value;
    const localSelected = selectedEngine === 'auto';
    if (localSelected) {
      setSystemStatus('Estrategia local automática', 'ready');
      return;
    }
    const labels = { 'flat-inks': 'Trazado por tintas seleccionado', vtracer: 'VTracer local seleccionado', baidu: 'Baidu local seleccionado', qwen: 'Qwen4 local seleccionado', codex: 'Codex CLI conectado', openai: 'ChatGPT API configurada' };
    setSystemStatus(selectedEngine === 'color-mask' ? 'Extracción local seleccionada' :
        selectedEngine === 'imagegen' ? 'ImageGen seleccionado' :
        selectedEngine === 'baidu-direct' ? 'Baidu solo seleccionado' :
      labels[selectedEngine] || 'Baidu por partes seleccionado', 'ready');
  } catch (_) {
    setSystemStatus('No se pudo consultar el servidor local', 'error');
  }
}

function updateRecommendationCard() {
  if (!recommendation) return;
  const option = Array.from(engineSelect.options).find(({value}) => value === recommendation.engine);
  const keepOriginal = recommendation.engine === 'keep-original';
  const label = keepOriginal ? 'Conservar el original' : option?.textContent || recommendation.engine;
  const current = engineSelect.selectedOptions[0]?.textContent;
  const applied = engineSelect.value === recommendation.engine;
  byId('recommendationHeading').textContent = `Recomendación de ${recommendation.analyst || 'Qwen4'}`;
  byId('recommendationName').textContent = label;
  byId('recommendationSelection').textContent = keepOriginal
    ? 'Puedes usar el archivo original o elegir un motor para convertirlo.'
    : recommendation.accepted && applied
    ? 'Seleccionado para generar y para el primer intento de la comparación.'
    : `Motor seleccionado actualmente: ${current}`;
  byId('recommendationText').textContent = [recommendation.reason, recommendation.review].filter(Boolean).join(' ');
  const button = byId('applyRecommendation');
  button.disabled = isBusy || (recommendation.accepted && applied);
  button.textContent = keepOriginal ? 'Descargar original' : recommendation.accepted && applied ? 'Motor seleccionado' : `Seleccionar ${label.split(' · ')[0]}`;
}

engineSelect.addEventListener('change', () => {
  if (recommendation && engineSelect.value !== recommendation.engine) recommendation.accepted = false;
  checkHealth();
  updateEngineDisclosure();
  updateRecommendationCard();
});
byId('recommendationAnalyst').addEventListener('change', () => {
  const cloud = byId('recommendationAnalyst').value === 'recommend-sol';
  recommendButton.textContent = cloud ? 'Recomendar con Sol' : 'Recomendar motor';
  byId('analystHelp').textContent = cloud
    ? 'Al recomendar con Sol, la imagen se envía a OpenAI a través de tu sesión de Codex.'
    : 'Qwen4 analiza la referencia en este equipo.';
});
modelSelect.addEventListener('change', () => {
  if (Array.from(byId('directedApiModel').options).some(option => option.value === modelSelect.value)) {
    byId('directedApiModel').value = modelSelect.value;
  }
  updateEngineDisclosure();
});
byId('previewBackground').addEventListener('change', (event) => {
  const stage = byId('vectorStage');
  const background = event.target.value;
  stage.classList.toggle('checkerboard', background === 'grid');
  stage.dataset.background = background;
  stage.style.backgroundColor = background === 'original' ? stage.dataset.detectedColor : '';
});

dropzone.addEventListener('click', (event) => {
  if (event.target.closest('button')) return;
  fileInput.click();
});
dropzone.addEventListener('keydown', (event) => {
  if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); fileInput.click(); }
});
fileInput.addEventListener('change', () => chooseFile(fileInput.files?.[0]));
byId('removeFile').addEventListener('click', clearFile);
generateButton.addEventListener('click', startGeneration);
compareButton.addEventListener('click', startComparison);
function updateInitialEngines() {
  const choices = byId('engineChoices');
  const checked = new Set(Array.from(choices.querySelectorAll('input:checked'), input => input.value));
  const explicit = new Set(Array.from(choices.querySelectorAll('input[data-explicit]'), input => input.value));
  if (!choices.children.length) checked.add('decompose');
  choices.replaceChildren(...directedOptions({
    engines: DIRECTED_ROUTES, allowCloud: byId('directedCloud').checked,
    allowApi: byId('directedApi').checked && engineAvailability.openai_api_ready,
  }).map(([id, name]) => {
    const label = document.createElement('label');
    label.style.display = 'block';
    const input = document.createElement('input');
    input.type = 'checkbox';
    input.value = id;
    input.checked = checked.has(id);
    if (explicit.has(id)) input.dataset.explicit = 'true';
    label.append(input, ' ' + (id === 'openai' ? directedEngineLabel(id) : name) + (id === 'baidu-direct' ? ' (primera opción local)' : ''));
    return label;
  }));
  updateAllEngines();
}

function updateAllEngines() {
  const selected = new Set(Array.from(byId('engineChoices').querySelectorAll('input:checked'), el => el.value));
  byId('fitSettings').hidden = !selected.has('decompose') && !selected.has('font-fit');
  byId('splitSettings').hidden = !selected.has('decompose');
  const hideMasks = !byId('fitSettings').hidden && !selected.has('baidu-qwen');
  byId('maskOptions').hidden = hideMasks;
  byId('previewRegionsButton').hidden = hideMasks;
  byId('allEngines').checked = Array.from(byId('engineChoices').querySelectorAll('input')).filter(input => !/^(codex|openai|gemini|anthropic|provider:)/.test(input.value)).every(input => input.checked);
}
byId('engineChoices').addEventListener('change', event => {
  event.target.dataset.explicit = 'true';
  const automatic = byId('engineChoices').querySelector('input[value="decompose"]');
  if (event.target.checked && !automatic.dataset.explicit) automatic.checked = false;
  const defaultDirect = byId('engineChoices').querySelector('input[value="baidu-direct"]');
  if (['baidu-qwen','decompose','font-fit'].includes(event.target.value) && event.target.checked && !defaultDirect.dataset.explicit) {
    defaultDirect.checked = false;
  }
  updateAllEngines();
});
byId('allEngines').addEventListener('change', event => {
  for (const input of byId('engineChoices').querySelectorAll('input')) {
    if (event.target.checked && /^(codex|openai|gemini|anthropic|provider:)/.test(input.value)) continue;
    input.checked = event.target.checked;
    input.dataset.explicit = 'true';
  }
});
function refreshMode() {
  const mode = byId('mode').value;
  const local = mode === 'local' || engineAvailability.cloud_enabled === false;
  for (const key of ['directedCloud','directedApi']) {
    byId(key).parentElement.hidden = local || mode !== 'lab';
    if (mode !== 'lab') byId(key).checked = false;
  }
  byId('directedApiSettings').hidden = !byId('directedApi').checked;
  byId('providerReview').hidden = byId('judgeBatch').hidden || byId('mode').value === 'local' || !byId('providerJudge').options.length;
  byId('judgeSol').hidden = local || byId('judgeBatch').hidden || !engineAvailability.codex_cli_ready;
  byId('compareCloud').parentElement.hidden = local;
  if (local) {
    byId('compareCloud').checked = false;
    byId('recommendationAnalyst').value = 'recommend';
    if (['codex','openai','imagegen'].includes(engineSelect.value)) engineSelect.value = 'auto';
  }
  for (const key of ['codexEngine','openaiEngine','imagegenEngine','solAnalyst']) byId(key).hidden = local;
  byId('engineModelSettings').hidden = !['codex','openai'].includes(engineSelect.value);
  byId('recommendationAnalyst').dispatchEvent(new Event('change'));
  updateInitialEngines();
  updateEngineDisclosure();
}
byId('mode').addEventListener('change', () => {
  if (byId('mode').value === 'lab') byId('directedCloud').checked = true;
  refreshMode();
});
refreshMode();
byId('directedCloud').addEventListener('change', updateInitialEngines);
byId('directedApi').addEventListener('change', () => {
  byId('directedApiSettings').hidden = !byId('directedApi').checked;
  updateInitialEngines();
});
byId('directedApiModel').addEventListener('change', () => {
  if (byId('directedApiModel').value) modelSelect.value = byId('directedApiModel').value;
  updateInitialEngines();
});
byId('previewRegionsButton').addEventListener('click', previewRegions);
byId('segmentationIntent').addEventListener('input', () => {
  byId('regionPlanStatus').hidden = !currentRegionPlan();
});
byId('baiduExact').addEventListener('change', event => {
  if (Number(event.target.value) > 0) {
    const segmented = byId('engineChoices').querySelector('input[value="baidu-qwen"]');
    segmented.checked = true;
    segmented.dispatchEvent(new Event('change', {bubbles: true}));
  }
  byId('regionPlanStatus').hidden = !currentRegionPlan();
});
byId('allEngines').addEventListener('change', updateAllEngines);
byId('directButton').addEventListener('click', () => startDirected());
recommendButton.addEventListener('click', async () => {
  if (!file || isBusy) return;
  clearResult();
  recommendation = null;
  byId('recommendationPanel').hidden = true;
  setBusy(true);
  progressBlock.hidden = false;
  setOutputBadge('Analizando', 'running');
  const analyst = byId('recommendationAnalyst').value;
  byId('progressStage').textContent = analyst === 'recommend-sol' ? 'Preparando análisis con Sol' : 'Preparando análisis local';
  const form = new FormData();
  form.append('file', file, file.name);
  form.append('engine', analyst);
  form.append('allow_original', String(byId('allowOriginal').checked));
  form.append('rejected_engines', [...rejectedEngines].join(','));
  try {
    const job = await parseResponse(await postJob(form));
    activeJobId = job.id;
    await pollJob(job.id);
  } catch (error) {
    setBusy(false);
    setOutputBadge('Análisis no disponible', 'error');
    showError(error.message);
  }
});
byId('applyRecommendation').addEventListener('click', () => {
  if (!recommendation || isBusy) return;
  if (recommendation.engine === 'keep-original') {
    if (!file || !previewUrl) return;
    const download = document.createElement('a');
    download.href = previewUrl;
    download.download = file.name;
    download.click();
    return;
  }
  recommendation.accepted = true;
  engineSelect.value = recommendation.engine;
  engineSelect.dispatchEvent(new Event('change'));
});
byId('rejectRecommendation').addEventListener('click', () => {
  if (isBusy) return;
  const previous = recommendation?.previousEngine;
  const restore = recommendation?.accepted && engineSelect.value === recommendation.engine;
  recommendation = null;
  if (restore && Array.from(engineSelect.options).some((option) => option.value === previous && !option.disabled)) {
    engineSelect.value = previous;
    engineSelect.dispatchEvent(new Event('change'));
  }
  byId('recommendationPanel').hidden = true;
  byId('progressStage').textContent = 'Recomendación descartada';
  byId('progressCaption').textContent = 'Puedes elegir otro motor en el selector.';
  setOutputBadge('Esperando generación');
});
byId('rejectResult').addEventListener('click', () => {
  if (!shownEngine) return;
  if (isBusy || finishedDirected) return;
  rejectedEngines.add(shownEngine);
  if (feedbackKey) {
    try { localStorage.setItem(feedbackKey, JSON.stringify([...rejectedEngines])); } catch (_) {}
  }
  if (recommendation?.engine === shownEngine) {
    recommendation = null;
    byId('recommendationPanel').hidden = true;
  }
  startComparison();
});
pasteButton.addEventListener('click', pasteFromClipboard);
cancelButton.addEventListener('click', cancelGeneration);
['dragenter', 'dragover'].forEach((name) => dropzone.addEventListener(name, (event) => {
  event.preventDefault();
  if (!isBusy) dropzone.classList.add('is-over');
}));
['dragleave', 'drop'].forEach((name) => dropzone.addEventListener(name, (event) => {
  event.preventDefault();
  dropzone.classList.remove('is-over');
}));
dropzone.addEventListener('drop', (event) => chooseFile(event.dataTransfer?.files?.[0]));
window.addEventListener('beforeunload', () => { if (previewUrl) URL.revokeObjectURL(previewUrl); });

checkHealth();



async function reopenSavedResults() {
  const ids = new URLSearchParams(location.search).get('results')?.split(',') || [];
  if (!ids.length || ids.length > 12 || ids.some(id => !/^[a-f0-9]{32}$/.test(id))) return;
  try {
    const results = await Promise.all(ids.map(async id => parseResponse(await fetch('/api/jobs/' + id))));
    if (results.some(job => !job.result || job.status !== 'done')) throw new Error('Hay resultados que ya no están disponibles.');
    const original = await fetch('/api/jobs/' + ids[0] + '/source');
    if (!original.ok) throw new Error('La referencia original no está disponible.');
    const blob = await original.blob();
    await chooseFile(new File([blob], results[0].filename, {type: blob.type}));
    const run = {directed:true, phase:'generate', queue:[], candidates:[], attemptCount:results.length};
    byId('compareReferenceImage').src = previewUrl;
    byId('compareReference').hidden = false;
    byId('compareCandidateLabel').hidden = false;
    byId('compareLayout').classList.add('is-comparing');
    byId('compareReport').hidden = false;
    for (const job of results) {
      comparison = run;
      run.label = ['cloud-llm','openai'].includes(job.requested_engine)
        ? job.result.engine
        : directedEngineLabel(job.requested_engine) || job.result.engine;
      run.currentCard = createBatchCard(job.requested_engine, run.label);
      handleDirected(job);
    }
  } catch (error) {
    showError(error.message);
  }
}
void reopenSavedResults();
