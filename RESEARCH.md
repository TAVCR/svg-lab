# RESEARCH — decisiones de diseño de SVG LAB

Este documento registra por qué SVG LAB está construido como está, qué
alternativas se descartaron y con qué evidencia se tomaron las decisiones.
Toda cifra citada proviene de [EVALUACION.md](EVALUACION.md), donde lo medido
y lo estimado están marcados explícitamente.

## 1. Stack de modelos: por qué este y no otro

### 1.1 Vectorización: Baidu Unlimited-SVG (MIT)

- Es un modelo de visión-lenguaje especializado en generar SVG directamente
  (image-text-to-text), lo que produce contornos vectoriales en lugar de
  trazar rásteres.
- Corre localmente en una GPU NVIDIA con al menos 8 GB de VRAM libres; la
  aplicación comprueba ese umbral antes de cargar el modelo
  (`MIN_FREE_VRAM_MB = 8192`).
- Licencia MIT verificada en el repositorio oficial de Hugging Face.
- Enlaces: [huggingface.co/baidu/Unlimited-SVG](https://huggingface.co/baidu/Unlimited-SVG)

### 1.2 Planificación semántica: Qwen4-35B-A3B (Apache-2.0)

- Un modelo de visión grande actúa como "director": propone de dónde deben ir
  las regiones semánticas (glifos, bloques, trazos) antes de vectorizar.
- Se ejecuta en GGUF mediante llama.cpp en el lado de Windows, lo que permite
  usar una GPU distinta de la que carga Unlimited-SVG y evitar dependencias
  de Python adicionales en el pipeline de planificación.
- Licencia Apache-2.0 verificada en la ficha oficial de Hugging Face.
- Enlaces: [huggingface.co/Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B),
  [github.com/ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp)

### 1.3 Refinamiento: OpenCV híbrido (Apache-2.0)

- La propuesta del modelo de visión no es lo bastante precisa como para
  vectorizar a ciegas. `hybrid_masks.py` refina cada región propuesta con
  componentes conectados, dilatación/eroción (0–2), `approxPolyDP` y
  asignación de propiedad por intersección de tinta.
- Una guarda de calidad conserva la versión anterior si la corrección empeora
  la cobertura o el solapamiento: el pipeline nunca empeora para parecer mejor.
- Coste medido: 3–39 ms por imagen, en CPU, sin GPU.
- Evidencia (benchmark congelado de 5 casos, sin inferencia): el híbrido mejora
  IoU y contornos en 3 de 5 casos y elimina solapamientos en todos.

### 1.4 Por qué no SAM 2

- SAM 2 añadiría una dependencia pesada (modelo de segmentación adicional,
  pesos grandes, más VRAM) sin una mejora demostrada frente al pipeline
  Qwen4 + OpenCV actual.
- Criterio del proyecto: solo se aceptan modelos con mejora objetiva y
  reproducible. SAM 2 queda en el roadmap como opción que solo se evaluará si
  alguien demuestra una ventaja medible en este pipeline concreto.

### 1.5 ERNIE-VL (opcional)

- Modelo de visión secundario opcional servido por vLLM local, configurable
  mediante `SVG_LAB_ERNIE_SERVER` y `SVG_LAB_ERNIE_WEIGHTS`.
- La licencia de los pesos AWQ concretos en uso está **pendiente de
  verificación**; ver [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

### 1.6 Respaldo determinista: Potrace y vtracer

- **Potrace** (GPL-2+, verificado localmente en `tools/potrace/COPYRIGHT`)
  vectoriza regiones de tinta plana (≤4 tintas planas) con resultados limpios.
  En el histórico medido, las regiones con Potrace alcanzaron la mayor
  similitud media (97/100, n=2).
- **vtracer** (MIT, verificado en GitHub) respalda los casos donde el modelo
  devuelve un SVG vacío o inválido. En imágenes con textura puede generar
  miles de formas; es un intercambio deliberado entre detalle y tamaño.
- El sugeridor `_flat_ink_hint` analiza el recorte de cada región (paleta de
  tintas planas, ≥82% de píxeles explicados) y propone Potrace o Unlimited-SVG
  por región; el usuario puede cambiar la sugerencia.

## 2. Flujo de aprobación iterativo por región

Decisión de diseño central: la descomposición segmentada con aprobación humana
iterativa, en lugar de "un clic, un SVG".

- El usuario ve cada región propuesta con su vista previa y su similitud, y
  decide cuáles regenerar y con qué motor.
- Un fallo en una región no cancela el trabajo entero: las regiones fallidas se
  marcan (`failed_regions`) y el resto se ensambla igualmente.
- El editor manual (`static/regions.js`) permite corregir vértices, márgenes y
  recortes sin volver a inferencia.
- Justificación: en el histórico medido (n=8), regiones aprobadas + Potrace
  (similitud media 97) superaron a la imagen completa (83). La muestra es
  pequeña y las conclusiones son indicativas, pero apoyan la hipótesis.

## 3. Fidelidad antes que simplificación

- El objetivo es reproducir la imagen original lo más fielmente posible, no
  "embellecerla". Por eso las salidas usan contornos vectoriales (el texto se
  convierte en contornos, no en texto tipográfico vivo) y el respaldo vtracer
  acepta archivos grandes a cambio de conservar detalle.
- La similitud visual (0–100, comparación píxel a píxel contra el original) es
  la métrica de entregable; las métricas de máscara (IoU, F1 de contornos) son
  métricas de proceso.

## 4. Métricas elegidas y por qué

| Métrica | Qué mide | Por qué |
|---|---|---|
| IoU | Intersección sobre unión región propuesta ↔ referencia | Precisión geométrica contra referencia manual |
| boundary_f1 | F1 de contornos con dilatación/eroción 3×3 | Calidad de borde, crítica en glifos |
| coverage | % de tinta visible cubierta | Detecta regiones que pierden partes del logo |
| overlap | % de tinta cubierta por más de una región | Detecta duplicados que ensucian el SVG |
| similitud visual 0–100 | Píxel a píxel contra el original | Métrica de producto, independiente del motor |

La guarda de calidad optimiza tinta (coverage/overlap), no la coincidencia con
la referencia del diseñador. Limitación conocida y documentada: en el caso
Selenios el IoU contra la referencia manual bajó ligeramente (0.783 → 0.749)
porque el híbrido produjo un corte distinto al del diseñador, mejorando a la
vez cobertura y solapamiento.

## 5. Estado de la evidencia

- **Medido**: benchmark de máscaras (5 casos congelados), regresión de máscaras
  (2 casos sintéticos, 2/2 OK), histórico de 8 trabajos reales con manifiesto,
  tiempos de OpenCV `refine`, prueba en vivo de la tubería completa (job
  `1ed73192d2be4e5189bed5b5112e46f6`).
- **Estimado (marcado como tal)**: tiempos de carga de Qwen4 (~2–4 min la
  primera vez del día), conclusiones de motor en el histórico (n=8, muestra
  pequeña).
- **Pendiente**: comparación controlada vectorización completa vs. segmentada a
  mayor escala; tabla de recursos más completa.

## 6. Enlaces oficiales

- Unlimited-SVG (Baidu): https://huggingface.co/baidu/Unlimited-SVG
- Qwen4-35B-A3B: https://huggingface.co/Qwen/Qwen4-35B-A3B
- ERNIE (Baidu, familia ERNIE 4.5): https://github.com/PaddlePaddle/ERNIE
- Potrace: https://potrace.sourceforge.net/ (copiado local en `tools/potrace/`, GPL-2+)
- vtracer: https://github.com/visioncortex/vtracer (MIT)
- llama.cpp: https://github.com/ggml-org/llama.cpp (MIT)
- OpenCV: https://github.com/opencv/opencv (Apache-2.0)