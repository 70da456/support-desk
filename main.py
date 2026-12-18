from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.errors import register_error_handlers
from app.api.routes import router
from app.core.config import Settings
from app.core.logging import configure_logging, get_logger
from app.providers.llm import LLMProvider
from app.services.assistant import AssistantService
from app.services.ingest import DocumentStore, IngestService
from app.services.tickets import TicketService


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    settings = Settings()  # fails fast here if .env is wrong
    store = DocumentStore()
    tickets = TicketService()
    app.state.ingest = IngestService(settings, store)
    app.state.tickets = tickets
    app.state.assistant = AssistantService(LLMProvider(settings), store, tickets)
    get_logger("app").info("started", model=settings.openai_model)
    yield


app = FastAPI(title="Support Desk", lifespan=lifespan)
register_error_handlers(app)
app.include_router(router)
