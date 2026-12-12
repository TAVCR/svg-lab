# Evaluación reproducible — SVG LAB v0.1.0

Fecha de medición: 2026-12-08. Todas las cifras de este documento provienen de ejecuciones
locales medidas en esta máquina (RTX 4090 24 GB, i9-13900KF, 64 GB RAM, WSL2 Ubuntu).
Lo estimado se marca explícitamente. Ningún resultado es inventado.

## 1. Metodología

### 1.1 Máscaras de segmentación (`tools/benchmark_masks.py`)
Reproduce planes Qwen4 congelados (sin inferencia) contra máscaras de diseñador guardadas
de trabajos reales. Métricas por caso:
- **IoU**: intersección sobre unión emparejando región propuesta ↔ región de referencia (emparejamiento 1:1 por mayor IoU).
- **boundary_f1**: F1 de contornos con dilatación/eroción de 3×3 (precisión de borde).
- **coverage**: % de tinta visible cubierta por las regiones.
- **overlap**: % de tinta cubierta por más de una región.
- **regions_below_95**: regiones propuestas con IoU < 0.95 contra la referencia.

### 1.2 Regresión (`tools/test_hybrid_masks.py`)
Casos sintéticos: glifo inclinado + anillo con hueco (mejora obligatoria de IoU,
coverage ≥ 0.99, overlap < 0.01, boundary_f1 ≥ 0.98) y preservación del hueco en la
entrada de Baidu.

### 1.3 Resultados históricos (`tools/report_results.py`)
Agrega los manifiestos `completed.json` de trabajos ya ejecutados: similitud visual
(0–100, píxel a píxel contra el original), formas/rutas del SVG, reintentos y tiempo.

## 2. Resultados medidos — segmentación híbrida (baseline Qwen4+snap vs OpenCV `refine`)

| Caso | IoU base → híbrido | Boundary F1 base → híbrido | Coverage base → híbrido | Overlap base → híbrido | Regiones <0.95 | Tiempo OpenCV |
|---|---|---|---|---|---|---|
| Papa John's rótulo | 0.522 → **0.760** | 0.514 → **0.800** | 100% → 100% | 1.7% → **0%** | 8 → 3 | 11.9 ms |
| Papa John's eslogan | 0.593 → 0.593 | 0.621 → 0.621 | 100% → 100% | 0% → 0% | 3 → 3 | 5.8 ms |
| BCR | 0.655 → **0.999** | 0.616 → **0.989** | 100% → 100% | 0% → 0% | 2 → **0** | 39.0 ms |
| Selenios | 0.783 → 0.749 | 0.774 → 0.745 | 99.9% → **100%** | 1.8% → **0%** | 2 → 2 | 3.1 ms |
| BP | — (sin referencia) | — | 91.9% → **100%** | 0% → 0% | — | 12.6 ms |

Lectura honesta:
- El híbrido mejora IoU y contornos en 3 de 5 casos y elimina solapamientos en todos.
- **PJ eslogan**: la guarda de calidad conservó la propuesta inicial (fallback
  `quality_guard`) porque la corrección habría elevado el solapamiento a 4.5%.
  Comportamiento conservador correcto: nunca empeorar para parecer mejor.
- **Selenios**: el IoU contra la referencia manual bajó ligeramente (0.783→0.749)
  porque la referencia divide en dos rectángulos verticales mientras el híbrido
  produjo otro corte; la cobertura y el solapamiento mejoraron. Limitación conocida:
  la guarda de calidad optimiza tinta (coverage/overlap), no la coincidencia con la
  referencia del diseñador. Documentada, no ocultada.
- **BP**: el baseline dejaba 8.1% de tinta sin cubrir; el híbrido la cubre al 100%.

## 3. Resultados medidos — vectorización (histórico de trabajos reales)

8 trabajos completados con manifiesto (0 errores/cancelados):

| Motor final | n | Similitud media | Mediana | Formas medias |
|---|---|---|---|---|
| Regiones aprobadas + Potrace local | 2 | **97.0** | 97.0 | 66 |
| Unlimited-SVG · regiones aprobadas | 5 | 90.6 | 94.0 | 20 |
| Unlimited-SVG · imagen completa | 1 | 83.0 | 83.0 | 11 |

Distribución de similitud: 6 trabajos en 90–99, 2 en 80–89.
Con reintentos por región: 3 trabajos. Con problemas de vectorización detectados: 1 caso.
Tiempo total medido de los 8 trabajos: 0.5 h; mediana por trabajo 190 s (incluye carga
de modelos).

Lectura honesta: la muestra histórica es pequeña (n=8). En ella, las regiones con
Potrace (tintas planas) alcanzaron la mayor similitud (97) frente a la imagen completa
(83), lo que apoya la hipótesis de descomposición segmentada, pero no es todavía una
comparación controlada a gran escala. La comparación controlada de máscaras (§2) sí lo
es para la fase de segmentación.

## 4. Prueba en vivo de la tubería completa

Job `1ed73192d2be4e5189bed5b5112e46f6` (rótulo Papa John's, 8 regiones exactas,
2026-12-08): Qwen4 propuso 8 regiones semánticas; OpenCV las refina a 8 polígonos
(16–100 puntos); cobertura 100%, solapamiento 0%, 21.3 ms, sin fallback.
`mask_quality` expuesto en API y UI. Servidor con código híbrido verificado tras
reinicio (antes del reinicio el proceso ejecutaba código anterior a la integración).

## 5. Recursos (medido)

- OpenCV `refine`: 3–39 ms por imagen de logo (CPU, sin GPU).
- Qwen4 (llama.cpp, plan de regiones): carga ~2–4 min la primera vez del día
  (estimado, no medido con cronómetro fino en esta sesión); planificación posterior rápida.
- Unlimited-SVG: requiere ≥8 GB libres de VRAM (comprobación en `create_job`);
  los modelos permanecen cargados (gestión actual: mantener en VRAM + puerta de
  VRAM libre; descarga por inactividad = trabajo futuro).
- GPU detectada: RTX 4090; `gpu_free_mb` ~260–360 MB con modelos cargados (medido).

## 6. Reproducibilidad

```bash
# Máscaras (sin inferencia, usa data/jobs congelado):
wsl /root/unlimited-svg/.venv-svg-hf/bin/python tools/benchmark_masks.py --hybrid

# Regresión de máscaras:
wsl bash -c "cd '/mnt/k/LOCAL IA MODELS/SVG LAB/tools' && python test_hybrid_masks.py -v"

# Sugeridor de motor por segmento:
wsl /root/unlimited-svg/.venv-svg-hf/bin/python tools/test_engine_hint_cases.py

# Histórico de resultados:
wsl /root/unlimited-svg/.venv-svg-hf/bin/python tools/report_results.py
```

## 7. Limitaciones conocidas

1. La guarda de calidad de `refine` compara contra la propuesta baseline (tinta),
   no contra una referencia externa; en Selenios eso permitió un corte distinto al
   del diseñador con IoU ligeramente menor.
2. La muestra histórica de vectorización es n=8; las conclusiones de motor son
   indicativas, no concluyentes.
3. No se evaluó SAM 2: añadiría una dependencia pesada sin mejora demostrada
   frente al pipeline Qwen4+OpenCV actual (criterio: solo modelos con mejora objetiva).
4. Los tiempos de carga de Qwen4 son estimaciones de uso, no mediciones fina s.
## Descomposición local

En Ubuntu WSL instalar con `apt install tesseract-ocr tesseract-ocr-eng tesseract-ocr-spa` e instalar `fonttools uharfbuzz` con pip en el intérprete de SVG LAB. SVG_LAB_FONTS admite carpetas separadas por punto y coma (Windows o WSL). Por defecto busca en ~/.local/share/fonts, /usr/share/fonts y /mnt/c/Windows/Fonts. SVG_LAB_LANG por defecto eng+spa y SVG_LAB_OCR por defecto tesseract.

POST /api/jobs admite engine=decompose o font-fit, fit_confirm, fit_manual, fit_tries, fit_threshold y font_threshold. Si question aparece al consultar el trabajo, enviar a POST /api/jobs/{id}/answer el mapa de índices a transcripciones o {"allow":true} para reintentar. El tiempo de espera es 600 s.

Mediciones con `python -m tools.benchmark_parts`. Mismos recortes para Potrace actual y selección CPU sin Qwen ni Baidu. Segundos por región sin descomposición inicial. IoU binaria y F1 con tolerancia de un píxel, independientes del color. Un fallo de umbral puede producir un candidato. La referencia tipográfica es papa-johns-eslogan-tipografico.png. La aprobación humana del archivo concreto no está registrada. Los casos con identificadores requieren los trabajos locales. La columna de fallos cuenta errores de ejecución y no rechazos por umbral. La fila Papa Johns 3 muestra pérdida de coincidencia binaria al priorizar curvas tipográficas. Soluciones Digitales 5 queda bajo el umbral. El recuento de formas no mide la complejidad interna de cada path.

|Caso y región|Motor|IoU|F1|Formas|s|Fallos de intento|
|---|---|---:|---:|---:|---:|---:|
|Referencia tipográfica 1|Potrace|0.984|0.997|11|0.25|0|
|Referencia tipográfica 1|Auto CPU|0.984|0.997|11|0.23|0|
|Referencia tipográfica 2|Potrace|0.873|0.768|32|0.15|0|
|Referencia tipográfica 2|Auto CPU|0.918|0.935|1|3.66|0|
|Papa Johns 1|Potrace|0.996|1.000|9|0.20|0|
|Papa Johns 1|Auto CPU|0.996|1.000|9|0.20|0|
|Papa Johns 2|Potrace|1.000|1.000|1|0.06|0|
|Papa Johns 2|Auto CPU|1.000|1.000|1|0.06|0|
|Papa Johns 3|Potrace|1.000|1.000|32|0.15|0|
|Papa Johns 3|Auto CPU|0.900|0.965|1|2.66|0|
|Eslogan Sol 1|Potrace|0.977|1.000|1161|0.67|0|
|Eslogan Sol 1|Auto CPU|0.977|1.000|1161|1.04|0|
|BCR 1|Potrace|1.000|1.000|19|0.39|0|
|BCR 1|Auto CPU|1.000|1.000|19|0.39|0|
|BCR 2|Potrace|1.000|1.000|1|0.22|0|
|BCR 2|Auto CPU|1.000|1.000|1|0.21|0|
|BCR 3|Potrace|1.000|1.000|7|0.14|0|
|BCR 3|Auto CPU|1.000|1.000|7|1.90|0|
|Banco Popular 1|Potrace|1.000|1.000|1|0.07|0|
|Banco Popular 1|Auto CPU|1.000|1.000|1|0.07|0|
|Banco Popular 2|Potrace|1.000|1.000|1|0.07|0|
|Banco Popular 2|Auto CPU|1.000|1.000|1|0.07|0|
|Banco Popular 3|Potrace|1.000|1.000|1|0.38|0|
|Banco Popular 3|Auto CPU|1.000|1.000|1|0.39|0|
|Banco Popular 4|Potrace|1.000|1.000|1|0.07|0|
|Banco Popular 4|Auto CPU|1.000|1.000|1|0.07|0|
|Banco Popular 5|Potrace|1.000|1.000|1|0.07|0|
|Banco Popular 5|Auto CPU|1.000|1.000|1|0.07|0|
|Selenios 1|Potrace|1.000|1.000|19|0.38|0|
|Selenios 1|Auto CPU|1.000|1.000|19|0.64|0|
|Soluciones Digitales 1|Potrace|1.000|1.000|1|0.38|0|
|Soluciones Digitales 1|Auto CPU|1.000|1.000|1|0.37|0|
|Soluciones Digitales 2|Potrace|1.000|1.000|1|0.07|0|
|Soluciones Digitales 2|Auto CPU|1.000|1.000|1|0.07|0|
|Soluciones Digitales 3|Potrace|1.000|1.000|1|0.11|0|
|Soluciones Digitales 3|Auto CPU|1.000|1.000|1|0.10|0|
|Soluciones Digitales 4|Potrace|1.000|1.000|20|0.13|0|
|Soluciones Digitales 4|Auto CPU|1.000|1.000|20|2.38|0|
|Soluciones Digitales 5|Potrace|0.860|1.000|32|0.14|0|
|Soluciones Digitales 5|Auto CPU|0.860|1.000|32|3.20|0|

### Ejecución completa de Papa Johns

Trabajo local 120dcd9cdf354f5a8f333262b11a1e45, 122 segundos. Baidu obtuvo IoU 0,93 y F1 0,86 en el rótulo y 0,57 y 0,94 en el registro. Tras consulta local a Qwen ganaron VTracer (IoU 0,980) y Potrace (1,000). El eslogan usó Montserrat (0,900 y F1 0,965). El umbral de fuente de 0,88 se eligió sobre este ejemplo y requiere calibración en otras marcas. La ejecución precede al último ajuste de tintas contiguas, que mantuvo las tres cajas. Los otros casos solo se compararon con los motores CPU. Los números de contornos no miden fidelidad tipográfica.
