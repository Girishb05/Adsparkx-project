"""
Loads support documents from the knowledge base directory.

Supports: .md, .txt, .docx, .pdf

Each loaded document is split into named *sections* (using markdown
headings, "SECTION N:" markers, or docx headings) so that downstream
chunking can attach a meaningful section name to chunk metadata, as
required by the assignment ("page number or section name").
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader
import docx


@dataclass
class Section:
    source: str          # filename
    section_name: str    # heading / section title
    page: int | None     # page number if known (PDF), else None
    text: str


SUPPORTED_EXTENSIONS = {".md", ".txt", ".docx", ".pdf"}


def load_knowledge_base(data_dir: Path) -> list[Section]:
    """Load every supported file in data_dir and return a flat list of
    Section objects ready for chunking."""
    sections: list[Section] = []
    for path in sorted(Path(data_dir).iterdir()):
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        if path.suffix.lower() in (".md", ".txt"):
            sections.extend(_load_markdown_or_text(path))
        elif path.suffix.lower() == ".docx":
            sections.extend(_load_docx(path))
        elif path.suffix.lower() == ".pdf":
            sections.extend(_load_pdf(path))
    return sections


def _load_markdown_or_text(path: Path) -> list[Section]:
    raw = path.read_text(encoding="utf-8", errors="replace")
    lines = raw.splitlines()

    sections: list[Section] = []
    current_name = "Introduction"
    current_lines: list[str] = []

    heading_md = re.compile(r"^#{1,6}\s+(.*)")
    heading_txt = re.compile(r"^SECTION\s+\d+[:\.]?\s*(.*)", re.IGNORECASE)

    def flush():
        text = "\n".join(current_lines).strip()
        if text:
            sections.append(Section(source=path.name, section_name=current_name,
                                     page=None, text=text))

    for line in lines:
        m_md = heading_md.match(line)
        m_txt = heading_txt.match(line)
        if m_md:
            flush()
            current_name = m_md.group(1).strip() or current_name
            current_lines = []
        elif m_txt:
            flush()
            current_name = m_txt.group(1).strip() or line.strip()
            current_lines = []
        else:
            current_lines.append(line)
    flush()

    if not sections:
        sections.append(Section(source=path.name, section_name="Full Document",
                                 page=None, text=raw.strip()))
    return sections


def _load_docx(path: Path) -> list[Section]:
    document = docx.Document(str(path))
    sections: list[Section] = []
    current_name = "Introduction"
    current_lines: list[str] = []

    def flush():
        text = "\n".join(current_lines).strip()
        if text:
            sections.append(Section(source=path.name, section_name=current_name,
                                     page=None, text=text))

    for para in document.paragraphs:
        style_name = (para.style.name or "").lower()
        text = para.text.strip()
        if not text:
            continue
        if "heading" in style_name or "title" in style_name:
            flush()
            current_name = text
            current_lines = []
        else:
            current_lines.append(text)

    # Tables: append their text content to the most recent section.
    for table in document.tables:
        rows_text = []
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells]
            rows_text.append(" | ".join(cells))
        if rows_text:
            current_lines.append("\n".join(rows_text))

    flush()

    if not sections:
        sections.append(Section(source=path.name, section_name="Full Document",
                                 page=None, text=""))
    return sections


def _load_pdf(path: Path) -> list[Section]:
    reader = PdfReader(str(path))
    sections: list[Section] = []

    heading_pattern = re.compile(r"^\s*(\d+)\.\s+(.{3,80})$")

    for page_idx, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if not text.strip():
            continue

        lines = text.splitlines()
        current_name = f"Page {page_idx}"
        current_lines: list[str] = []
        page_sections: list[Section] = []

        def flush():
            chunk_text = "\n".join(current_lines).strip()
            if chunk_text:
                page_sections.append(Section(source=path.name, section_name=current_name,
                                              page=page_idx, text=chunk_text))

        for line in lines:
            m = heading_pattern.match(line.strip())
            if m:
                flush()
                current_name = line.strip()
                current_lines = []
            else:
                current_lines.append(line)
        flush()

        if not page_sections:
            page_sections.append(Section(source=path.name, section_name=f"Page {page_idx}",
                                          page=page_idx, text=text.strip()))
        sections.extend(page_sections)

    return sections
