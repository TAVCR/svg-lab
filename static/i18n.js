(() => {
  const en = {
    'Modo de generación': 'Generation mode',
    'Local · sin IA externa': 'Local · no external AI',
    'Híbrido · asistencia externa con permiso': 'Hybrid · external assistance with consent',
    'Experimental · comparar motores': 'Experimental · compare engines',
    'Activa el modo híbrido o experimental para usar IA externa.': 'Switch to hybrid or experimental mode to use external AI.',
    'Recordar motores locales al elegir un SVG y usarlos en los reintentos': 'Remember local engines when choosing an SVG and use them on retries',
    'Comparar con API externa': 'Compare via external API',
    'Comparar en local': 'Compare locally',
    'Revisión visual local': 'Local visual review',
    'Seleccionar todos los locales': 'Select all local engines',
    'Envío cancelado': 'Upload canceled',
    'Ver comparación ampliada': 'View enlarged comparison',
    'Selecciona uno o varios motores. Compara en local o autoriza la revisión de Sol en OpenAI.': 'Select one or more engines. Compare locally or authorize a review by Sol through OpenAI.',
    'Generación terminada. Pulsa «Comparar en local» para evaluar los SVG.': 'Generation complete. Choose “Compare locally” to evaluate the SVGs.',
    "Configurar motores de IA": "Set up AI engines",
    "Qwen local · instalar motor y modelo": "Local Qwen · install runtime and model",
    "Descarga llama.cpp para Windows. Coloca el ejecutable y sus bibliotecas en bin-q4, y los dos archivos GGUF y mmproj-F16.gguf en models/qwen4-35b-a3b. Configura QWEN_LLAMA_ROOT en Windows y reinicia SVG LAB.": "Download llama.cpp for Windows. Put the executable and its libraries in bin-q4, and both GGUF shards and mmproj-F16.gguf in models/qwen4-35b-a3b. Set QWEN_LLAMA_ROOT in Windows and restart SVG LAB.",
    "Descargar llama.cpp": "Download llama.cpp",
    "Codex CLI · conectar cuenta": "Codex CLI · connect account",
    "Instala Codex en Windows y ejecuta codex login en PowerShell. Inicia sesión con tu cuenta de ChatGPT si tu plan incluye Codex. Al elegir este motor, la imagen se envía al proveedor.": "Install Codex on Windows and run codex login in PowerShell. Sign in with your ChatGPT account if your plan includes Codex. Choosing this engine sends the image to the provider.",
    "Guía oficial de Codex CLI": "Official Codex CLI guide",
    "OpenAI API · generación opcional": "OpenAI API · optional generation",
    "Define OPENAI_API_KEY en el entorno donde se ejecuta SVG LAB y reinicia la app. Puedes seleccionar el modelo de generación arriba. El uso de la API puede generar cargos según tu cuenta de OpenAI.": "Set OPENAI_API_KEY in the environment where SVG LAB runs, then restart the app. Choose the generation model above. API use may incur charges on your OpenAI account.",
    "Administrar claves de API": "Manage API keys",
    "Incluir OpenAI API en las generaciones": "Include OpenAI API in generation runs",
    "Modelo para generar con API": "API generation model",
    "Configura OPENAI_API_KEY en el entorno local para habilitar esta opción. La imagen se enviará a OpenAI solo si seleccionas este motor.": "Set OPENAI_API_KEY in the local environment to enable this option. The image is sent to OpenAI only if you select this engine.",
    "La imagen se enviará a OpenAI solo cuando selecciones este motor. El uso de API puede generar cargos según tu cuenta.": "The image is sent to OpenAI only when you select this engine. API use may incur charges on your account.",
    "Comprobar conexión": "Check connection",
    "Comprobando…": "Checking…",
    "Codex conectado": "Codex connected",
    "Codex no disponible o sin sesión": "Codex unavailable or signed out",
    'Archivo oficial': 'Official file',
    'Buscar el logo antes de vectorizar': 'Find the logo before tracing',
    'Marca (opcional)': 'Brand (optional)',
    'Qwen identifica la marca en tu equipo si dejas el campo vacío. Solo el nombre se consulta en Wikidata. Después se recrea tu imagen localmente.': 'Leave blank for local identification by Qwen. Only the name is sent to Wikidata. Your image is then recreated locally.',
    'Buscar y recrear en local': 'Search and recreate locally',
    'Solo buscar': 'Search only',
    'Identificando la marca con Qwen local…': 'Identifying brand with local Qwen…',
    'Escribe la marca para buscarla.': 'Enter the brand to search.',
    'Buscando logos en Wikidata…': 'Searching Wikidata for logos…',
    'Posibles versiones en Wikimedia. Comprueba la variante y su procedencia.': 'Possible versions on Wikimedia. Check the variant and its source.',
    'Sin archivos coincidentes. Prueba otro nombre.': 'No matching files. Try another name.',
    'Fuente y licencia': 'Source and license',
    'Sitio oficial': 'Official website',
    'Búsqueda cancelada': 'Search canceled',
    'Búsqueda no disponible. Puedes vectorizar en local.': 'Search unavailable. You can still trace locally.',
    'Vectorización local': 'Local vectorization', 'Revisando el entorno': 'Checking system', 'SVG LAB, inicio': 'SVG LAB, home',
    'De imagen a vector,': 'From image to vector,', 'en tu equipo.': 'on your computer.',
    'Vectoriza una captura, ilustración, diagrama o logo. El modo local conserva la imagen en esta PC.': 'Vectorize a screenshot, illustration, diagram, or logo. Local mode keeps the image on this computer.',
    'Sin envío a la nube': 'No cloud upload', 'GPU local · WSL 2': 'Local GPU · WSL 2', 'Procesamiento local': 'Local processing',
    'Archivo': 'File', 'Elige una imagen': 'Choose an image', 'Seleccionar o arrastrar una imagen': 'Choose or drop an image',
    'Arrastra tu archivo aquí': 'Drop your file here', 'o': 'or', 'búscalo en el equipo': 'browse your computer',
    'También puedes pegar una imagen con Ctrl + V': 'You can also paste an image with Ctrl + V', 'Máximo 25 MB · una imagen por generación': 'Maximum 25 MB · one image per generation',
    'Pegar imagen del portapapeles': 'Paste image from clipboard', 'Vista previa de la imagen seleccionada': 'Preview of selected image', 'Quitar imagen': 'Remove image',
    'Motores para generar desde la imagen original': 'Engines to generate from the original image', 'Seleccionar todos': 'Select all',
    'Referencias adicionales (opcional)': 'Additional references (optional)', 'Usa un recorte de mayor resolución por región. La app busca dónde encaja y conserva el original si hay dudas. Hasta 6 imágenes, 50 MB en total.': 'Use a higher-resolution crop for a region. The app finds where it fits and preserves the original if uncertain. Up to 6 images, 50 MB total.',
    'Revisar texto leído antes de generar': 'Review detected text before generating', 'Consultarme antes de cada reintento': 'Ask me before each retry',
    'Umbral para formas (%)': 'Shape threshold (%)', 'Umbral para fuentes (%)': 'Font threshold (%)', 'Intentos por región': 'Attempts per region',
    'Regiones para Qwen4': 'Regions for Qwen4', 'Automático': 'Automatic', 'Región': 'Region', 'Instrucciones para Qwen sobre las máscaras': 'Instructions for Qwen about masks',
    'Previsualizar regiones': 'Preview regions', 'Generar SVG seleccionados': 'Generate selected SVGs', 'Cancelar': 'Cancel',
    'Selecciona uno o varios motores. Al terminar, pulsa «Comparar con Sol» para evaluar los SVG. La comparación envía la referencia y los candidatos a OpenAI.': 'Select one or more engines. When finished, choose “Compare with Sol” to evaluate the SVGs. Comparison sends the reference and candidates to OpenAI.',
    'Mostrar Sol y Astra por CLI': 'Show Sol and Astra via CLI', 'Opciones avanzadas y motores manuales': 'Advanced options and manual engines',
    'Motor de vectorización': 'Vectorization engine', 'Automático · fidelidad local': 'Automatic · local fidelity', 'Potrace · contornos por tinta': 'Potrace · ink contours', 'Trazado local por tintas': 'Local ink tracing', 'VTracer · alta fidelidad local': 'VTracer · high-fidelity local', 'Extracción por color · PNG local': 'Color extraction · local PNG', 'Baidu solo · pasada única': 'Baidu only · single pass', 'Baidu solo · separación por franjas': 'Baidu only · band separation', 'Baidu por partes · análisis con Qwen4': 'Baidu by parts · Qwen4 analysis', 'Baidu por partes · ERNIE AWQ 4 bits (experimental)': 'Baidu by parts · ERNIE AWQ 4-bit (experimental)', 'Qwen4 · local con llama.cpp': 'Qwen4 · local with llama.cpp', 'Codex CLI · cuenta conectada': 'Codex CLI · connected account', 'ChatGPT API · configurar clave': 'ChatGPT API · configure key', 'ImageGen · PNG transparente (requiere clave)': 'ImageGen · transparent PNG (API key required)',
    'En modo local la imagen no sale de esta PC. Codex o la API envían la imagen a OpenAI solo si eliges uno de esos motores.': 'In local mode, the image stays on this computer. Codex or the API sends it to OpenAI only when you choose one of those engines.',
    'Contraste para analizar la imagen': 'Image analysis contrast', 'Automático · recomendado': 'Automatic · recommended', 'Fondo de vista previa': 'Preview background', 'Cuadrícula': 'Checkerboard', 'Claro': 'Light', 'Oscuro': 'Dark', 'El SVG se descarga siempre con fondo transparente.': 'The SVG is always downloaded with a transparent background.',
    'Generar SVG': 'Generate SVG', 'Generar y comparar': 'Generate and compare', 'Recomendar con Sol': 'Get a recommendation from Sol', 'Analista para recomendar motor': 'Engine recommendation analyst', 'GPT‑6.2 Sol · vía Codex': 'GPT‑6.2 Sol · via Codex', 'Qwen4 · local': 'Qwen4 · local',
    'Considerar el archivo original si no necesito un SVG': 'Keep the original if an SVG is not needed', 'Al recomendar con Sol, la imagen se envía a OpenAI a través de tu sesión de Codex.': 'When Sol makes a recommendation, the image is sent to OpenAI through your Codex session.',
    'Permitir enviar la referencia a OpenAI si los motores locales no alcanzan el umbral': 'Allow sending the reference to OpenAI if local engines do not meet the threshold', 'ImageGen es el último intento y entrega PNG transparente.': 'ImageGen is the final option and returns a transparent PNG.',
    'Instrucciones adicionales para ImageGen': 'Additional ImageGen instructions', 'Cambios que quieres pedir': 'Changes to request', 'Opcional. Se envían cuando eliges ImageGen o cuando le toca el turno en la comparación. El exterior del PNG siempre es transparente.': 'Optional. Sent when you choose ImageGen or when it is evaluated in a comparison. The PNG background is always transparent.', 'Las letras se convierten en contornos vectoriales; no quedan como texto tipográfico editable.': 'Letters are converted to vector outlines; they will not remain editable text.',
    'Resultado': 'Result', 'Vista del resultado': 'Result preview', 'Esperando imagen': 'Waiting for image', 'Tu vector aparecerá aquí': 'Your vector will appear here', 'Referencia original': 'Original reference', 'SVG generado': 'Generated SVG',
    'Revisar regiones de Qwen4': 'Review Qwen4 regions', 'Herramienta': 'Tool', 'Editar puntos y mover': 'Edit points and move', 'Desplazar lienzo': 'Pan canvas', 'Rectángulo': 'Rectangle', 'Elipse': 'Ellipse', 'Polígono': 'Polygon', 'Corte recto': 'Straight cut', 'Cerrar polígono': 'Close polygon', 'Deshacer': 'Undo', 'Rehacer': 'Redo', 'Convertir en polígono': 'Convert to polygon', 'Eliminar región': 'Delete region', 'Añadir región': 'Add region', 'Imagen original': 'Original image', 'Vértice': 'Vertex', 'Añadir vértice': 'Add vertex', 'Quitar vértice': 'Remove vertex', 'Margen': 'Margin', 'Ceñir a la tinta': 'Snap to ink', 'Guardar regiones': 'Save regions', 'Omitir Baidu por partes': 'Skip Baidu by parts', 'Cerrar sin guardar': 'Close without saving', '¿Qué regiones quieres corregir?': 'Which regions do you want to fix?', 'Marca las regiones que salieron mal. Las demás se conservan en el SVG ensamblado.': 'Select the regions that need fixing. The others will be preserved in the assembled SVG.', 'Regenerar secciones seleccionadas': 'Regenerate selected regions', 'Editar máscaras seleccionadas': 'Edit selected masks', 'Volver al logo completo': 'Back to full image', 'Motor predeterminado para nuevas regiones': 'Default engine for new regions', 'Baidu local': 'Baidu local', 'Potrace local': 'Potrace local', 'VTracer local': 'VTracer local', 'Cerrar y ver comparación': 'Close and view comparison',
    'Baidu genera primero en tu equipo. Si la similitud supera el 95 %, Sol revisa la referencia y el SVG en OpenAI. Cada intento adicional requiere tu aprobación.': 'Baidu generates locally first. If similarity exceeds 95%, Sol reviews the reference and SVG through OpenAI. Each additional attempt requires your approval.',
    'Motor recomendado': 'Recommended engine', 'Seleccionar motor recomendado': 'Select recommended engine', 'Descartar': 'Dismiss', 'Modelo de OpenAI': 'OpenAI model', 'La lista se obtiene del catálogo habilitado en Codex CLI.': 'The list comes from the catalog enabled in Codex CLI.', 'Color que quieres conservar': 'Color to keep', 'El resto se vuelve transparente. Para un símbolo blanco sobre naranja, conserva el blanco.': 'Everything else becomes transparent. For a white symbol on orange, keep white.', 'Fondo oscuro': 'Dark background', 'Fondo claro': 'Light background', 'Blanco': 'White', 'Gris': 'Gray', 'Negro': 'Black', 'Fondo detectado': 'Detected background',
    'Preparando': 'Preparing', 'El modelo está trabajando localmente.': 'The model is working locally.', 'Avance de generación SVG': 'SVG generation progress', 'Regenerar por secciones': 'Regenerate regions', 'Comparar con Sol': 'Compare with Sol', 'Vistas previas por motor': 'Engine previews', 'Comparación de motores': 'Engine comparison', 'Elementos detectados': 'Detected elements', 'Descargar SVG trazado': 'Download traced SVG', 'PNG de 3840 px': '3840 px PNG', 'Los detalles finos pueden necesitar un pequeño ajuste en Affinity.': 'Fine details may need a small adjustment in Affinity.', 'Modelo disponible sin conexión': 'Model available offline', 'Entrada global hasta 2048 × 2048': 'Maximum input size: 2048 × 2048', 'Confirmar texto': 'Confirm text', 'Conservar el mejor intento': 'Keep the best attempt',
    'Procesamiento local por etapas': 'Local, step-by-step processing', 'SVG LAB': 'SVG LAB', 'Extracción local por color': 'Local color extraction', 'Aísla el color del símbolo para conservar sus formas originales.': 'Isolate the symbol color to preserve its original shapes.', 'La imagen se envía a OpenAI': 'Image sent to OpenAI', 'Recrea o ajusta la imagen y descarga un PNG transparente.': 'Recreate or adjust the image and download a transparent PNG.', 'Usa las instrucciones adicionales para pedir cambios en la imagen.': 'Use additional instructions to request image changes.', 'Baidu + ERNIE': 'Baidu + ERNIE', 'Reconstruye el logo por partes con modelos locales.': 'Rebuild the logo in parts with local models.', 'ERNIE analiza la imagen y Unlimited-SVG dibuja las regiones.': 'ERNIE analyzes the image and Unlimited-SVG draws the regions.', 'Baidu + Qwen4': 'Baidu + Qwen4', 'Qwen4 selecciona las partes y Baidu dibuja cada una. Puede tardar varios minutos.': 'Qwen4 selects the regions and Baidu draws each one. This may take several minutes.', 'Baidu Unlimited-SVG': 'Baidu Unlimited-SVG', 'Convierte un logo o gráfico a SVG en este equipo.': 'Convert a logo or graphic to SVG on this computer.', 'Traza colores, curvas y detalles finos de la imagen.': 'Trace colors, curves, and fine image details.', 'Procesa la imagen completa en una sola pasada con Unlimited-SVG.': 'Process the full image in one pass with Unlimited-SVG.', 'Analiza el diseño y procesa el lema por separado cuando detecta dos franjas claras.': 'Analyze the design and process the tagline separately when two clear bands are detected.', 'Qwen4 · llama.cpp': 'Qwen4 · llama.cpp', 'Reconstruye un logo o gráfico con Qwen4 en este equipo.': 'Rebuild a logo or graphic with Qwen4 on this computer.', 'Qwen4 se carga al generar. Si cancelas, la GPU se libera cuando termina la llamada local.': 'Qwen4 loads when generation starts. If you cancel, the GPU is released when the local call ends.', 'Sube una imagen y obtén un SVG estructurado con el modelo de OpenAI seleccionado.': 'Upload an image and get a structured SVG using the selected OpenAI model.', 'Procesa la imagen completa con la ruta local seleccionada.': 'Process the full image with the selected local route.',
    'Texto pequeño detectado. Prueba Tipografía local con el texto exacto, Potrace o elige un modelo CLI/API y activa «Texto pequeño · identificar fuente».': 'Small text detected. Try Local typography with the exact text, Potrace, or choose a CLI/API model and enable “Small text · identify font”.', 'Texto pequeño: elige Tipografía local, escribe exactamente lo que dice la imagen y pulsa «Regenerar solo esta sección». Para formas o ilustraciones, usa Unlimited-SVG. Potrace funciona mejor con tintas planas.': 'Small text: choose Local typography, enter the exact text from the image, and select “Regenerate this region”. For shapes or illustrations, use Unlimited-SVG. Potrace works best with flat colors.', 'Ajusta solo la máscara de la región ': 'Adjust only the mask for region ', 'Instrucciones de la región: ': 'Region instructions: ', 'Texto pequeño · identificar fuente': 'Small text · identify font', 'Ajusta las máscaras seleccionadas. Las regiones verdes están protegidas.': 'Adjust the selected masks. Green regions are protected.', 'Añade o modifica una máscara para previsualizar la regeneración.': 'Add or edit a mask to preview regeneration.', 'Marca los vértices y toca el primer punto para cerrar la máscara.': 'Mark the vertices and click the first point to close the mask.', 'Selecciona una región y arrastra una línea que la atraviese.': 'Select a region and drag a line through it.', 'Has alcanzado el máximo de 48 regiones. Puedes ajustar o eliminar una existente.': 'You have reached the limit of 48 regions. Adjust or remove an existing one.', 'No hay tinta cerca de la región seleccionada.': 'No ink found near the selected region.', 'ceñida al contenido visible.': 'fit to visible content.',
    'La generación terminó con un error.': 'Generation ended with an error.', 'Se interrumpió la conexión durante la dirección de Sol.': 'The connection was interrupted while Sol was directing the process.', 'Se interrumpió la conexión. Se conservan los intentos disponibles.': 'The connection was interrupted. Available attempts have been kept.', 'Sol no está disponible en la sesión de Codex. Puedes elegir Qwen4 para analizar en local.': 'Sol is unavailable in the Codex session. You can choose Qwen4 for local analysis.', 'Codex CLI · inicia sesión para habilitar': 'Codex CLI · sign in to enable', 'Codex CLI usará exactamente este modelo de tu cuenta ChatGPT.': 'Codex CLI will use this exact model from your ChatGPT account.', 'La API usará este modelo con tu clave de OpenAI.': 'The API will use this model with your OpenAI key.', 'No se pudo consultar el catálogo de modelos de Codex CLI.': 'Could not retrieve the Codex CLI model catalog.', 'Estrategia local automática': 'Automatic local strategy', 'Extracción local seleccionada': 'Local extraction selected', 'Preparando análisis con Sol': 'Preparing analysis with Sol', 'Preparando análisis local': 'Preparing local analysis', 'Hay resultados que ya no están disponibles.': 'Some results are no longer available.', 'La referencia original no está disponible.': 'The original reference is unavailable.', 'El analista todavía está revisando la imagen.': 'The analyst is still reviewing the image.', 'La salida del modelo no fue utilizable; el trazado local está vectorizando la imagen como respaldo.': 'The model output was unusable; local tracing is vectorizing the image as a fallback.', 'La IA está analizando la imagen; esta etapa no comunica un porcentaje interno.': 'The AI is analyzing the image; this stage does not report internal progress.', 'Todavía no hay un SVG. Pulsa «Vectorizar con Sol» para generar y revisar, o «Generar SVG» para usar el motor recomendado.': 'There is no SVG yet. Select “Vectorize with Sol” to generate and review, or “Generate SVG” to use the recommended engine.',
    'El número actual difiere del solicitado.': 'The current count differs from the requested count.', 'Hay contenido visible fuera de las regiones.': 'Some visible content lies outside the regions.', 'Todavía no hay cambios en las máscaras.': 'There are no mask changes yet.', 'Previsualización cancelada.': 'Preview canceled.', 'Previsualización cerrada.': 'Preview closed.', 'Regiones guardadas. Baidu por partes usará estos recortes al generar.': 'Regions saved. Baidu by parts will use these crops when generating.', 'Qwen4 está proponiendo regiones': 'Qwen4 is proposing regions', 'Comparación terminada': 'Comparison complete', 'Análisis del motor completado': 'Engine analysis complete', 'Conexión interrumpida': 'Connection interrupted', 'Recomendación lista': 'Recommendation ready', 'Requiere revisión': 'Review required', 'Sin resultado disponible': 'No result available', 'Generando…': 'Generating…', 'En espera': 'Waiting', 'Sin SVG válido': 'No valid SVG', 'Falló': 'Failed', 'Falló la prueba': 'Test failed', 'Aplicar al SVG completo': 'Apply to full SVG', 'Descartar prueba': 'Discard test', 'Volver a regenerar una sección': 'Regenerate a region', 'Regenerar solo esta sección': 'Regenerate this region', 'Editar máscara': 'Edit mask', 'Regenerar con esta máscara': 'Regenerate with this mask', 'Volver a la revisión': 'Back to review', 'Descargar SVG ensamblado': 'Download assembled SVG', 'Descargar SVG original del motor': 'Download engine SVG', 'Descargar vista PNG': 'Download PNG preview', 'Elegir este SVG': 'Choose this SVG', 'Descartar resultado y probar otro motor': 'Discard result and try another engine', 'Conservar el original': 'Keep the original', 'Descargar original': 'Download original', 'Descargar SVG ↓': 'Download SVG ↓', 'Descargar PNG ↓': 'Download PNG ↓', 'Similitud automática de píxeles · ': 'Automatic pixel similarity · ', 'Resultados que ya no están disponibles.': 'Some results are no longer available.',
    'Revisando el detalle': 'Reviewing details', 'Analizando la imagen': 'Analyzing image', 'Subiendo imagen': 'Uploading image', 'Preparando la generación local.': 'Preparing local generation.', 'La generación se detuvo y liberó el proceso de GPU.': 'Generation stopped and the GPU process was released.', 'No se pudo iniciar la generación.': 'Could not start generation.', 'No se pudo completar la revisión.': 'Could not complete the review.', 'Evaluación no disponible': 'Evaluation unavailable', 'No se pudieron cargar las imágenes para localizar las diferencias.': 'Could not load images to locate differences.', 'Los dos renders de comparación coinciden píxel por píxel.': 'The two comparison renders match pixel for pixel.', 'Aún no hay un SVG para descargar.': 'There is no SVG to download yet.', 'Generación terminada. Pulsa «Comparar con Sol» para evaluar los SVG.': 'Generation complete. Choose “Compare with Sol” to evaluate the SVGs.', 'Sol no pudo elegir un SVG válido.': 'Sol could not select a valid SVG.', 'Sol está evaluando ': 'Sol is evaluating ', 'Sol · ': 'Sol · ', 'Tu elección · ': 'Your choice · ', 'Resultado seleccionado · ': 'Selected result · ', 'Generación terminada': 'Generation complete', 'Análisis no completado': 'Analysis incomplete', 'Análisis no disponible': 'Analysis unavailable', 'Recomendación descartada': 'Recommendation dismissed', 'Esperando generación': 'Waiting for generation', 'Puedes continuar desde los controles de generación.': 'You can continue using the generation controls.', 'Revisa la configuración': 'Check the configuration', 'Revisa la GPU local': 'Check the local GPU', 'No se pudo recomendar un motor': 'Could not recommend an engine', 'Texto pequeño · identificar fuente': 'Small text · identify font', 'Texto exacto que debe aparecer en esta región': 'Exact text that should appear in this region', 'Instrucciones de la región': 'Region instructions', 'Tipografía local · ajustar fuente': 'Local typography · adjust font', 'Tipografía local': 'Local typography', 'Tipografía local · una línea de texto': 'Local typography · one line of text', 'Prueba de regiones pendiente de aplicar': 'Region test pending application', 'Regenerar por secciones': 'Regenerate by region', 'Seleccionado para generar y para el primer intento de la comparación.': 'Selected for generation and the first comparison attempt.',
    'Baidu · imagen completa': 'Baidu · full image', 'Baidu · imagen completa (primera opción local)': 'Baidu · full image (first local option)', 'Baidu por partes · segmentación local con Qwen4': 'Baidu by parts · local segmentation with Qwen4', 'Descomposición local · ruta automática con Qwen': 'Local decomposition · automatic Qwen route', 'Potrace local': 'Potrace local', 'VTracer local': 'VTracer local', 'Qwen4 local (evaluación)': 'Qwen4 local (evaluation)', 'Sol por Codex CLI': 'Sol via Codex CLI', 'Astra por Codex CLI': 'Astra via Codex CLI',
    'Qwen no pudo completar el análisis; se usó segmentación geométrica local.': 'Qwen could not complete the analysis; local geometric segmentation was used.',
    'Qwen analiza el logo completo y agrupa elementos separados. La app traza los rótulos personalizados, busca fuentes locales para texto regular y procesa las ilustraciones a color. Para una sola línea usa Tipografía local y confirma el texto detectado. Ambos trabajan directamente con la imagen.': 'Qwen analyzes the full logo and groups separated elements. The app traces custom lettering, searches local fonts for regular text, and processes color illustrations. For a single line, use Local typography and confirm the detected text. Both work directly from the image.',
    'Ej. Crea una máscara por cada letra del texto pequeño. Mantén el rótulo grande en una sola región.': 'e.g. Create one mask for each small text character. Keep the large wordmark in a single region.', 'Ejemplo: cambia el naranja por azul marino y deja el exterior transparente.': 'Example: change orange to navy and keep the outside transparent.',
    'Tu vector aparecerá aquí': 'Your vector will appear here', 'El modelo está trabajando localmente.': 'The model is working locally.', 'Avance de generación SVG': 'SVG generation progress', 'Vistas previas por motor': 'Engine previews', 'Comparación de motores': 'Engine comparison', 'Elementos detectados': 'Detected elements', 'Descargar SVG trazado': 'Download traced SVG', 'PNG de 3840 px': '3840 px PNG', 'Los detalles finos pueden necesitar un pequeño ajuste en Affinity.': 'Fine details may need a small adjustment in Affinity.', 'Modelo disponible sin conexión': 'Model available offline', 'Entrada global hasta 2048 × 2048': 'Maximum input size: 2048 × 2048', 'Confirmar texto': 'Confirm text', 'Conservar el mejor intento': 'Keep the best attempt', 'Preparando': 'Preparing', 'Regenerar por secciones': 'Regenerate regions', 'Descartar resultado y probar otro motor': 'Discard result and try another engine',
    'Marca los vértices y toca el primer punto para cerrar la máscara.': 'Mark the vertices and click the first point to close the mask.', 'Selecciona una región y arrastra una línea que la atraviese.': 'Select a region and drag a line through it.', 'Has alcanzado el máximo de 48 regiones. Puedes ajustar o eliminar una existente.': 'You have reached the limit of 48 regions. Adjust or remove an existing one.', 'No hay tinta cerca de la región seleccionada.': 'No ink found near the selected region.', 'Arrastra para mover o ajustar. Haz clic en el borde de un polígono para añadir un punto.': 'Drag to move or resize. Click a polygon edge to add a point.', 'Arrastra desde una esquina hasta la opuesta.': 'Drag from one corner to the opposite corner.', 'Arrastra para definir el contorno de la elipse.': 'Drag to define the ellipse outline.', 'El margen es el aire blanco alrededor del recorte que verá el modelo.': 'Margin is the white padding around the crop shown to the model.', 'Las flechas mueven el vértice; Mayús acelera. Supr elimina la región seleccionada.': 'Arrow keys move the vertex; Shift moves it faster. Delete removes the selected region.', 'Baidu genera primero en tu equipo. Si la similitud supera el 95 %, Sol revisa la referencia y el SVG en OpenAI. Cada intento adicional requiere tu aprobación.': 'Baidu generates locally first. If similarity exceeds 95%, Sol reviews the reference and SVG through OpenAI. Each additional attempt requires your approval.', 'Codex CLI · cuenta ChatGPT conectada': 'Codex CLI · ChatGPT account connected', 'ChatGPT API · configura OPENAI_API_KEY': 'ChatGPT API · set OPENAI_API_KEY', 'Prueba primero el trazado local y verifica la similitud. Usa Baidu cuando haga falta.': 'Try local tracing first and check similarity. Use Baidu when needed.', 'En imágenes transparentes ayuda a conservar letras y formas claras.': 'For transparent images, this helps preserve clear text and shapes.', 'ImageGen requiere una clave de OpenAI para habilitarse.': 'ImageGen requires an OpenAI API key.', 'SVG LAB · Vectorización local': 'SVG LAB · Local vectorization', 'Convierte imágenes en SVG localmente con Unlimited-SVG.': 'Convert images to SVG locally with Unlimited-SVG.'
  };

  const originals = new WeakMap();
  let language = localStorage.getItem('svg-lab-language') || 'es';
  let translating = false;
  const translateValue = (value) => {
    if (language !== 'en') return value;
    const trimmed = value.trim();
    if (en[trimmed]) return value.replace(trimmed, en[trimmed]);
    let result = value;
    for (const [source, target] of Object.entries(en)) {
      if (source.length > 12 && result.includes(source)) result = result.replaceAll(source, target);
    }
    result = result.replace(/^(\d+) regiones editables/, '$1 editable regions')
      .replace(/^(\d+) para regenerar · (\d+) para conservar$/, '$1 to regenerate · $2 to keep')
      .replace(/^(\d+) regiones editables · (\d+) aprobadas y bloqueadas/, '$1 editable regions · $2 approved and locked')
      .replace(/^(\d+) regiones editables de (\d+) solicitadas/, '$1 editable regions of $2 requested')
      .replace(/^Región (\d+) · /, 'Region $1 · ')
      .replace(/^Intento (\d+) de (\d+)/, 'Attempt $1 of $2')
      .replace(/^Intento (\d+)/, 'Attempt $1')
      .replace(/^Parte (\d+) · /, 'Part $1 · ')
      .replace(/^Error (\d+)/, 'Error $1')
      .replace(/^(\d+) regiones$/, '$1 regions')
      .replace(/^(\d+) región$/, '$1 region');
    return result;
  };
  const translateNode = (node) => {
    if (node.nodeType === Node.TEXT_NODE) {
      if (!originals.has(node)) originals.set(node, node.nodeValue);
      const original = originals.get(node);
      const next = translateValue(original);
      if (node.nodeValue !== next) node.nodeValue = next;
      return;
    }
    if (node.nodeType !== Node.ELEMENT_NODE) return;
    if (node.matches('script,style,textarea')) {
      for (const attr of ['placeholder', 'aria-label', 'title']) if (node.hasAttribute(attr)) translateAttribute(node, attr);
      return;
    }
    for (const attr of ['placeholder', 'aria-label', 'title', 'content']) if (node.hasAttribute(attr)) translateAttribute(node, attr);
    for (const child of node.childNodes) translateNode(child);
  };
  const attributeOriginals = new WeakMap();
  const translateAttribute = (node, name) => {
    let values = attributeOriginals.get(node);
    if (!values) { values = new Map(); attributeOriginals.set(node, values); }
    if (!values.has(name)) values.set(name, node.getAttribute(name));
    const original = values.get(name);
    const next = translateValue(original);
    if (node.getAttribute(name) !== next) node.setAttribute(name, next);
  };
  const applyLanguage = (nextLanguage) => {
    language = nextLanguage === 'en' ? 'en' : 'es';
    localStorage.setItem('svg-lab-language', language);
    document.documentElement.lang = language;
    translating = true;
    translateNode(document.documentElement);
    for (const button of document.querySelectorAll('[data-language]')) {
      button.setAttribute('aria-pressed', String(button.dataset.language === language));
    }
    translating = false;
  };
  const observer = new MutationObserver((records) => {
    if (translating) return;
    translating = true;
    for (const record of records) {
      if (record.type === 'characterData') translateNode(record.target);
      else for (const node of record.addedNodes) translateNode(node);
      if (record.type === 'attributes') translateNode(record.target);
    }
    translating = false;
  });
  observer.observe(document.documentElement, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['placeholder', 'aria-label', 'title', 'content'] });
  window.svgLabI18n = { get language() { return language; }, t: (value) => translateValue(value), setLanguage: applyLanguage };
  document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('[data-language]').forEach((button) => button.addEventListener('click', () => applyLanguage(button.dataset.language)));
    applyLanguage(language);
  }, { once: true });
})();
