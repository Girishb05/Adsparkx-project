import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from support_agent.document_loader import load_knowledge_base, Section
from support_agent.chunking import chunk_sections
from support_agent.config import AppConfig


def test_load_knowledge_base_finds_all_formats():
    cfg = AppConfig.load()
    sections = load_knowledge_base(cfg.data_dir)
    extensions = {s.source.split(".")[-1] for s in sections}
    assert "md" in extensions
    assert "txt" in extensions
    assert "docx" in extensions
    assert "pdf" in extensions


def test_every_section_has_metadata():
    cfg = AppConfig.load()
    sections = load_knowledge_base(cfg.data_dir)
    for s in sections:
        assert s.source
        assert s.section_name
        assert isinstance(s.text, str)


def test_chunks_carry_source_and_section_metadata():
    sections = [Section(source="test.md", section_name="Intro", page=None, text="hello world " * 50)]
    chunks = chunk_sections(sections, chunk_size=100, overlap=20)
    assert len(chunks) > 1
    for c in chunks:
        assert c.source == "test.md"
        assert c.section_name == "Intro"
        assert c.chunk_id


def test_pdf_chunks_carry_page_number():
    cfg = AppConfig.load()
    sections = load_knowledge_base(cfg.data_dir)
    pdf_sections = [s for s in sections if s.source.endswith(".pdf")]
    assert pdf_sections, "expected at least one PDF in the knowledge base"
    assert all(s.page is not None for s in pdf_sections)


def test_short_section_not_split_unnecessarily():
    sections = [Section(source="x.md", section_name="S", page=None, text="short text")]
    chunks = chunk_sections(sections, chunk_size=900, overlap=150)
    assert len(chunks) == 1
    assert chunks[0].text == "short text"
