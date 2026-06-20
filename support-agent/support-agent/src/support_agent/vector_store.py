"""
A lightweight vector store backed by TF-IDF embeddings + cosine
similarity (scikit-learn). This avoids heavyweight ML dependencies
(no GPU/torch downloads needed) while still implementing a genuine
embed -> store -> retrieve RAG pipeline with persistence to disk.

The store is intentionally abstracted behind embed_query/search so the
embedding backend (e.g. a hosted embeddings API) could be swapped in
later without touching calling code.
"""
from __future__ import annotations

import json
import pickle
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .chunking import Chunk


@dataclass
class RetrievalResult:
    chunk: Chunk
    score: float


class VectorStore:
    """TF-IDF vector store with persistence."""

    def __init__(self) -> None:
        self.vectorizer: TfidfVectorizer | None = None
        self.matrix = None  # sparse matrix, shape (n_chunks, n_features)
        self.chunks: list[Chunk] = []

    # ---- Build ----------------------------------------------------
    def build(self, chunks: list[Chunk]) -> None:
        self.chunks = chunks
        texts = [c.text for c in chunks]
        self.vectorizer = TfidfVectorizer(
            lowercase=True,
            stop_words="english",
            ngram_range=(1, 2),
            max_df=0.95,
            min_df=1,
        )
        self.matrix = self.vectorizer.fit_transform(texts)

    # ---- Query ------------------------------------------------------
    def search(self, query: str, top_k: int = 4) -> list[RetrievalResult]:
        if self.vectorizer is None or self.matrix is None or not self.chunks:
            return []
        query_vec = self.vectorizer.transform([query])
        sims = cosine_similarity(query_vec, self.matrix).flatten()
        top_indices = np.argsort(sims)[::-1][:top_k]
        results = [
            RetrievalResult(chunk=self.chunks[i], score=float(sims[i]))
            for i in top_indices
        ]
        return results

    # ---- Persistence -------------------------------------------------
    def save(self, index_dir: Path) -> None:
        index_dir = Path(index_dir)
        index_dir.mkdir(parents=True, exist_ok=True)
        with open(index_dir / "vectorizer.pkl", "wb") as f:
            pickle.dump(self.vectorizer, f)
        with open(index_dir / "matrix.pkl", "wb") as f:
            pickle.dump(self.matrix, f)
        chunks_serializable = [
            {
                "chunk_id": c.chunk_id,
                "text": c.text,
                "source": c.source,
                "section_name": c.section_name,
                "page": c.page,
            }
            for c in self.chunks
        ]
        with open(index_dir / "chunks.json", "w") as f:
            json.dump(chunks_serializable, f, indent=2)

    @classmethod
    def load(cls, index_dir: Path) -> "VectorStore":
        index_dir = Path(index_dir)
        store = cls()
        with open(index_dir / "vectorizer.pkl", "rb") as f:
            store.vectorizer = pickle.load(f)
        with open(index_dir / "matrix.pkl", "rb") as f:
            store.matrix = pickle.load(f)
        with open(index_dir / "chunks.json") as f:
            raw_chunks = json.load(f)
        store.chunks = [Chunk(**c) for c in raw_chunks]
        return store

    @staticmethod
    def exists(index_dir: Path) -> bool:
        index_dir = Path(index_dir)
        return all((index_dir / name).exists() for name in
                   ("vectorizer.pkl", "matrix.pkl", "chunks.json"))
