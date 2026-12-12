# Third-party notices — SVG LAB

El código original de SVG LAB se distribuye bajo la licencia MIT (ver
[LICENSE](LICENSE)). La auditoría formal de componentes de terceros y pesos de
modelos sigue **pendiente**; la tabla siguiente registra el estado de
verificación de cada componente. Una licencia solo se marca como verificada
cuando se comprobó localmente (archivo de licencia del componente) o contra su
fuente oficial; lo demás se marca como "pendiente de verificación".

Fecha de verificación: 2026-12-08.

| Componente | Licencia | Uso en SVG LAB | Enlace |
|---|---|---|---|
| Baidu Unlimited-SVG | MIT (verificada en Hugging Face) | Motor local principal de vectorización imagen→SVG | https://huggingface.co/baidu/Unlimited-SVG |
| Qwen4-35B-A3B | Apache-2.0 (verificada en Hugging Face) | Planificación semántica de regiones (GGUF vía llama.cpp) | https://huggingface.co/Qwen/Qwen4-35B-A3B |
| ERNIE-VL (pesos AWQ) | **pendiente de verificación** | Modelo de visión secundario opcional servido por vLLM local; los pesos AWQ concretos en uso no se han contrastado con una fuente oficial | https://github.com/PaddlePaddle/ERNIE |
| Potrace | GPL-2+ (verificada localmente en `tools/potrace/COPYRIGHT`) | Vectorización de regiones de tinta plana; se invoca como proceso independiente, no enlaza con el código de SVG LAB | https://potrace.sourceforge.net/ |
| vtracer | MIT (verificada en GitHub) | Respaldo ráster-a-vector cuando el modelo devuelve SVG vacío o inválido | https://github.com/visioncortex/vtracer |
| OpenCV | Apache-2.0 (verificada en GitHub) | Refinamiento híbrido de máscaras (`hybrid_masks.py`) | https://github.com/opencv/opencv |
| FastAPI | MIT (verificada en GitHub) | Framework del servidor web | https://github.com/fastapi/fastapi |
| uvicorn | BSD-3-Clause (verificada en GitHub) | Servidor ASGI | https://github.com/encode/uvicorn |
| Pillow | MIT-CMU (verificada en el texto de su LICENSE) | Procesamiento de imágenes | https://github.com/python-pillow/Pillow |
| CairoSVG | LGPL-3.0 (verificada en GitHub) | Renderizado/rasterizado de SVG | https://github.com/Kozea/CairoSVG |
| NumPy | BSD-3-Clause (verificada en el texto de su LICENSE.txt) | Operaciones numéricas sobre máscaras e imágenes | https://github.com/numpy/numpy |
| llama.cpp | MIT (verificada en GitHub) | Runtime del modelo Qwen4 en GGUF en el lado de Windows | https://github.com/ggml-org/llama.cpp |

## Notas

- **ERNIE-VL**: la familia oficial ERNIE 4.5 de Baidu se publica habitualmente
  bajo Apache-2.0 según fuentes secundarias, pero los pesos AWQ exactos que usa
  esta instalación (configurados vía `SVG_LAB_ERNIE_WEIGHTS`) no se han
  verificado contra una fuente oficial. Queda marcado como pendiente.
- **Potrace (GPL-2+)**: el binario se incluye en `tools/potrace/` y se ejecuta
  como proceso separado. SVG LAB no enlaza estática ni dinámicamente código
  GPL en su propio binario; la agregación como proceso independiente no
  contamina la licencia del código original. Aun así, quien redistribuya este
  repositorio debe conservar el aviso GPL de Potrace.
- **Pesos de modelos**: los pesos no se distribuyen en este repositorio. Quien
  los descargue debe cumplir las licencias de cada modelo en su fuente
  original.
- Esta tabla no es un aviso legal definitivo; la auditoría formal de licencias
  está planificada (ver [ROADMAP.md](ROADMAP.md)).
## Descomposición local
Tesseract OCR y datos eng/spa (Apache-2.0), fontTools (MIT), uharfbuzz (Apache-2.0), HarfBuzz (MIT), Montserrat (SIL OFL 1.1, licencia junto al archivo local). Potrace se invoca como ejecutable independiente GPL-2+. Las fuentes del sistema conservan sus licencias.
