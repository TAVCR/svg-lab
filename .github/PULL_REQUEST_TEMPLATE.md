## Qué cambia

Describe brevemente qué cambia este PR y por qué.

## Cómo se probó

Indica qué pruebas ejecutaste y con qué resultados:

- [ ] `python tools/test_hybrid_masks.py -v`
- [ ] `python tools/test_engine_hint_cases.py`
- [ ] `python tools/benchmark_masks.py --hybrid`
- [ ] `python tools/report_results.py`
- [ ] Validación de sintaxis (`py_compile` / `node --check`)
- [ ] Prueba en vivo con el servidor reiniciado (`/api/health` OK)

Detalles de la prueba en vivo (caso usado, resultado observado):

## Checklist

- [ ] Pruebas OK (o justificación de por qué no aplican)
- [ ] Sin pesos de modelos en el diff (nada de GGUF, safetensors, cachés HF)
- [ ] Sin rutas personales en el código (las rutas se configuran con
      variables `SVG_LAB_*` / `QWEN_LLAMA_ROOT`)
- [ ] `static/regions.js` intacto, o el cambio justificado y probado en la
      interfaz
- [ ] Documentación actualizada si cambia el comportamiento (`README.md`,
      `README.es.md`, `CHANGELOG.md`, `EVALUACION.md` según aplique)