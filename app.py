from __future__ import annotations
import io
import os
import re
from dataclasses import dataclass
from typing import List, Optional

import fitz  # PyMuPDF
import numpy as np
import requests
import streamlit as st
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from transformers import AutoTokenizer
from rag_core import lexical_support, should_abstain

load_dotenv()

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
DEFAULT_THRESHOLD = float(os.getenv("RAG_SIMILARITY_THRESHOLD", "0.32"))
TOP_K = int(os.getenv("RAG_TOP_K", "4"))
CHUNK_TOKENS = int(os.getenv("RAG_CHUNK_TOKENS", "500"))
OVERLAP_TOKENS = int(os.getenv("RAG_CHUNK_OVERLAP", "80"))
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "20"))

@dataclass
class Chunk:
    text: str
    source: str
    page: int


def extract_pdf(data: bytes, filename: str) -> List[Chunk]:
    doc = fitz.open(stream=data, filetype="pdf")
    pages = []
    for page_no, page in enumerate(doc, start=1):
        text = page.get_text("text").strip()
        if text:
            pages.append((page_no, text))
    return chunk_pages(pages, filename)


def extract_text(data: bytes, filename: str) -> List[Chunk]:
    text = data.decode("utf-8", errors="ignore").strip()
    return chunk_pages([(1, text)], filename) if text else []


@st.cache_resource(show_spinner="Loading local tokenizer...")
def load_tokenizer():
    return AutoTokenizer.from_pretrained(MODEL_NAME)


def chunk_pages(pages, filename: str) -> List[Chunk]:
    """Split each PDF page into 500 model-token windows with 80-token overlap."""
    chunks = []
    tokenizer = load_tokenizer()
    step = max(1, CHUNK_TOKENS - OVERLAP_TOKENS)
    for page_no, text in pages:
        encoded = tokenizer(text, add_special_tokens=False, return_offsets_mapping=True)
        offsets = encoded.get("offset_mapping", [])
        if not offsets:
            continue
        for start in range(0, len(offsets), step):
            end = min(start + CHUNK_TOKENS, len(offsets))
            char_start = offsets[start][0]
            char_end = offsets[end - 1][1]
            part = text[char_start:char_end].strip()
            if part:
                chunks.append(Chunk(part, filename, page_no))
            if end >= len(offsets):
                break
    return chunks


@st.cache_resource(show_spinner="Loading local embedding model (first run downloads it once)...")
def load_embedder():
    return SentenceTransformer(MODEL_NAME)


class LocalRAG:
    def __init__(self, chunks: List[Chunk], embedder):
        self.chunks = chunks
        self.embedder = embedder
        self.matrix = embedder.encode(
            [c.text for c in chunks], normalize_embeddings=True,
            convert_to_numpy=True, show_progress_bar=False
        ) if chunks else np.empty((0, 384), dtype=np.float32)

    def retrieve(self, question: str, top_k: int = TOP_K):
        if not self.chunks:
            return []
        q = self.embedder.encode([question], normalize_embeddings=True, convert_to_numpy=True)[0]
        scores = self.matrix @ q
        order = np.argsort(scores)[::-1][:top_k]
        return [(self.chunks[int(i)], float(scores[int(i)])) for i in order]


def make_extractive_answer(question: str, evidence: List[Chunk]) -> str:
    """Safe no-LLM fallback: return the strongest source sentence, not invented prose."""
    q_terms = {w.lower() for w in re.findall(r"[a-zA-Z0-9]+", question) if len(w) > 2}
    candidates = []
    for chunk in evidence:
        for sentence in re.split(r"(?<=[.!?])\s+", chunk.text):
            terms = {w.lower() for w in re.findall(r"[a-zA-Z0-9]+", sentence) if len(w) > 2}
            overlap = len(q_terms & terms) / max(1, len(q_terms))
            if len(sentence.strip()) > 25:
                candidates.append((overlap, sentence.strip()))
    candidates.sort(key=lambda x: x[0], reverse=True)
    return candidates[0][1] if candidates and candidates[0][0] > 0 else evidence[0].text[:500]


def ollama_answer(question: str, evidence: List[Chunk], model: str, base_url: str) -> Optional[str]:
    context = "\n\n".join(
        f"[SOURCE {i+1} | {c.source} | page {c.page}]\n{c.text}"
        for i, c in enumerate(evidence)
    )
    prompt = (
        "You answer questions about policy and contract documents. Use ONLY the context below. "
        "Do not use outside knowledge or infer missing terms. If the context does not explicitly "
        "answer the question, output exactly: NOT FOUND IN DOCUMENT. Keep the answer concise.\n\n"
        f"CONTEXT:\n{context}\n\nQUESTION: {question}\nANSWER:"
    )
    try:
        response = requests.post(
            f"{base_url.rstrip('/')}/api/generate",
            json={"model": model, "prompt": prompt, "stream": False, "options": {"temperature": 0}},
            timeout=90,
        )
        response.raise_for_status()
        answer = response.json().get("response", "").strip()
        return answer or None
    except requests.RequestException:
        return None


def answer_question(engine: LocalRAG, question: str, threshold: float, use_ollama: bool,
                    ollama_model: str, ollama_url: str):
    hits = engine.retrieve(question)
    if should_abstain(hits, question, threshold):
        return {"found": False, "answer": "Not found in document", "sources": []}
    selected = [c for c, score in hits if score >= max(threshold - 0.05, 0.0)]
    if not selected:
        selected = [hits[0][0]]
    answer = ollama_answer(question, selected, ollama_model, ollama_url) if use_ollama else None
    if answer is None:
        answer = make_extractive_answer(question, selected)
    if "NOT FOUND IN DOCUMENT" in answer.upper():
        return {"found": False, "answer": "Not found in document", "sources": []}
    # Cite only passages actually retrieved. Quote is copied verbatim from the source chunk.
    citations = []
    for chunk in selected[:3]:
        quote = chunk.text.strip()
        if len(quote) > 700:
            quote = quote[:700].rsplit(" ", 1)[0] + "…"
        citations.append({"source": chunk.source, "page": chunk.page, "quote": quote})
    return {"found": True, "answer": answer, "sources": citations}


st.set_page_config(page_title="Policy & Contract Q&A", page_icon="📄", layout="wide")
st.title("📄 Policy & Contract Q&A")
st.caption("Citation-grounded answers from your documents. Local embeddings; evidence-first retrieval.")

with st.sidebar:
    st.header("Document library")
    uploads = st.file_uploader("Upload PDF or TXT files", type=["pdf", "txt"], accept_multiple_files=True)
    st.divider()
    st.subheader("Retrieval settings")
    threshold = st.slider("Minimum similarity threshold", 0.10, 0.80, DEFAULT_THRESHOLD, 0.01)
    st.caption("Raise this to make the system more conservative. Tune against your own evaluation set.")
    st.divider()
    use_ollama = st.checkbox("Use local Ollama for answer wording", value=False)
    ollama_model = st.text_input("Ollama model", os.getenv("OLLAMA_MODEL", "llama3.2:3b"))
    ollama_url = st.text_input("Ollama URL", os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"))
    if use_ollama:
        st.caption("Ollama is optional. If unavailable, the app falls back to extractive answers.")

if "chunks" not in st.session_state:
    st.session_state.chunks = []
if "engine" not in st.session_state:
    st.session_state.engine = None

if uploads:
    current = []
    errors = []
    for uploaded in uploads:
        if uploaded.size > MAX_UPLOAD_MB * 1024 * 1024:
            errors.append(f"{uploaded.name}: exceeds the {MAX_UPLOAD_MB} MB application limit.")
            continue
        raw = uploaded.getvalue()
        try:
            if uploaded.name.lower().endswith(".pdf"):
                current.extend(extract_pdf(raw, uploaded.name))
            else:
                current.extend(extract_text(raw, uploaded.name))
        except Exception as exc:
            # Show a safe, user-facing error without exposing a traceback in the UI.
            errors.append(f"{uploaded.name}: could not be read ({type(exc).__name__}).")
    for error in errors:
        st.error(error)
    if current:
        st.session_state.chunks = current
        with st.spinner("Embedding document chunks locally..."):
            st.session_state.engine = LocalRAG(current, load_embedder())
        st.success(f"Indexed {len(current)} chunks from {len(uploads)} file(s).")
    elif errors:
        st.info("No new document chunks were indexed. Check the file type and file-size limit.")

if st.session_state.engine is None:
    st.info("Upload one or more PDF/TXT documents in the sidebar to begin.")
else:
    col1, col2 = st.columns([1.35, 1])
    with col1:
        st.subheader("Ask a question")
        question = st.text_area("Question", placeholder="e.g. How many days of annual leave are provided?", height=100)
        ask = st.button("Ask", type="primary", disabled=not question.strip())
    with col2:
        st.subheader("Indexed documents")
        for name in sorted({c.source for c in st.session_state.chunks}):
            count = sum(1 for c in st.session_state.chunks if c.source == name)
            st.write(f"📎 **{name}** — {count} chunks")
        st.caption(f"Total chunks: {len(st.session_state.chunks)}")
    if ask:
        with st.spinner("Retrieving evidence..."):
            result = answer_question(st.session_state.engine, question, threshold, use_ollama, ollama_model, ollama_url)
        st.divider()
        st.subheader("Answer")
        if result["found"]:
            st.success(result["answer"])
            st.subheader("Source passages")
            for i, src in enumerate(result["sources"], start=1):
                with st.expander(f"Source {i} · {src['source']} · page {src['page']}", expanded=True):
                    st.markdown(f"> {src['quote']}")
                    st.caption(f"Citation: {src['source']}, page {src['page']}")
        else:
            st.warning("Not found in document")
            st.caption("No sufficiently relevant supporting passage was retrieved. The system declined to guess.")

st.divider()
st.caption("For legal, HR, or compliance use, verify the cited original document. Similarity thresholds are configurable and should be validated on your corpus.")
