"""
RAG Engine for Astrix – Load, chunk, embed, and search PDF books.

Usage:
    1. Place PDFs in data/books/
    2. On first run, the engine indexes them into a local vector store (data/rag_index/)
    3. At query time, retrieve top-k relevant chunks and inject as context into the prompt

Requires: pip install PyPDF2 sentence-transformers numpy
"""

import os
import json
import logging
import hashlib
import re
from typing import List, Dict, Optional, Tuple

logger = logging.getLogger("astro.rag")

BOOKS_DIR = os.path.join(os.path.dirname(__file__), "data", "books")
INDEX_DIR = os.path.join(os.path.dirname(__file__), "data", "rag_index")
CHUNK_SIZE = 800        # characters per chunk
CHUNK_OVERLAP = 150     # overlap between chunks
TOP_K = 5               # number of chunks to retrieve

# ── Lazy imports ────────────────────────────────────────────────
_embedder = None
_index_loaded = False
_chunks: List[Dict] = []          # {"text": str, "source": str, "page": int}
_embeddings = None                # numpy array of shape (N, dim)


def _get_embedder():
    """Lazy-load the sentence transformer model."""
    global _embedder
    if _embedder is None:
        try:
            from sentence_transformers import SentenceTransformer
            _embedder = SentenceTransformer("all-MiniLM-L6-v2")
            logger.info("RAG embedder loaded: all-MiniLM-L6-v2")
        except ImportError:
            logger.warning("sentence-transformers not installed. RAG will use keyword fallback.")
            _embedder = "FALLBACK"
    return _embedder


def _extract_text_from_pdf(path: str) -> List[Tuple[int, str]]:
    """Extract text from each page of a PDF. Returns [(page_num, text), ...]"""
    try:
        from PyPDF2 import PdfReader
        reader = PdfReader(path)
        pages = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            text = re.sub(r'\s+', ' ', text).strip()
            if len(text) > 30:   # skip nearly empty pages
                pages.append((i + 1, text))
        return pages
    except ImportError:
        logger.error("PyPDF2 not installed. Run: pip install PyPDF2")
        return []
    except Exception as e:
        logger.error(f"Error reading PDF {path}: {e}")
        return []


def _chunk_text(text: str, source: str, page: int) -> List[Dict]:
    """Split text into overlapping chunks."""
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        chunk_text = text[start:end]
        if len(chunk_text.strip()) > 50:
            chunks.append({
                "text": chunk_text.strip(),
                "source": source,
                "page": page,
            })
        start += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks


def _file_hash(path: str) -> str:
    """Content hash for change detection."""
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _tokenize(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-zA-Z]{3,}", (text or "").lower())}


def build_index(force: bool = False) -> int:
    """
    Index all PDFs in data/books.
    Returns the number of chunks indexed.
    """
    global _chunks, _embeddings, _index_loaded
    import numpy as np

    os.makedirs(BOOKS_DIR, exist_ok=True)
    os.makedirs(INDEX_DIR, exist_ok=True)

    pdfs = [f for f in os.listdir(BOOKS_DIR) if f.lower().endswith('.pdf')]
    if not pdfs:
        logger.info("No PDFs found in data/books/")
        _index_loaded = True
        return 0

    # Check if index already exists
    meta_path = os.path.join(INDEX_DIR, "meta.json")
    chunks_path = os.path.join(INDEX_DIR, "chunks.json")
    embeds_path = os.path.join(INDEX_DIR, "embeddings.npy")

    if not force and os.path.exists(meta_path):
        try:
            with open(meta_path, 'r') as f:
                meta = json.load(f)
            current_hashes = {pdf: _file_hash(os.path.join(BOOKS_DIR, pdf)) for pdf in pdfs}
            if meta.get("hashes") == current_hashes:
                # Load cached index
                with open(chunks_path, 'r', encoding='utf-8') as f:
                    _chunks = json.load(f)
                _embeddings = np.load(embeds_path)
                _index_loaded = True
                logger.info(f"RAG index loaded from cache: {len(_chunks)} chunks from {len(pdfs)} books")
                return len(_chunks)
        except Exception as e:
            logger.warning(f"Cache load failed, rebuilding: {e}")

    # Build fresh
    logger.info(f"Building RAG index from {len(pdfs)} PDFs...")
    all_chunks = []
    for pdf in pdfs:
        path = os.path.join(BOOKS_DIR, pdf)
        pages = _extract_text_from_pdf(path)
        for page_num, text in pages:
            all_chunks.extend(_chunk_text(text, pdf, page_num))

    if not all_chunks:
        logger.warning("No text extracted from PDFs")
        _index_loaded = True
        return 0

    _chunks = all_chunks

    # Embed
    embedder = _get_embedder()
    if embedder != "FALLBACK":
        texts = [c["text"] for c in _chunks]
        _embeddings = embedder.encode(texts, show_progress_bar=True, convert_to_numpy=True)
        # Save
        np.save(embeds_path, _embeddings)
    else:
        _embeddings = None

    # Save chunks
    with open(chunks_path, 'w', encoding='utf-8') as f:
        json.dump(_chunks, f, ensure_ascii=False)

    # Save meta
    hashes = {pdf: _file_hash(os.path.join(BOOKS_DIR, pdf)) for pdf in pdfs}
    with open(meta_path, 'w') as f:
        json.dump({"hashes": hashes, "total_chunks": len(_chunks)}, f)

    _index_loaded = True
    logger.info(f"RAG index built: {len(_chunks)} chunks from {len(pdfs)} PDFs")
    return len(_chunks)


def _keyword_search(query: str, top_k: int = TOP_K) -> List[Dict]:
    """Fallback keyword-based search when embeddings aren't available."""
    query_words = _tokenize(query)
    scored = []
    for chunk in _chunks:
        chunk_words = _tokenize(chunk["text"])
        score = len(query_words.intersection(chunk_words))
        if score > 0:
            scored.append((score, chunk))
    scored.sort(key=lambda x: -x[0])
    return [s[1] for s in scored[:top_k]]


def search(query: str, top_k: int = TOP_K) -> List[Dict]:
    """
    Search the RAG index for chunks relevant to the query.
    Returns list of dicts with keys: text, source, page, score
    """
    global _index_loaded
    import numpy as np

    if not _index_loaded:
        build_index()

    if not _chunks:
        return []

    embedder = _get_embedder()

    if embedder == "FALLBACK" or _embeddings is None:
        return _keyword_search(query, top_k)

    # Semantic search
    query_emb = embedder.encode([query], convert_to_numpy=True)
    # Cosine similarity
    norms = np.linalg.norm(_embeddings, axis=1, keepdims=True)
    norms[norms == 0] = 1
    normalized = _embeddings / norms
    q_norm = query_emb / (np.linalg.norm(query_emb) or 1)
    scores = (normalized @ q_norm.T).flatten()

    top_indices = np.argsort(scores)[-top_k:][::-1]
    results = []
    for idx in top_indices:
        if scores[idx] > 0.15:  # relevance threshold
            results.append({
                **_chunks[idx],
                "score": float(scores[idx]),
            })
    return results


def get_context_for_prompt(query: str, max_chars: int = 3000) -> str:
    """
    Get RAG context formatted for injection into an AI prompt.
    Returns a string of relevant book excerpts.
    """
    results = search(query)
    if not results:
        return ""

    context_parts = []
    total = 0
    for r in results:
        text = r["text"]
        if total + len(text) > max_chars:
            break
        source = r["source"].replace('.pdf', '')
        context_parts.append(f"[From \"{source}\", p.{r['page']}]:\n{text}")
        total += len(text)

    if context_parts:
        return (
            "\n\n--- REFERENCE KNOWLEDGE FROM ASTROLOGY BOOKS ---\n"
            + "\n\n".join(context_parts)
            + "\n--- END REFERENCES ---\n"
        )
    return ""


def get_stats() -> Dict:
    """Get stats about the RAG index."""
    if not _index_loaded:
        build_index()

    pdfs = []
    if os.path.exists(BOOKS_DIR):
        pdfs = [f for f in os.listdir(BOOKS_DIR) if f.lower().endswith('.pdf')]

    return {
        "books_count": len(pdfs),
        "chunks_count": len(_chunks),
        "has_embeddings": _embeddings is not None,
        "books": pdfs,
    }
