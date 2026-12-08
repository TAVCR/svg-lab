# Registro de progreso — SVG LAB

## Fase 1 — Preservación y diagnóstico ✅ (2026-12-08)
- Estado funcional verificado: servidor `http://127.0.0.1:8765` operativo (model_ready, ernie_ready, GPU RTX 4090 detectada).
- Auditoría de credenciales: sin claves/tokens en el código (solo rutas personales en `qwen_svg.ps1`, a paramentrizar antes de publicar).
- Punto de restauración: repositorio git local creado, commit inicial `c727f59` (18 archivos). Excluidos `data/`, `outputs/`, `logs/`, `__pycache__` vía `.gitignore`.
- Hallazgo: el servidor corría código anterior a la integración híbrida (`hybrid_masks` no se ejecutaba). Reiniciado; la ruta `plan-baidu` ahora pasa por OpenCV.

## Fase 2–4 — Segmentación híbrida + validación ✅ verificada en vivo
- `hybrid_masks.py`: Qwen4 propone regiones semánticas (director), OpenCV las refina con componentes conectados, operaciones morfológicas (dilatación 0–2), contornos `approxPolyDP`, asignación de propiedad por intersección de tinta, y guarda de calidad (conserva la versión anterior si la corrección empeora cobertura/solapamiento).
- Tests: `tools/test_hybrid_masks.py` — 2/2 OK (glifo inclinado + anillo con hueco; preservación de hueco en entrada Baidu).
- Prueba en vivo (job `1ed73192d2be4e5189bed5b5112e46f6`, rótulo Papa John's, 8 regiones exactas): Qwen4 → 8 regiones; OpenCV → 8 polígonos (16–100 pts); cobertura 100%, solapamiento 0%, 21.3 ms, sin fallback. `mask_quality` expuesto en la API y mostrado en la UI.
- Editor manual intacto (regiones editables, undo/redo, margen por región, snap a tinta).

## Fase 6 — Evaluación reproducible (parcial, métricas medidas)
- `tools/benchmark_masks.py --hybrid` sobre 5 casos congelados (Papa John's rótulo/eslogan, BCR, Selenios, BP):
  - PJ rótulo: IoU 0.52→0.76, boundary F1 0.51→0.80, solapamiento 1.7%→0%.
  - PJ eslogan: guarda de calidad activada (conserva baseline — correcto, conservadurismo).
  - BCR: IoU 0.65→0.999.
  - Selenios: IoU 0.78→0.75 contra referencia manual (ligera pérdida; cobertura 99.9→100%, solapamiento 1.8→0%) — documentar como limitación.
  - BP: cobertura de tinta 91.9%→100%.
- Pendiente: comparación vectorización completa vs segmentada (métricas de SVG) y tabla de recursos.

## Fase 5 — Selección de motor por segmento ✅ (2026-12-08)
- `_flat_ink_hint(path)`: analiza el recorte de cada región (paleta de tintas planas, % de píxeles explicados ≥82%) y sugiere `potrace` (tinta plana, ≤4 tintas) o `baidu` (complejo/degradados/paleta amplia).
- API: nuevo campo opcional `region_retry_engines` (mapa posición→motor) en el reintento `baidu-qwen`; validado (400 si inválido o sin fuente de reintento). El bucle de generación aplica el motor por región y combina etiquetas cuando ambos motores intervienen.
- UI: cada tarjeta de revisión muestra la sugerencia y un selector de motor por región; solo se envían los motores que difieren del selector global.
- Tests: `tools/test_engine_hint_cases.py` (plano→potrace, degradado→baidu, 6 tintas→baidu) OK; suite de máscaras 2/2 OK; sintaxis app.py/app.js validada; servidor reiniciado y health OK.
- Corrección de bug hallada en la prueba: eje de canales `axis=1`→`axis=2` en el cálculo de tinta.

## Estado de fases pendientes
- Fases 7–10: documentación y preparación de repo — pendientes.
- Fase 11: revisión final — pendiente.
- Fase 12: informe final — pendiente.

## Fases completadas (resumen)
- **Fase 1**: auditoría inicial del repositorio ✅
- **Fase 2**: decisiones de arquitectura (no SAM 2, sin dependencias nuevas) ✅
- **Fase 3**: máscara híbrida Qwen4+OpenCV (`hybrid_masks.py`) ✅
- **Fase 4**: benchmark reproducible (`tools/benchmark_masks.py`) ✅
- **Fase 5**: selección de motor por segmento (`_flat_ink_hint`, `region_retry_engines`) ✅
- **Fase 6**: evaluación reproducible (`EVALUACION.md`, `tools/report_results.py`) ✅
- Fase 7: auditoría offline/telemetría — pendiente.
- Fases 8–10: documentación, repo GitHub, licencias — pendiente.
- Fase 12: informe final v0.1.0 — pendiente.