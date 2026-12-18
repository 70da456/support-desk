import pytest

from app.core.errors import FileContentMismatch
from app.services.ingest import check_magic_bytes, chunk_text, load_markdown


def test_chunk_size_and_overlap():
    chunks = chunk_text("a" * 2000, size=800, overlap=120)
    assert all(len(c) <= 800 for c in chunks)
    assert len(chunks) == 3


def test_markdown_keeps_sections():
    segs = load_markdown(b"# Returns\n14 days\n# Refunds\n7 days")
    assert [s.location for s in segs] == ["section: Returns", "section: Refunds"]


def test_fake_pdf_rejected():
    with pytest.raises(FileContentMismatch):
        check_magic_bytes(".pdf", b"just text pretending")
