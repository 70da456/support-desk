import io
import re
import uuid
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

from app.core.config import Settings
from app.core.errors import EmptyDocument, FileContentMismatch, FileTooLarge, UnsupportedFileType
from app.core.logging import get_logger

log = get_logger("ingest")

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md"}


@dataclass
class Segment:
    text: str
    location: str  # "page 3" or "section: Refunds"


@dataclass
class Chunk:
    doc_id: str
    filename: str
    location: str
    text: str


def clean_text(text: str) -> str:
    text = text.replace("\x00", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_text(text: str, size: int, overlap: int) -> list[str]:
    if len(text) <= size:
        return [text] if text else []
    step = size - overlap
    return [text[i : i + size] for i in range(0, len(text), step) if text[i : i + size].strip()]


# ---- loaders: one per format, each keeps page / section ----
def load_pdf(data: bytes) -> list[Segment]:
    reader = PdfReader(io.BytesIO(data))
    segments = []
    for number, page in enumerate(reader.pages, start=1):
        text = clean_text(page.extract_text() or "")
        if text:
            segments.append(Segment(text, f"page {number}"))
    return segments


def _decode(data: bytes) -> str:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise FileContentMismatch("File is not valid UTF-8 text.") from exc


def load_text(data: bytes) -> list[Segment]:
    text = clean_text(_decode(data))
    return [Segment(text, "full text")] if text else []


def load_markdown(data: bytes) -> list[Segment]:
    segments, title, buf = [], "intro", []

    def flush():
        text = clean_text("\n".join(buf))
        if text:
            segments.append(Segment(text, f"section: {title}"))

    for line in _decode(data).splitlines():
        if line.startswith("#"):
            flush()
            title, buf = line.lstrip("# ").strip() or "untitled", []
        else:
            buf.append(line)
    flush()
    return segments


LOADERS = {".pdf": load_pdf, ".txt": load_text, ".md": load_markdown}


def check_magic_bytes(ext: str, data: bytes) -> None:
    """Look at the first bytes, don't trust the filename."""
    if ext == ".pdf":
        if not data.startswith(b"%PDF-"):
            raise FileContentMismatch("File says PDF but its content is not a PDF.")
    elif b"\x00" in data[:1024]:
        raise FileContentMismatch("File says text but its content is binary.")


class DocumentStore:
    """In-memory store (good enough for the project; swap for a DB later)."""

    def __init__(self):
        self.docs: dict[str, dict] = {}
        self.chunks: list[Chunk] = []

    def add(self, doc_id: str, filename: str, chunks: list[Chunk]) -> None:
        self.docs[doc_id] = {"id": doc_id, "filename": filename, "chunks": len(chunks)}
        self.chunks.extend(chunks)

    def search(self, query: str, limit: int = 4) -> list[Chunk]:
        words = set(re.findall(r"\w+", query.lower()))
        scored = []
        for chunk in self.chunks:
            score = len(words & set(re.findall(r"\w+", chunk.text.lower())))
            if score:
                scored.append((score, chunk))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [c for _, c in scored[:limit]]


class IngestService:
    def __init__(self, settings: Settings, store: DocumentStore):
        self._settings = settings
        self._store = store
        Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)

    def ingest(self, filename: str, data: bytes) -> dict:
        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise UnsupportedFileType(
                f"'{filename}' is not allowed. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
            )
        if len(data) > self._settings.max_upload_bytes:
            raise FileTooLarge(f"'{filename}' is larger than {self._settings.max_upload_bytes} bytes.")
        check_magic_bytes(ext, data)

        doc_id = uuid.uuid4().hex
        (Path(self._settings.upload_dir) / f"{doc_id}{ext}").write_bytes(data)  # random name on disk

        chunks = [
            Chunk(doc_id, filename, seg.location, piece)
            for seg in LOADERS[ext](data)
            for piece in chunk_text(seg.text, self._settings.chunk_size, self._settings.chunk_overlap)
        ]
        if not chunks:
            raise EmptyDocument(f"'{filename}' has no readable text.")

        self._store.add(doc_id, filename, chunks)
        log.info("document_ingested", doc_id=doc_id, filename=filename, chunks=len(chunks))
        return self._store.docs[doc_id]

    def list_documents(self) -> list[dict]:
        return list(self._store.docs.values())
