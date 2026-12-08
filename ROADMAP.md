# ROADMAP — SVG LAB

Estado del proyecto: **v0.1.0** (ver [CHANGELOG.md](CHANGELOG.md)).

Las secciones marcan explícitamente qué está hecho y qué está planificado.
Las prioridades pueden cambiar; los elementos planificados no son compromisos.

## Completado (v0.1.0)

- [x] Auditoría inicial del repositorio y punto de restauración en git local.
- [x] Decisiones de arquitectura documentadas (ver [RESEARCH.md](RESEARCH.md)).
- [x] Segmentación híbrida Qwen4 + OpenCV (`hybrid_masks.py`) con guarda de
      calidad.
- [x] Benchmark reproducible de máscaras (`tools/benchmark_masks.py --hybrid`).
- [x] Selección de motor por segmento (`_flat_ink_hint`, `region_retry_engines`).
- [x] Evaluación reproducible (`EVALUACION.md`, `tools/report_results.py`).
- [x] Tolerancia a fallos por región (una región fallida no cancela el trabajo).
- [x] Editor manual de regiones mejorado: deshacer/rehacer, margen por región,
      ajuste a tinta, teclado, zoom y paneo.
- [x] Documentación pública: README (EN/ES), RESEARCH, ROADMAP, CHANGELOG,
      CONTRIBUTING, LICENSE, THIRD_PARTY_NOTICES, plantillas de issues/PR.

## Corto plazo (planificado)

- [ ] Gestión de VRAM: descarga de modelos por inactividad (hoy los modelos
      permanecen cargados con puerta de VRAM libre de 8 GB).
- [ ] Comparación controlada a mayor escala: vectorización completa vs.
      segmentada por regiones, más allá de la muestra histórica actual (n=8).
- [ ] Evaluación de SAM 2 **solo si** se demuestra una mejora objetiva y
      reproducible frente al pipeline actual; caso contrario, se descarta.
- [ ] Exportación adicional: PNG de alta resolución ya existe; evaluar PDF y
      otros formatos de entrega.
- [ ] Procesamiento por lotes (varias imágenes en una sola sesión).

## Largo plazo (planificado, sin fecha)

- [ ] Instalador / empaquetado que reduzca la configuración manual de
      rutas y entornos.
- [ ] Empaquetado distribuible del servidor y de sus dependencias.
- [ ] Auditoría formal de licencias de terceros y cierre de los elementos
      pendientes en [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Fuera de alcance (por ahora)

- Motores de red como camino por defecto: solo se usan si el usuario los
  selecciona explícitamente.
- Texto tipográfico vivo en las salidas: las salidas usan contornos
  vectoriales de forma deliberada.