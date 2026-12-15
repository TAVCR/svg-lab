# SVG LAB

Local application to convert images and logos into SVG, with semantic region
planning, per-region approval, and a manual vector editor.

Spanish version: [README.es.md](README.es.md)

The web interface is available in English and Spanish. Use the EN / ES
control in the top-right corner; the choice is saved in this browser.

## Local models and optional APIs

Existing installations can keep their settings. To reuse the Windows Qwen server during a job, copy [svg_lab.example.toml](svg_lab.example.toml) to `svg_lab.toml`. The sample sets `runtime.persistent = true` and disables cloud AI. The app releases its own process before Baidu, while waiting for user input and at job completion. It never shuts down a server you started separately.

For a self-managed OpenAI-compatible vision server (llama.cpp, Ollama, LM Studio or vLLM), uncomment the local section and set its model ID and loopback URL including /v1. The endpoint must be accessible **from the Python runtime**. Under WSL, Windows localhost may require mirrored networking. Local requests bypass proxies and reject redirects. The local endpoint takes precedence over the legacy LOCAL_VLM_URL. Use a trusted server and a local model. In auto judge mode an unavailable local provider can fall back to the built-in local bridge. Local comparison never switches to cloud AI.

To use optional APIs, edit the provider entries to match your account, set keys in the server environment and enable cloud in the TOML. Reload the dashboard. Experimental mode lists configured generation providers. After generation, use **Compare via external API** for a separate review. Each external job needs confirmation, including retries. The cloud judge preference only preselects the external reviewer. SVG_LAB_CLOUD=off blocks AI cloud jobs even with consent. Web searches for original assets are a separate feature.

New provider calls log model, hashes, image sizes and sampling settings in ai-calls.jsonl. Existing adapters use inference.jsonl. Full prompt logging requires SVG_LAB_LOG_PROMPTS=1. Job folders may still contain inputs and generated files. Keep them private. Model responses can vary even with a fixed seed.

## Local review and reproducible examples

For simple flat SVGs from full-image Baidu, local Potrace can retrace up to six small isolated paths. The app compares each rendered patch against the aligned source, checks visible components and holes, and rejects changes outside the patch or an overall score drop. Results report source coordinates and the relative reduction in RGB error per patch. This is a local measurement, not a confidence score. Complex transforms, gradients, compound paths and user-approved masks are skipped. No cloud service is needed.

After generation choose **Compare locally**. Qwen reviews the reference, render and enlarged differences. Its visual rating is separate from pixel similarity. Automatic decomposition retries weak regions within the attempt limit. The local director can reorder compatible engines using the best render and difference. Final review gives advice. It does not automatically submit another generation. Optional browser preferences count accepted engines by region type when you choose a result.

For CPU evaluation use Python 3.12 on Ubuntu. Install system dependencies and run from the repository root in a fresh virtual environment.

```bash
sudo apt-get install potrace libcairo2 tesseract-ocr tesseract-ocr-spa fonts-dejavu-core
python -m pip install -r requirements-dev.txt
python -m pytest tools tests
python -m tools.corpus
```

| Input | SVG |
|---|---|
| ![Shapes](examples/0.png) | ![Potrace](examples/0-potrace.svg) |
| ![Text](examples/10.png) | ![VTracer](examples/10-vtracer.svg) |

[CPU scores](examples/scores.csv) cover 30 synthetic inputs across six categories, five variations each. Potrace averaged 97.73 and VTracer 91.43 out of 100. These scores measure pixel similarity on this set. They do not establish professional quality or parity with cloud models.

See [runtime settings](RUNTIME.md) for opt-in networking, persistent local inference, privacy and limits.

## Scope and limitations

- **Project focus:** Frontier AI systems such as Sol, Gemini, and Claude can already produce near-perfect logo recreations in many cases with only a few adjustments. SVG LAB explores how to approach that level of fidelity with locally run AI models and existing vectorization tools, so designers can work without relying on cloud models. This is an experimental goal, not a guarantee of equal results; optional cloud engines remain available for comparison or generation when explicitly selected.
- SVG LAB is experimental. It works best with clean logos, lettering and flat illustrations. Photos, gradients, noisy inputs and tiny details may require manual review or a different engine.
- **Find an existing logo first:** “Search and recreate locally” checks Wikidata and Wikimedia Commons for SVG or PNG candidates before tracing your image locally. “Search only” skips tracing. Check the version, source and usage terms. An official asset link appears when the database references a matching file on the brand’s domain. Coverage is limited to those sources.
- **Privacy:** Qwen identifies the brand locally. You can enter it manually. Only the brand name is sent to Wikidata. Local tracing can run offline once its dependencies and model weights are installed. Cloud engines are optional and require an explicit selection.
- Qwen proposes regions. If its plan is unavailable or invalid, SVG LAB uses local geometric grouping and reports the fallback. Contour fitting tries alternative tracers where appropriate. Similarity scores measure raster overlap and related geometric properties. Inspect corners, fine lettering, colors and small marks at an enlarged scale.
- Local font matching depends on the fonts installed on your computer. A diverse collection improves the odds of finding a close match. Matching can require text confirmation. The exported lettering is converted to outlines.
- The documented setup is Windows with WSL2. GPU and model requirements vary by engine. Model weights are installed separately.

## What it does

SVG LAB takes a raster image (PNG, JPG, etc.) and produces an editable SVG:

1. A vision-language model (Qwen4, run locally through llama.cpp) proposes
   semantic regions of the image (glyphs, blocks, strokes).
2. A hybrid OpenCV pass refines those regions into clean polygons using
   connected components, morphology, and contour approximation, with a quality
   guard that keeps the previous version if the refinement makes coverage or
   overlap worse.
3. You review each region in the UI, approve or reject it, and choose an
   engine per region (the app suggests Potrace for flat-ink regions and
   Unlimited-SVG for complex or gradient regions).
4. Approved regions are vectorized, assembled into a single SVG, and compared
   pixel-by-pixel against the original (visual similarity, 0–100).
5. A manual region editor (undo/redo, snap-to-ink, per-region margin, zoom and
   pan) lets you fix anything by hand before downloading.

The server binds only to `127.0.0.1` and starts with Hugging Face offline
mode enabled. There is no telemetry. Network-based engines are used only if
you explicitly select them.

## Requirements

- Windows with WSL2 (Ubuntu) — the web server runs inside WSL.
- NVIDIA GPU. Unlimited-SVG requires at least 8 GB of free VRAM (the app
  checks this before starting a job and refuses to load the model otherwise).
- Python 3.12 and the packages in `requirements.txt` (WSL is the tested
  server environment).
- llama.cpp for Windows to run Qwen4 (GGUF) on the Windows side.
- Optional: a local vLLM server for ERNIE-VL; OmniSVG for an extra engine.

Model weights are **not** included in this repository. You must download them
yourself (see below).

## Installation

1. Clone the repository and open it from WSL.

2. Obtain the weights (outside the repo):
   - Baidu **Unlimited-SVG** (Hugging Face, MIT license). Point `SVG_LAB_HF_HOME`
     at a Hugging Face cache directory that contains it.
   - **Qwen4-35B-A3B** GGUF + mmproj (Apache-2.0), placed under a llama.cpp
     root directory. Point `QWEN_LLAMA_ROOT` at that directory.
   - Optional: **ERNIE-VL** AWQ weights served by a local vLLM instance
     (license pending verification — see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).

3. Configure paths with environment variables when the default model/cache
   locations do not fit your setup:

   | Variable | Purpose |
   |---|---|
   | `SVG_LAB_PYTHON` | Python interpreter used by the server (inside WSL) |
   | `SVG_LAB_VTRACER_PYTHON` | Python environment for the vtracer fallback |
   | `SVG_LAB_HF_HOME` | Hugging Face cache containing Unlimited-SVG |
   | `SVG_LAB_ERNIE_SERVER` | Path to the local vLLM executable used to serve ERNIE-VL |
   | `SVG_LAB_ERNIE_WEIGHTS` | Path to ERNIE-VL weights |
   | `SVG_LAB_MODEL_SCRIPT` | Path to the Unlimited-SVG inference script (`infer_hf.py`) |
   | `SVG_LAB_OMNISVG_ROOT` | Root of an optional OmniSVG installation |
   | `SVG_LAB_PORT` | Server port (default 8765) |
   | `QWEN_LLAMA_ROOT` | llama.cpp root containing `models\qwen4-35b-a3b` and `bin-q4\llama-server.exe` |

4. Start the server from WSL:

   ```bash
   bash start-server.sh
   ```

   It launches uvicorn on `http://127.0.0.1:8765` and waits until
   `/api/health` responds. Stop it with `bash stop-server.sh`.

   Install the web server dependencies first with `python3 -m pip install -r
   requirements.txt`. The large model weights and model-specific runtimes are
   installed separately and are never downloaded automatically by SVG LAB.

## Quick start

1. Open `http://127.0.0.1:8765/` in a browser and choose English or Spanish
   with the language control in the top bar.
2. Upload an image (or paste one with Ctrl+V) and choose an engine.
3. Review the proposed regions, check the ones you want regenerated, and pick
   an engine per region if needed.
4. Generate, compare the result with the original (similarity score), and use
   the region editor to fix leftovers.
5. Download the SVG.

## Engines

| Engine | Local / network | When to use |
|---|---|---|
| Local automático (Unlimited-SVG → vtracer fallback) | Local | Default; complex or gradient artwork |
| Qwen4 (llama.cpp GGUF) | Local | Region planning (director of the hybrid pipeline) |
| Potrace | Local | Flat-ink regions (≤4 flat colors); suggested automatically |
| vtracer | Local | Fallback when the model returns an invalid/empty SVG |
| ERNIE-VL (local vLLM) | Local | Optional secondary vision model |
| OmniSVG | Local | Optional extra engine, if installed |
| Codex CLI | Network (requires login) | Only if you explicitly select it |
| OpenAI API | Network (requires `OPENAI_API_KEY`) | Only if you explicitly select it |

## API (brief)

- `POST /api/jobs` — create a job. Key fields: `file`, `engine`, `transparent`,
  `background`, `exact_regions`, `approved_regions`, `region_source_id`,
  `keep_region_indices`, `region_retry_engine`, `region_retry_engines`
  (per-region engine map for retries).
- `GET /api/jobs/{id}` — job status, region results, similarity score, and
  `mask_quality` metrics.
- `GET /api/health` — health check.

## Testing

From the repository (inside WSL):

```bash
python tools/test_hybrid_masks.py -v        # mask regression suite
python tools/test_engine_hint_cases.py      # per-region engine hint cases
python tools/benchmark_masks.py --hybrid    # frozen benchmark, no inference
python tools/report_results.py              # aggregate historical job results
```

Measured results are documented in [EVALUACION.md](EVALUACION.md) (Spanish).

## Privacy and offline operation

- The server listens only on `127.0.0.1`.
- The server starts with `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, and
  `HF_HUB_DISABLE_TELEMETRY=1`.
- Job data, outputs, and logs stay in `data/`, `outputs/`, and `logs/`, all
  gitignored.
- No credentials or API keys are stored in the code. Network engines require
  your own explicit configuration.

## Project documents

- [README.es.md](README.es.md) — Spanish version
- [RESEARCH.md](RESEARCH.md) — design decisions and rationale
- [ROADMAP.md](ROADMAP.md) — planned and done work
- [CHANGELOG.md](CHANGELOG.md) — release history
- [CONTRIBUTING.md](CONTRIBUTING.md) — how to contribute
- [EVALUACION.md](EVALUACION.md) — measured evaluation results
- [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) — third-party components and licenses

## License

The original code of this project is distributed under the MIT license
(see [LICENSE](LICENSE)). A formal audit of third-party components and model
weights is still pending; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)
for the current verification status of each component.
