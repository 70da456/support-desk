import json

from pydantic import BaseModel, Field, ValidationError

from app.core.logging import get_logger
from app.prompts.templates import CREATE_TICKET_TOOL, SYSTEM_PROMPT, build_context
from app.providers.llm import LLMProvider
from app.services.ingest import DocumentStore
from app.services.tickets import TicketService

log = get_logger("assistant")


class TicketArgs(BaseModel):
    order_id: str = Field(min_length=1, max_length=50)
    reason: str = Field(min_length=1, max_length=500)


class AssistantService:
    def __init__(self, llm: LLMProvider, store: DocumentStore, tickets: TicketService):
        self._llm, self._store, self._tickets = llm, store, tickets

    async def answer(self, question: str) -> dict:
        chunks = self._store.search(question)
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT + "\n\n" + build_context(chunks)},
            {"role": "user", "content": question},
        ]
        reply = await self._llm.chat(messages, tools=[CREATE_TICKET_TOOL])
        ticket_id = None

        if reply.tool_calls:
            call = reply.tool_calls[0]
            try:
                args = TicketArgs.model_validate(json.loads(call.function.arguments))
                ticket = self._tickets.create(args.order_id, args.reason)  # the ACTION is code, not the model
                ticket_id = ticket["id"]
                result = {"status": "created", "ticket_id": ticket_id}
            except (ValidationError, json.JSONDecodeError):
                result = {"status": "error", "message": "invalid arguments"}
            messages.append(reply.model_dump(exclude_none=True))
            messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result)})
            reply = await self._llm.chat(messages)

        log.info("chat_answered", sources=len(chunks), ticket_id=ticket_id)
        return {
            "answer": reply.content or "",
            "sources": [{"filename": c.filename, "location": c.location} for c in chunks],
            "ticket_id": ticket_id,
        }
