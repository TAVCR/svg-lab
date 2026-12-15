# SVG LAB

Aplicación local para convertir imágenes y logotipos en SVG, con planificación
semántica de regiones, aprobación por región y editor vectorial manual.

English version: [README.md](README.md)

La interfaz web está disponible en español e inglés. Usa el control ES / EN de
la barra superior; el idioma elegido se guarda en este navegador.

## Modelos locales y API opcionales

La instalación actual puede conservar su configuración. Para reutilizar Qwen en Windows durante un trabajo, copia [svg_lab.example.toml](svg_lab.example.toml) a `svg_lab.toml`. El ejemplo activa `runtime.persistent = true` y deshabilita la IA en la nube. La app libera su propio proceso antes de usar Baidu, al esperar una respuesta del usuario y al finalizar el trabajo. Los servidores que abras por separado permanecen bajo tu control.

Para usar un servidor de visión compatible con OpenAI (llama.cpp, Ollama, LM Studio o vLLM), descomenta la sección local y ajusta el modelo y la URL local con /v1. La dirección debe ser accesible **desde Python**. En WSL podría requerir red en modo reflejado. Las solicitudes locales evitan proxies y rechazan redirecciones. Esta configuración tiene prioridad sobre LOCAL_VLM_URL. Usa un servidor de confianza con un modelo local. Con el árbitro en automático, si el servidor local no responde, se puede usar el puente integrado. La comparación local nunca cambia a IA externa.

Para usar API opcionales, ajusta los proveedores a tu cuenta, configura las claves en el entorno del servidor y activa la nube en el TOML. Recarga la Dashboard. El modo experimental muestra los motores configurados. Tras generar, puedes elegir **Comparar con API externa**. Cada trabajo externo requiere confirmación, incluidos los reintentos. La preferencia del árbitro externo solo preselecciona el proveedor. SVG_LAB_CLOUD=off bloquea los trabajos de IA externa incluso con permiso. La búsqueda web de originales es independiente.

Los nuevos proveedores registran modelo, hashes, tamaño de las imágenes y parámetros en ai-calls.jsonl. Los adaptadores existentes usan inference.jsonl. Registrar instrucciones completas requiere SVG_LAB_LOG_PROMPTS=1. Las carpetas de trabajo pueden contener referencias y resultados. Mantenlas privadas. Una semilla fija no garantiza resultados idénticos.

## Revisión local y ejemplos reproducibles

En los SVG sencillos de color plano generados con Baidu sobre la imagen completa, Potrace puede volver a trazar hasta seis detalles aislados en el equipo. La app compara cada recorte con el original alineado, comprueba componentes y huecos visibles y descarta cambios fuera del recorte o que bajen la puntuación global. El resultado indica las coordenadas del original y la reducción relativa del error RGB por recorte. Este porcentaje mide el cambio local y no expresa certeza. Se excluyen transformaciones complejas, degradados, trazados compuestos y máscaras aprobadas. Funciona sin servicios en la nube.

Tras generar, pulsa **Comparar en local**. Qwen revisa la referencia, el renderizado y los detalles ampliados. Su valoración visual se muestra junto a la similitud de píxeles. La descomposición automática reintenta regiones deficientes hasta el límite elegido. El director local puede reordenar motores compatibles según la mejor versión y las diferencias. La revisión final ofrece recomendaciones. Para generar otra versión debes solicitarla. El aprendizaje opcional guarda en el navegador recuentos de motores aceptados por tipo de región al elegir un SVG.

Para evaluar en CPU usa Python 3.12 en Ubuntu y un entorno virtual nuevo desde la raíz del proyecto.

```bash
sudo apt-get install potrace libcairo2 tesseract-ocr tesseract-ocr-spa fonts-dejavu-core
python -m pip install -r requirements-dev.txt
python -m pytest tools tests
python -m tools.corpus
```

| Entrada | SVG |
|---|---|
| ![Formas](examples/0.png) | ![Potrace](examples/0-potrace.svg) |
| ![Texto](examples/10.png) | ![VTracer](examples/10-vtracer.svg) |

[Resultados en CPU](examples/scores.csv) para 30 entradas sintéticas de seis categorías con cinco variaciones cada una. Potrace promedió 97,73 y VTracer 91,43 sobre 100. La similitud de píxeles en este conjunto no demuestra calidad profesional ni equivalencia con modelos en la nube.

Consulta la [configuración de ejecución](RUNTIME.md) para conocer las opciones de red, inferencia persistente, privacidad y límites.

## Alcances y limitaciones

- **Enfoque del proyecto:** Los modelos de IA de frontera, como Sol, Gemini o Claude, ya pueden recrear logos con resultados casi perfectos en muchos casos y con pocos ajustes. SVG LAB explora cómo acercarse a ese nivel de fidelidad combinando modelos de IA ejecutados localmente con herramientas existentes de vectorización, para que los diseñadores puedan trabajar sin depender de modelos en la nube. Es un objetivo experimental, no una garantía de obtener resultados equivalentes; los motores en la nube siguen disponibles para comparar o generar cuando se seleccionan explícitamente.
- SVG LAB es experimental. Funciona mejor con logos nítidos, rótulos e ilustraciones de colores planos. Las fotos, los degradados, el ruido y los detalles diminutos pueden requerir revisión manual u otro motor.
- **Buscar primero un logo existente:** «Buscar y recrear en local» consulta Wikidata y Wikimedia Commons para encontrar candidatos SVG o PNG antes de vectorizar tu imagen en el equipo. «Solo buscar» omite la vectorización. Revisa la variante, la procedencia y las condiciones de uso. Si la base de datos referencia un archivo en el dominio de la marca, se muestra el enlace oficial. La cobertura se limita a esas fuentes.
- **Privacidad:** Qwen identifica la marca en el equipo. También puedes escribirla. Solo se envía el nombre a Wikidata. La vectorización local funciona sin conexión una vez instalados los modelos y las dependencias. Los motores en la nube son opcionales y requieren una selección explícita.
- Qwen propone las regiones. Si su plan no está disponible o es inválido, la app recurre al agrupamiento geométrico local y muestra un aviso. El ajuste de contornos puede probar trazadores alternativos. Las puntuaciones miden la coincidencia de píxeles y otras propiedades geométricas. Revisa al ampliar las esquinas, las letras finas, los colores y los símbolos pequeños.
- El ajuste tipográfico depende de las fuentes instaladas en el equipo. Una colección variada facilita encontrar una fuente parecida. Puede ser necesario confirmar el texto. Las letras se exportan como contornos.
- El entorno documentado es Windows con WSL2. Los requisitos de GPU y modelos varían según el motor. Los pesos se instalan por separado.

## Qué hace

SVG LAB toma una imagen ráster (PNG, JPG, etc.) y produce un SVG editable:

1. Un modelo de visión y lenguaje (Qwen4, ejecutado localmente mediante
   llama.cpp) propone regiones semánticas de la imagen (glifos, bloques,
   trazos).
2. Un paso híbrido con OpenCV refina esas regiones en polígonos limpios usando
   componentes conectados, operaciones morfológicas y aproximación de
   contornos, con una guarda de calidad que conserva la versión anterior si la
   corrección empeora la cobertura o el solapamiento.
3. Revisas cada región en la interfaz, la apruebas o la rechazas, y eliges un
   motor por región (la aplicación sugiere Potrace para regiones de tinta
   plana y Unlimited-SVG para regiones complejas o con degradados).
4. Las regiones aprobadas se vectorizan, se ensamblan en un único SVG y se
   comparan píxel a píxel con el original (similitud visual, 0–100).
5. Un editor manual de regiones (deshacer/rehacer, ajuste a tinta, margen por
   región, zoom y paneo) permite corregir a mano lo que falte antes de
   descargar.

El servidor se enlaza solo a `127.0.0.1` y arranca con el modo sin conexión de
Hugging Face activado. No hay telemetría. Los motores de red solo se usan si
los seleccionas explícitamente.

## Requisitos

- Windows con WSL2 (Ubuntu): el servidor web se ejecuta dentro de WSL.
- GPU NVIDIA. Unlimited-SVG requiere al menos 8 GB de VRAM libres (la
  aplicación lo comprueba antes de iniciar un trabajo y rechaza cargar el
  modelo si no se cumple).
- Python 3.12 y los paquetes de `requirements.txt` (WSL es el
  entorno de servidor probado).
- llama.cpp para Windows para ejecutar Qwen4 (GGUF) en el lado de Windows.
- Opcional: un servidor vLLM local para ERNIE-VL; OmniSVG como motor extra.

Los pesos de los modelos **no** se incluyen en este repositorio. Debes
descargarlos tú mismo (ver abajo).

## Instalación

1. Clona el repositorio y ábrelo desde WSL.

2. Obtén los pesos (fuera del repositorio):
   - **Unlimited-SVG** de Baidu (Hugging Face, licencia MIT). Señala
     `SVG_LAB_HF_HOME` a un directorio de caché de Hugging Face que lo
     contenga.
   - **Qwen4-35B-A3B** GGUF + mmproj (Apache-2.0), colocado bajo un directorio
     raíz de llama.cpp. Señala `QWEN_LLAMA_ROOT` a ese directorio.
   - Opcional: pesos **ERNIE-VL** AWQ servidos por una instancia local de vLLM
     (licencia pendiente de verificación — ver
     [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).

3. Configura las rutas con variables de entorno si las ubicaciones
   predeterminadas para modelos o caché no corresponden a tu equipo:

   | Variable | Propósito |
   |---|---|
   | `SVG_LAB_PYTHON` | Intérprete de Python que usa el servidor (dentro de WSL) |
   | `SVG_LAB_VTRACER_PYTHON` | Entorno de Python para el respaldo vtracer |
   | `SVG_LAB_HF_HOME` | Caché de Hugging Face que contiene Unlimited-SVG |
   | `SVG_LAB_ERNIE_SERVER` | Ruta al ejecutable vLLM local que sirve ERNIE-VL |
   | `SVG_LAB_ERNIE_WEIGHTS` | Ruta a los pesos de ERNIE-VL |
   | `SVG_LAB_MODEL_SCRIPT` | Ruta al script de inferencia de Unlimited-SVG (`infer_hf.py`) |
   | `SVG_LAB_OMNISVG_ROOT` | Raíz de una instalación opcional de OmniSVG |
   | `SVG_LAB_PORT` | Puerto del servidor (por defecto 8765) |
   | `QWEN_LLAMA_ROOT` | Raíz de llama.cpp con `models\qwen4-35b-a3b` y `bin-q4\llama-server.exe` |

4. Inicia el servidor desde WSL:

   ```bash
   bash start-server.sh
   ```

   Arranca uvicorn en `http://127.0.0.1:8765` y espera a que `/api/health`
   responda. Detente con `bash stop-server.sh`.

   Instala primero las dependencias web con `python3 -m pip install -r
   requirements.txt`. Los pesos y runtimes específicos de cada modelo se
   instalan por separado; SVG LAB no los descarga automáticamente.

## Inicio rápido

1. Abre `http://127.0.0.1:8765/` en el navegador y elige español o inglés con
   el control ES / EN de la barra superior.
2. Sube una imagen (o pégala con Ctrl+V) y elige un motor.
3. Revisa las regiones propuestas, marca las que quieras regenerar y elige un
   motor por región si hace falta.
4. Genera, compara el resultado con el original (puntuación de similitud) y
   usa el editor de regiones para corregir los restos.
5. Descarga el SVG.

## Motores

| Motor | Local / red | Cuándo usarlo |
|---|---|---|
| Local automático (Unlimited-SVG → respaldo vtracer) | Local | Por defecto; obras complejas o con degradados |
| Qwen4 (llama.cpp GGUF) | Local | Planificación de regiones (director del pipeline híbrido) |
| Potrace | Local | Regiones de tinta plana (≤4 colores planos); se sugiere automáticamente |
| vtracer | Local | Respaldo cuando el modelo devuelve un SVG inválido o vacío |
| ERNIE-VL (vLLM local) | Local | Modelo de visión secundario opcional |
| OmniSVG | Local | Motor extra opcional, si está instalado |
| Codex CLI | Red (requiere inicio de sesión) | Solo si lo seleccionas explícitamente |
| OpenAI API | Red (requiere `OPENAI_API_KEY`) | Solo si lo seleccionas explícitamente |

## API (breve)

- `POST /api/jobs` — crea un trabajo. Campos principales: `file`, `engine`,
  `transparent`, `background`, `exact_regions`, `approved_regions`,
  `region_source_id`, `keep_region_indices`, `region_retry_engine`,
  `region_retry_engines` (mapa de motor por región para reintentos).
- `GET /api/jobs/{id}` — estado del trabajo, resultados por región,
  puntuación de similitud y métricas `mask_quality`.
- `GET /api/health` — comprobación de salud.

## Pruebas

Desde el repositorio (dentro de WSL):

```bash
python tools/test_hybrid_masks.py -v        # suite de regresión de máscaras
python tools/test_engine_hint_cases.py      # casos del sugeridor de motor
python tools/benchmark_masks.py --hybrid    # benchmark congelado, sin inferencia
python tools/report_results.py              # agrega resultados históricos
```

Los resultados medidos están documentados en [EVALUACION.md](EVALUACION.md).

## Privacidad y operación sin conexión

- El servidor escucha solo en `127.0.0.1`.
- Arranca con `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1` y
  `HF_HUB_DISABLE_TELEMETRY=1`.
- Los datos de trabajos, salidas y logs quedan en `data/`, `outputs/` y
  `logs/`, todos excluidos por `.gitignore`.
- No se almacenan credenciales ni claves de API en el código. Los motores de
  red requieren tu propia configuración explícita.

## Documentos del proyecto

- [README.md](README.md) — versión en inglés
- [RESEARCH.md](RESEARCH.md) — decisiones de diseño y justificación
- [ROADMAP.md](ROADMAP.md) — trabajo planificado y completado
- [CHANGELOG.md](CHANGELOG.md) — historial de versiones
- [CONTRIBUTING.md](CONTRIBUTING.md) — cómo contribuir
- [EVALUACION.md](EVALUACION.md) — resultados de evaluación medidos
- [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) — componentes de terceros y licencias

## Licencia

El código original de este proyecto se distribuye bajo la licencia MIT (ver
[LICENSE](LICENSE)). La auditoría formal de componentes de terceros y pesos de
modelos sigue pendiente; consulta
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) para el estado de
verificación actual de cada componente.
