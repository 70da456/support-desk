from fastapi import Request

from app.services.assistant import AssistantService
from app.services.ingest import IngestService
from app.services.tickets import TicketService


def get_ingest(request: Request) -> IngestService:
    return request.app.state.ingest


def get_assistant(request: Request) -> AssistantService:
    return request.app.state.assistant


def get_tickets(request: Request) -> TicketService:
    return request.app.state.tickets
