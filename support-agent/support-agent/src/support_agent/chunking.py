"""
Splits loaded document Sections into RAG-ready chunks.

Each chunk carries metadata: source document, section name, and page
number (when available), satisfying the assignment's metadata
requirement.
"""
from __future__ import annotations

from dataclasses import dataclass

from .document_loader import Section


@dataclass
class Chunk:
    chunk_id: str
    text: str
    source: str
    section_name: str
    page: int | None

    def citation(self) -> str:
        if self.page is not None:
            return f"{self.source} (page {self.page}, \u201c{self.section_name}\u201d)"
        return f"{self.source} (\u201c{self.section_name}\u201d)"


def chunk_sections(sections: list[Section], chunk_size: int = 900,
                    overlap: int = 150) -> list[Chunk]:
    """Greedy fixed-size character chunking with overlap, splitting on
    paragraph boundaries where possible to avoid mid-sentence cuts."""
    chunks: list[Chunk] = []
    counter = 0

    for section in sections:
        text = section.text.strip()
        if not text:
            continue

        if len(text) <= chunk_size:
            counter += 1
            chunks.append(Chunk(
                chunk_id=f"chunk_{counter:04d}",
                text=text,
                source=section.source,
                section_name=section.section_name,
                page=section.page,
            ))
            continue

        # Split into paragraphs, then greedily pack into chunk_size windows.
        paragraphs = [p for p in text.split("\n\n") if p.strip()] or [text]
        current = ""
        for para in paragraphs:
            candidate = (current + "\n\n" + para).strip() if current else para
            if len(candidate) > chunk_size and current:
                counter += 1
                chunks.append(Chunk(
                    chunk_id=f"chunk_{counter:04d}",
                    text=current.strip(),
                    source=section.source,
                    section_name=section.section_name,
                    page=section.page,
                ))
                # Start next chunk with overlap tail of previous chunk.
                tail = current[-overlap:] if overlap < len(current) else current
                current = (tail + "\n\n" + para).strip()
            else:
                current = candidate

            # Handle paragraphs longer than chunk_size on their own.
            while len(current) > chunk_size * 1.5:
                counter += 1
                piece = current[:chunk_size]
                chunks.append(Chunk(
                    chunk_id=f"chunk_{counter:04d}",
                    text=piece.strip(),
                    source=section.source,
                    section_name=section.section_name,
                    page=section.page,
                ))
                current = current[chunk_size - overlap:]

        if current.strip():
            counter += 1
            chunks.append(Chunk(
                chunk_id=f"chunk_{counter:04d}",
                text=current.strip(),
                source=section.source,
                section_name=section.section_name,
                page=section.page,
            ))

    return chunks
