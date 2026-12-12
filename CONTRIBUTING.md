# Contributing / Contribuir

Thanks for helping improve SVG LAB. Contributions are welcome in English or
Spanish. / Gracias por ayudar a mejorar SVG LAB. Se aceptan aportes en inglés
o español.

## Development setup / Entorno de desarrollo

- Follow the setup in [README.md](README.md) or
  [README.es.md](README.es.md). / Sigue los pasos de
  [README.es.md](README.es.md) o [README.md](README.md).
- Install server dependencies with `python -m pip install -r requirements.txt`.
  Model weights and runtimes are separate and must stay outside Git. / Instala
  dependencias con `python -m pip install -r requirements.txt`. Los pesos y
  runtimes se instalan por separado y deben quedar fuera de Git.
- Configure machine-specific paths through `SVG_LAB_*` and
  `QWEN_LLAMA_ROOT`; never commit personal paths, credentials, user images, job
  outputs, logs, or model weights. / Configura rutas propias del equipo con
  `SVG_LAB_*` y `QWEN_LLAMA_ROOT`; no publiques rutas personales, credenciales,
  imágenes, resultados, logs ni pesos.

## Before opening a PR / Antes de abrir un PR

Run the relevant checks and report their results. At minimum, validate changed
Python and JavaScript syntax. For mask or pipeline changes, run the applicable
commands in the README and `EVALUACION.md`. / Ejecuta las comprobaciones
pertinentes e informa los resultados. Como mínimo, valida la sintaxis de Python
y JavaScript modificados. Para cambios en máscaras o el pipeline, ejecuta los
comandos aplicables del README y `EVALUACION.md`.

Use a focused branch and pull request. Explain what changed, how it was
verified, and any known limitations. / Usa una rama y un pull request
específicos. Explica qué cambió, cómo lo verificaste y qué límites conoces.

## Project guidelines / Reglas del proyecto

1. Keep large model assets out of Git. / No incluyas modelos grandes en Git.
2. Do not add telemetry or upload images without an explicit user action. /
   No añadas telemetría ni subas imágenes sin una acción explícita del usuario.
3. Keep local model paths configurable; do not hardcode developer machine
   paths. / Mantén configurables las rutas de modelos locales; no fijes rutas
   del equipo de desarrollo.
4. Preserve the original image and user-approved regions during retries. /
   Conserva la imagen original y las regiones aprobadas durante los reintentos.
5. Keep `README.md` and `README.es.md` aligned when documenting behavior. /
   Mantén `README.md` y `README.es.md` alineados al documentar cambios.

## Issues / Reportes

Use the issue templates and include reproducible steps, OS, GPU/VRAM, Python,
llama.cpp version, selected engine, and relevant sanitized logs. Do not attach
private artwork or credentials. / Usa las plantillas e incluye pasos
reproducibles, sistema operativo, GPU/VRAM, Python, versión de llama.cpp, motor
seleccionado y logs relevantes sin datos sensibles. No adjuntes arte privado ni
credenciales.
