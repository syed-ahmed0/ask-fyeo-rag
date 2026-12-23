# AskFYEO — student-services RAG assistant

**[▶ Launch the live interactive demo](https://syed-ahmed0.github.io/ask-fyeo-rag/)** · No login, local setup, or model download required.

**Try it in under a minute:** Select a sample enrolment or co-op question, click Ask, then inspect its ranked FAQ evidence. Try an unrelated question to see how the system abstains. The public demo performs browser-based FAQ retrieval, not LLM generation; optional local generation is documented below.

A portfolio reconstruction of a 2024 student-support chatbot experiment at Toronto Metropolitan University's First-Year Engineering Office (FYEO). It demonstrates retrieval-augmented generation (RAG) using a fictional student-services knowledge base, a transparent browser demonstration, and an optional local language model.

**This is an independent demonstration, not an official TMU service.** All 16 FAQ passages are synthetic; the original office data, chat sessions, credentials, and model files are excluded. Do not use this demo for real academic decisions.

## Overview

The original project explored an alternative to manually finding answers to recurring student inquiries. In June 2024, the prototype experimented with quantized OpenHermes 2.5 Mistral 7B models, configurable embeddings, Chroma, and local inference. This refresh makes the retrieval pipeline and its limitations inspectable without requiring large model downloads or a paid API.

| Component | Implementation |
|---|---|
| Browser demo | HTML, CSS, JavaScript, BM25 retrieval |
| Local API | Python, FastAPI |
| Local generation | OpenAI-compatible llama.cpp server (optional) |
| Semantic retrieval | Local BGE embeddings + Chroma (optional; experimental) |
| Evaluation | 40 development questions, Python and Node.js tests |

## Demo

[Open the hosted browser demo](https://syed-ahmed0.github.io/ask-fyeo-rag/) or run it locally using the instructions below.

The browser demo is contained in [web/](web/). It retrieves existing FAQ text and shows ranked supporting passages, matched score, and retrieval time. **It does not generate text with an LLM.** The local API adds an optional grounded generation pipeline.

To open the browser demo locally, from the repository root:

```bash
python -m http.server 4173 --bind 127.0.0.1 --directory web
```

Visit http://127.0.0.1:4173/ while that process is running.

## Architecture

```mermaid
flowchart LR
    Q[Student question] --> R[Rank FAQ passages]
    D[(Synthetic FAQ)] --> R
    R --> T{Relevant evidence?}
    T -->|No| A[Abstain]
    T -->|Yes| M{Local model configured?}
    M -->|No| E[Return top FAQ passage]
    M -->|Yes| G[Local LLM with evidence in prompt]
    G --> O[Answer and retrieved sources]
    E --> O
    A --> O
```

The default retrieval uses BM25 with a title/keyword relevance bonus, light normalization, and minimum score and query-coverage thresholds. The local generator receives retrieved passages directly in its prompt. If inference fails, the API returns the top passage instead, with an explicit fallback notice. Retrieval scores are ranking signals, not probabilities or confidence estimates.

## Evaluation

Measured on the included **development** dataset (32 answerable and 8 unsupported questions):

| Metric | Result |
|---|---:|
| Top-1 retrieval | 30/32 (93.75%) |
| Recall@3 | 31/32 (96.88%) |
| MRR@3 | 0.9531 |
| Unsupported-question abstention | 8/8 (100%) |

See [evaluation notes](docs/evaluation.md) for failures, test commands, and limitations. These are retrieval results on a small curated synthetic dataset, not a measure of real-world chatbot accuracy or LLM answer quality.

## Run the local API

Use Python 3.11 or 3.12. On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn server.main:app --host 127.0.0.1 --port 8000
```

Then open http://127.0.0.1:8000/?mode=api. The API provides `GET /api/health` and `POST /api/ask`; interactive API docs are available at http://127.0.0.1:8000/docs.

### Optional: run a real language model

1. Download a compatible GGUF model separately and put it in an ignored local `models/` directory. The historical prototype tested Q2_K, Q3_K_M, and Q4_K_M versions of [OpenHermes 2.5 Mistral 7B](https://huggingface.co/TheBloke/OpenHermes-2.5-Mistral-7B-GGUF). Review its separate model license.
2. Install a suitable [llama.cpp server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) build for your machine.
3. Start the model server in a terminal, adjusting the filename and context size to your model/hardware:

```powershell
llama-server -m models/openhermes-2.5-mistral-7b.Q3_K_M.gguf --host 127.0.0.1 --port 8080 -c 4096 --alias local-model
```

4. In the API terminal, set the endpoint and restart Uvicorn:

```powershell
$env:ASKFYEO_LLM_URL = "http://127.0.0.1:8080/v1"
$env:ASKFYEO_MODEL = "local-model"
python -m uvicorn server.main:app --host 127.0.0.1 --port 8000
```

The generator only accepts loopback HTTP endpoints. Model weights are not bundled. The API's local generation path is tested with mocked responses; real inference latency and answer quality have not been measured for this refresh.

### Optional: semantic retrieval

Install `requirements-semantic.txt`, download a compatible English BGE sentence-transformer model to a local directory, and set `ASKFYEO_EMBEDDING_MODEL` to that folder before starting the API. The optional index uses normalized embeddings and Chroma cosine similarity. The default evaluation is for BM25 only; this semantic integration requires local model testing.

### Reproduce the tests and benchmark

```bash
python -m unittest discover -s tests -p 'test_*.py'
npm test
python -m scripts.evaluate
```

With the local model server running:

```bash
python -m scripts.benchmark --model-label Q3_K_M --runs 3 --out results/q3.json
```

The benchmark measures actual completion request latency and logs token counts and generation rate when the model server reports them. Repeat with other quantizations on identical hardware/settings. No placeholder performance claims are included.

## Project history and attribution

The 2024 Python prototype was adapted from [Leon Sander's Local Multimodal AI Chat](https://github.com/Leon-Sander/Local-Multimodal-AI-Chat), licensed GPL-3.0. The historical FYEO adaptations explored a student-support knowledge base, locally hosted quantized models, and retrieval. This repository is a new, independently written portfolio reconstruction of that workflow, not a snapshot of the internal deployment or a claim of sole authorship of the original upstream framework.

- Historical prototype: Streamlit, LangChain, CTransformers, GGUF, Chroma, SQLite chat history.
- Portfolio reconstruction: browser-based evidence inspection, FastAPI, reproducible tests, optional llama.cpp and Chroma paths.

The reconstruction does not persist conversations to a database and requests are single-turn. No authentication or production monitoring is provided.

Licensed under the GNU General Public License v3.0; see [LICENSE](LICENSE).
