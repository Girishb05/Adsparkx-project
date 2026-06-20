"""End-to-end ingestion: load documents -> chunk -> embed -> persist index."""
from __future__ import annotations

from pathlib import Path

from .config import AppConfig
from .document_loader import load_knowledge_base
from .chunking import chunk_sections
from .vector_store import VectorStore


def build_index(config: AppConfig, force: bool = False) -> VectorStore:
    """Build (or load cached) vector index from the knowledge base directory."""
    if not force and VectorStore.exists(config.index_dir):
        return VectorStore.load(config.index_dir)

    sections = load_knowledge_base(config.data_dir)
    chunks = chunk_sections(
        sections,
        chunk_size=config.retrieval.chunk_size_chars,
        overlap=config.retrieval.chunk_overlap_chars,
    )
    store = VectorStore()
    store.build(chunks)
    store.save(config.index_dir)
    return store


def ingestion_report(config: AppConfig) -> dict:
    """Returns stats useful for displaying KB load info to the user."""
    sections = load_knowledge_base(config.data_dir)
    chunks = chunk_sections(
        sections,
        chunk_size=config.retrieval.chunk_size_chars,
        overlap=config.retrieval.chunk_overlap_chars,
    )
    sources = sorted({s.source for s in sections})
    return {
        "num_documents": len(sources),
        "documents": sources,
        "num_sections": len(sections),
        "num_chunks": len(chunks),
    }
