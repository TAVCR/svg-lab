# SVG LAB · Runtime / Ejecución

Local mode blocks external AI in the dashboard. Hybrid allows optional remote review, manual generation, and regional retries. Experimental adds external engines to the batch list. Web logo lookup is separate and sends the brand name to Wikidata.

El modo Local bloquea la IA externa en la interfaz. Híbrido permite revisión externa, generación manual y reintentos por región. Experimental añade proveedores externos a la lista de generación múltiple. La búsqueda web es independiente y envía el nombre de la marca a Wikidata.

Copy `config.example.toml` to `config.toml` for optional defaults. Environment variables take precedence. Keep API keys in the environment. / Copia `config.example.toml` a `config.toml` para definir valores predeterminados. Las variables de entorno tienen prioridad. Guarda las claves solo en el entorno.

Set variables in the server environment before starting SVG LAB. Configure las variables en el entorno del servidor antes de iniciar la aplicación.

| Variable | English | Español |
|---|---|---|
| LOCAL_VLM_URL | Optional persistent chat service, e.g. `http://127.0.0.1:8080/v1` accessible from WSL. Use a trusted offline vision server. | Servicio de visión persistente opcional compatible con chat, accesible desde WSL en la interfaz local. Usa un servidor de confianza sin conexión externa. |
| LOCAL_VLM_MODEL | Model ID served locally. Without URL the Windows Qwen bridge starts and stops per request. | Identificador local. Sin URL el puente de Windows inicia y detiene Qwen por petición. |
| SVG_LAB_SEED | Local vision request seed, default 42. Runtime support varies. | Semilla local, 42 por defecto. Depende del motor. |
| SVG_LAB_LOG_PROMPTS | Set to 1 for private prompt history in inference.jsonl under job directories. Codex also writes its own prompt file. | Usa 1 para registrar instrucciones en inference.jsonl dentro de cada trabajo. Codex también escribe su propio archivo. |
| SVG_LAB_OPTIMIZE | Set to 0 to disable Scour. Only smaller files with matching proof renders at 320 and 1280 pixels and preserved IDs and viewport qualify. | Usa 0 para desactivar Scour. Solo se aceptan archivos menores con renderizados idénticos a 320 y 1280 píxeles que mantengan identificadores y lienzo. |
| GEMINI_API_KEY + GEMINI_MODEL | Gemini chat API | API de Gemini |
| ANTHROPIC_API_KEY + ANTHROPIC_MODEL | Claude Messages API | API de Claude |
| OPENAI_API_KEY | OpenAI API | API de OpenAI |

The dashboard asks before each external job. API clients must explicitly include `cloud_consent=true` for cloud jobs including regional requests. Local comparison uses `review-local` with a candidate ID and the same file. The remote integrations require accounts and compatible image models. The service records attempted inference, provider, model and image size before requests. This is not a network delivery receipt. A local endpoint can itself forward data. SVG LAB does not control its memory or outbound connections. Release external GPU allocations manually before Baidu if needed. The built-in Qwen bridge was exercised on a 24 GB RTX 4090. This is not a minimum specification.

La interfaz solicita permiso por trabajo externo. Los clientes de la API deben indicar `cloud_consent=true` también para recortes externos. La comparación local usa `review-local` con el identificador del candidato y el mismo archivo. Las API externas requieren cuenta y modelo con visión compatible. Se registran intentos con proveedor, modelo y tamaño de imagen antes de la petición. El registro no acredita entrega. Un servidor local puede reenviar datos. SVG LAB no controla su memoria ni sus conexiones. Libera la GPU de servidores externos antes de ejecutar Baidu si es necesario. El puente de Qwen se probó en una RTX 4090 de 24 GB. El mínimo de memoria no se ha determinado.

Unsupported embedded images, stylesheet blocks and use elements can cause rejection. Review small text and geometry after export. / Las imágenes incrustadas, hojas de estilo y elementos use pueden provocar rechazo. Revisa texto pequeño y geometría al exportar.
