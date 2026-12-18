from typing import Annotated

from fastapi import APIRouter, Depends, UploadFile

from app.api.deps import get_assistant, get_ingest, get_tickets
from app.api.schemas import ChatRequest, ChatResponse, DocumentOut, ErrorResponse, TicketOut
from app.core.config import Settings
from app.services.assistant import AssistantService
from app.services.ingest import IngestService
from app.services.tickets import TicketService

router = APIRouter()
ERRORS = {"model": ErrorResponse}


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.post(
    "/documents",
    response_model=DocumentOut,
    status_code=201,
    responses={400: ERRORS, 413: ERRORS, 415: ERRORS, 422: ERRORS},
)
async def upload_document(file: UploadFile, ingest: Annotated[IngestService, Depends(get_ingest)]):
    # read at most limit+1 bytes so huge uploads are never fully loaded
    limit = ingest._settings.max_upload_bytes
    data = await file.read(limit + 1)
    return ingest.ingest(file.filename or "unnamed", data)


@router.get("/documents", response_model=list[DocumentOut])
async def list_documents(ingest: Annotated[IngestService, Depends(get_ingest)]):
    return ingest.list_documents()


@router.post("/chat", response_model=ChatResponse, responses={422: ERRORS, 503: ERRORS})
async def chat(body: ChatRequest, assistant: Annotated[AssistantService, Depends(get_assistant)]):
    return await assistant.answer(body.message)


@router.get("/tickets", response_model=list[TicketOut])
async def list_tickets(tickets: Annotated[TicketService, Depends(get_tickets)]):
    return tickets.list()
