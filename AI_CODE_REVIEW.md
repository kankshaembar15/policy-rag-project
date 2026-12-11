# AI-assisted code review and ownership notes

AI tools may help draft boilerplate and explain library APIs, but the submitted code must be reviewed, tested, and understood by the student. This document records the intended review approach; do not claim code is fully understood until you can explain it independently.

## Core logic to understand

1. PDF extraction and page metadata (`extract_pdf`).
2. Token-based chunking and overlap (`chunk_pages`).
3. Local embedding generation (`load_embedder`, `LocalRAG`).
4. Vector similarity ranking (`retrieve`).
5. Evidence gating and abstention (`lexical_support`, `answer_question`).
6. Verbatim citation construction and UI display.

## Example improvements you can justify

- Add OCR because ordinary PDF text extraction cannot read scanned page images.
- Add FAISS/vector database because NumPy's full matrix comparison scales linearly with the number of chunks.
- Add a reranker because embedding similarity can retrieve topically similar but non-answering passages.
- Add claim-to-quote verification because a model can produce an unsupported sentence even when citations are attached.
- Add authentication and document-level permissions because a multi-user deployment must prevent cross-user data leakage.

## Suggested evaluator explanation

"I used AI assistance to accelerate boilerplate and implementation, but I reviewed the pipeline and can explain the core retrieval logic: the document is split into overlapping chunks, each chunk is converted into a normalized embedding, the question is embedded in the same vector space, and cosine similarity ranks candidate passages. A threshold and lexical evidence check make the system abstain when support is weak. I would improve it with OCR, reranking, claim-level citation verification, and access control."

Only use this explanation if you have practised and can explain each step and answer follow-up questions.
