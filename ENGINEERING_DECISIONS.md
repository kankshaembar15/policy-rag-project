# Engineering decisions and viva notes

## Why this stack?

| Choice | Reason | Trade-off |
|---|---|---|
| Python | Mature ecosystem for PDF parsing, NLP, embeddings, and rapid prototyping | Runtime and dependency footprint are larger than a small compiled service |
| Streamlit | Fast way to build an upload-and-chat interface in Python without maintaining a separate frontend | Less control than a dedicated React/API architecture |
| PyMuPDF | Extracts selectable PDF text page by page, so page citations can be retained | Scanned/image-only PDFs need OCR |
| Sentence Transformers `all-MiniLM-L6-v2` | Compact local embedding model; no paid embedding API required | Smaller models can miss nuanced legal language; model download is needed initially |
| NumPy cosine similarity | Simple, transparent vector search for a small demo corpus | Brute-force search is not ideal for very large document collections |
| Ollama (optional) | Allows local answer wording without sending context to a hosted LLM | Requires local compute and generated wording still needs evidence validation |

## Why chunking at 500 tokens with 80-token overlap?

A 500-token chunk keeps passages focused while retaining enough surrounding context for policy clauses. An 80-token overlap reduces the chance that a sentence or clause split at a boundary loses important context. These are starting values, not universal optimal settings; evaluate alternatives on the target documents.

## Retrieval flow

1. Extract text from each PDF page and retain its 1-based page number.
2. Tokenize each page and create overlapping chunks.
3. Embed each chunk with the local Sentence Transformer and normalize vectors.
4. Embed the question and rank chunks using dot product (equivalent to cosine similarity for normalized vectors).
5. Apply a similarity threshold and a second lexical-overlap gate.
6. If evidence is weak, abstain with `Not found in document`.
7. Otherwise show the answer with source filename, page number, and a verbatim retrieved passage.

## Important design limitation

Similarity and lexical overlap are retrieval heuristics, not formal proof that a passage entails an answer. Optional LLM wording can still be wrong despite a strict prompt. For a production legal system, add claim-level entailment checks, human review for high-risk answers, calibrated thresholds, adversarial tests, access controls, and comprehensive evaluation.

## Explainable code areas to prepare

- `extract_pdf`: loops through pages and preserves original page numbers.
- `chunk_pages`: uses tokenizer offsets to cut text at token boundaries and applies overlap.
- `load_embedder`: loads and caches the local embedding model.
- `LocalRAG.__init__`: embeds all chunks and stores normalized vectors.
- `LocalRAG.retrieve`: embeds a question, scores chunks, and returns the top-k matches.
- `lexical_support`: checks whether key question terms occur in the retrieved passage.
- `answer_question`: decides whether evidence is strong enough to answer or abstain.
- UI source panel: displays only retrieved source chunks and their page metadata.

## Improvements we would make next

1. Replace brute-force NumPy search with FAISS or a persistent vector database for larger corpora.
2. Add OCR for scanned PDFs and layout-aware parsing for tables.
3. Add document-level access control, authentication, audit logging, and deletion/retention policies.
4. Use a reranker and claim-level citation verification to improve precision.
5. Expand the evaluation set with paraphrases, ambiguous questions, multi-page answers, and adversarial out-of-scope questions; report precision, recall, abstention accuracy, and citation correctness.
