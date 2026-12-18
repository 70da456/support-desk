import uuid
from datetime import datetime, timezone

from app.core.logging import get_logger

log = get_logger("tickets")


class TicketService:
    def __init__(self):
        self._tickets: dict[str, dict] = {}

    def create(self, order_id: str, reason: str) -> dict:
        ticket = {
            "id": f"T-{uuid.uuid4().hex[:8]}",
            "order_id": order_id,
            "reason": reason,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._tickets[ticket["id"]] = ticket
        log.info("ticket_created", ticket_id=ticket["id"], order_id=order_id)
        return ticket

    def list(self) -> list[dict]:
        return list(self._tickets.values())
