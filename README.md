# Policy & Contract Q&A — Citation-Grounded RAG

A local-first Retrieval-Augmented Generation (RAG) demo for policy and contract PDFs. It preserves page numbers, embeds document chunks locally, retrieves evidence, and abstains when retrieval confidence is below a configurable threshold.

## Features

- PDF/TXT upload through a Streamlit interface
- PDF text extraction with PyMuPDF and original page numbers
- ~500-token chunks with 80-token overlap (using the embedding model tokenizer)
- Local sentence-transformer embeddings: `all-MiniLM-L6-v2`
- Cosine-similarity retrieval with a configurable abstention threshold
- Source panel showing the original filename, page number, and verbatim retrieved passage
- Optional local Ollama answer wording; no hosted LLM/API is required
- Extractive fallback when Ollama is disabled or unavailable
- 15-question evaluation: 10 answerable and 5 out-of-scope questions

> Note: The bundled sample files are short text excerpts of public documents, not complete legal documents. They are included to make the demo and evaluation runnable. For real use, upload the original PDF. TXT samples are assigned page 1 because plain text has no page layout.

## Public sample sources

1. GitLab Handbook — GitLab India Private Limited information & benefits: https://handbook.gitlab.com/handbook/entity/india-pvt-ltd/
2. MIT License — Open Source Initiative: https://opensource.org/license/mit/
3. GitHub General Privacy Statement: https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement

## Setup

Python 3.10 or newer is recommended.

```bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
# Optional: copy .env.example to .env and adjust local settings
streamlit run app.py
```

On first run, `sentence-transformers` downloads the embedding model once. After that, embeddings and retrieval run locally.

## Run tests

```bash
pytest -q
```

The dependency-light evidence-gating tests run without downloading the embedding model.

## Run the evaluation

```bash
python evaluate.py
```

The script writes `evaluation_report.json` and prints:
- overall pass rate
- supported answerable questions
- correctly declined out-of-scope questions

The test cases are in `evaluate.py`; edit them to reflect the policies in your own PDFs. The similarity threshold is a tunable operating point, not a universal guarantee. Review false accepts and false declines before using the system for HR/legal/compliance decisions.

## Optional local answer generation with Ollama

Install Ollama separately, pull a model, then enable **Use local Ollama for answer wording** in the sidebar:

```bash
ollama pull llama3.2:3b
ollama serve
```

The prompt instructs the model to answer only from retrieved context and return `NOT FOUND IN DOCUMENT` if the context does not answer the question. Retrieval thresholding runs before generation. The UI citations are generated from retrieved source chunks, not from model-written references.

## Architecture

```text
PDF/TXT upload
    ↓
Text extraction (PDF page metadata preserved)
    ↓
Chunking (~500 tokens, 80-token overlap)
    ↓
Local embeddings (all-MiniLM-L6-v2)
    ↓
Cosine similarity retrieval
    ↓
Confidence threshold / abstention
    ↓
Optional local LLM or extractive fallback
    ↓
Answer + verbatim source passage + page number
```

## Important limitations

- Scanned PDFs need OCR; this demo extracts selectable PDF text only.
- Tables and complex multi-column layouts may need layout-aware extraction.
- A similarity threshold can reduce hallucinations but cannot prove factual entailment. Tune and evaluate it on representative questions.
- The bundled text samples have one synthetic page each; page citations for uploaded PDFs use actual PDF page numbers.
- This is a student project prototype, not a substitute for legal review.


## Engineering, security, and deployment

- [`ENGINEERING_DECISIONS.md`](ENGINEERING_DECISIONS.md): technology choices, chunking rationale, retrieval flow, limitations, and improvements.
- [`AI_CODE_REVIEW.md`](AI_CODE_REVIEW.md): core code sections to understand and explain, plus suggested improvements.
- [`SECURITY.md`](SECURITY.md): secret handling, data handling, security limitations, and production hardening.
- [`DEPLOYMENT.md`](DEPLOYMENT.md): Docker and public GitHub setup instructions.
- `.env.example`: safe configuration template. Copy it to `.env`; never commit `.env`.

## Environment configuration

The app reads optional values from `.env` or the process environment: `RAG_SIMILARITY_THRESHOLD`, `RAG_TOP_K`, `RAG_CHUNK_TOKENS`, `RAG_CHUNK_OVERLAP`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, and `MAX_UPLOAD_MB`. The default chunk size is 500 tokens with 80-token overlap.

## Evaluation caveat

The evaluation script reports the result produced on the machine where it is run. Do not claim an accuracy or X/Y result until `python evaluate.py` has completed successfully; save the generated report with the submission if required.
