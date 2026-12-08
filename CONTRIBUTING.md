# CONTRIBUTING — cómo contribuir a SVG LAB

Gracias por tu interés. Este documento explica cómo montar el entorno de
desarrollo, las reglas del repositorio y el estilo esperado.

## Entorno de desarrollo

- El servidor web corre dentro de WSL2 (Ubuntu). Necesitas un entorno virtual
  de Python con FastAPI, uvicorn, OpenCV, Pillow, NumPy y CairoSVG.
- Configura las rutas con las variables `SVG_LAB_*` y `QWEN_LLAMA_ROOT` (ver
  la tabla en [README.es.md](README.es.md)). Los valores por defecto de los
  scripts apuntan a la máquina de desarrollo original; sobresríbelos en tu
  equipo.
- Los pesos de los modelos no están en el repositorio y no deben subirse (ver
  reglas abajo).
- Inicia el servidor con `bash start-server.sh` y comprueba
  `http://127.0.0.1:8765/api/health`.

## Pruebas

Antes de enviar cambios, ejecuta la suite completa desde WSL:

```bash
python tools/test_hybrid_masks.py -v
python tools/test_engine_hint_cases.py
python tools/benchmark_masks.py --hybrid
python tools/report_results.py
```

Valida sintaxis de los archivos modificados (`py_compile` para Python,
`node --check` para JavaScript) y reinicia el servidor para probar cambios en
runtime.

## Reglas del repositorio

1. **Ningún peso de modelos en git.** Los archivos grandes (`data/`,
   `outputs/`, `logs/`, cachés de Hugging Face, GGUF, safetensors) están
   excluidos por `.gitignore`. No fuerces su inclusión.
2. **No tocar `static/regions.js` sin necesidad.** Es el editor manual de
   regiones y está sensitivo a regresiones; cualquier cambio debe justificarse
   y probarse en la interfaz.
3. **Commits locales.** Este repositorio se trabaja con commits locales; no se
   hace push a ningún remoto sin autorización explícita del responsable.
4. **No añadir rutas personales** en el código. Las rutas se configuran con
   variables de entorno (`SVG_LAB_*`, `QWEN_LLAMA_ROOT`); los valores por
   defecto deben marcarse como específicos de la máquina de desarrollo.
5. **Sin telemetría.** No introducir llamadas de red salvo motores que el
   usuario seleccione explícitamente.

## Estilo

- La interfaz de usuario y la documentación interna se escriben en español
  neutro.
- El README principal (`README.md`) se mantiene en inglés; su versión en
  español es `README.es.md`. Mantén ambos sincronizados al cambiar
  comportamiento documentado.
- Tono sobrio: sin emojis, sin exageraciones de marketing, sin cifras
  inventadas. Los resultados se reportan solo si están medidos; lo estimado se
  marca como estimado.
- Los cambios de comportamiento que afecten a resultados medidos deben
  reflejarse en `EVALUACION.md` y `CHANGELOG.md`.

## Reportar bugs

Usa la plantilla de issue `bug_report` (en `.github/ISSUE_TEMPLATE/`). Incluye:

- Descripción clara del problema.
- Pasos para reproducirlo.
- Entorno: sistema operativo, GPU, VRAM libre, versiones de Python/llama.cpp.
- Logs relevantes (`logs/server.log`, `qwen.stderr.log` si aplica).

## Sugerir mejoras

Usa la plantilla `feature_request`. Explica el caso de uso y, si propones un
modelo nuevo, la mejora objetiva y reproducible que aporta frente al pipeline
actual (criterio del proyecto, ver [RESEARCH.md](RESEARCH.md)).