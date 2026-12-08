# Changelog

Todos los cambios notables de este proyecto se documentan en este archivo.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/),
y este proyecto adhiere a [Versionado Semántico](https://semver.org/lang/es/).

## [0.1.0] - 2026-12-08

Primera versión pública documentada. Todas las fechas y cifras provienen de
los registros internos `PROGRESS.md` y `EVALUACION.md`.

### Added

- Aplicación local FastAPI + interfaz web estática (en español) para
  convertir imágenes y logotipos en SVG, escuchando solo en `127.0.0.1`.
- Motores locales: Unlimited-SVG (Baidu) con respaldo vtracer, Potrace
  (incluido en `tools/potrace/`), Qwen4-35B-A3B vía llama.cpp para
  planificación de regiones, ERNIE-VL opcional vía vLLM local, OmniSVG opcional.
- Motores de red opcionales (Codex CLI, OpenAI API), usados solo si el usuario
  los selecciona explícitamente; sin telemetría y con Hugging Face en modo
  offline (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`).
- Segmentación híbrida (`hybrid_masks.py`): Qwen4 propone regiones semánticas,
  OpenCV las refina (componentes conectados, morfología, `approxPolyDP`) con
  guarda de calidad que nunca empeora cobertura/solapamiento. Métricas
  `mask_quality` expuestas en la API y la UI.
- Selección de motor por segmento: `_flat_ink_hint` sugiere Potrace para tinta
  plana y Unlimited-SVG para contenido complejo; campo opcional
  `region_retry_engines` en la API y selector de motor por región en la UI.
- Aprobación iterativa por región con vista previa, similitud por región y
  tolerancia a fallos (`failed_regions`): una región fallida no cancela el
  trabajo entero.
- Editor manual de regiones (`static/regions.js`): deshacer/rehacer, margen por
  región, ajuste a tinta (snap-to-ink), atajos de teclado, zoom con rueda y
  paneo con botón central/barra espaciadora.
- Similitud visual 0–100 (píxel a píxel contra el original) por trabajo y por
  región.
- Herramientas de evaluación: `tools/benchmark_masks.py --hybrid` (benchmark
  congelado sin inferencia), `tools/test_hybrid_masks.py` (regresión, 2/2 OK),
  `tools/test_engine_hint_cases.py`, `tools/report_results.py` (histórico).
- Scripts `start-server.sh` / `stop-server.sh` con variables de configuración
  `SVG_LAB_*` y `QWEN_LLAMA_ROOT`.
- Documentación pública: README (EN/ES), RESEARCH, ROADMAP, CHANGELOG,
  CONTRIBUTING, LICENSE (MIT), THIRD_PARTY_NOTICES y plantillas de GitHub.

### Resultados medidos (resumen de `EVALUACION.md`)

- Benchmark de máscaras (5 casos congelados): el híbrido mejora IoU en 3 de 5
  casos (p. ej. 0.522 → 0.760 y 0.655 → 0.999) y elimina solapamientos en
  todos; en un caso la guarda de calidad conservó la baseline correctamente.
- Limitación conocida documentada: en el caso Selenios el IoU contra la
  referencia manual bajó (0.783 → 0.749) por un corte distinto al del
  diseñador, mejorando cobertura y solapamiento.
- Histórico de 8 trabajos reales: regiones aprobadas + Potrace alcanzaron
  similitud media 97 frente a 83 de imagen completa (muestra pequeña,
  conclusiones indicativas).

[0.1.0]: #