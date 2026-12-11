# Security notes

This is a student demonstration, not a production legal/compliance service. Do not upload confidential, privileged, regulated, or personal documents to a public deployment.

## Controls included

- No hosted embedding API or API key is required. Embeddings are computed locally with Sentence Transformers.
- Uploaded file bytes are processed in memory by the app; this demo does not intentionally write uploaded PDFs to disk or persist them between sessions.
- `.env`, Streamlit secrets, local virtual environments, generated reports, and local upload folders are excluded by `.gitignore`.
- `.env.example` contains configuration names and safe example values only. Never place passwords, tokens, API keys, or private URLs in it.
- The Docker image runs as a non-root user and excludes local secrets through `.dockerignore`.
- File type is restricted in the UI to PDF and TXT; Streamlit's upload-size limit is configured to 20 MB.
- Ollama is optional and defaults to a local endpoint. If configured to a remote endpoint, retrieved document text is sent to that endpoint; use only an approved trusted endpoint.

## Before real deployment

1. Require authentication and authorization; this demo has no user login or role-based access control.
2. Add per-user document isolation, encrypted storage, retention/deletion controls, audit logs, and malware scanning.
3. Use HTTPS, restrictive network rules, dependency scanning, and patched base images.
4. Keep secrets in the deployment platform's secret manager; do not commit `.env` or `secrets.toml`.
5. Review data-processing terms before enabling any remote LLM or hosting confidential documents.
6. Add OCR safely for scanned PDFs and validate PDF parsing against malformed files.
7. Conduct security and privacy review before using real HR, legal, vendor, or employee data.

## Environment variables

See `.env.example`. These variables tune the retrieval threshold, top-k count, chunking, optional Ollama endpoint/model, and upload-size guidance. They are configuration values, not credentials.
