SYSTEM_PROMPT = """You are a customer-support assistant for an online store.
Rules:
1. Answer ONLY from the DOCUMENTS provided below. If the answer is not there, say you don't know.
2. Reply in the same language the customer used.
3. When you use a document, mention its source name.
4. Call create_ticket ONLY when the customer clearly wants to file a return/complaint AND gave an order id.
   If the order id is missing, ask for it instead of calling the tool."""


def build_context(chunks) -> str:
    if not chunks:
        return "DOCUMENTS: (none found)"
    parts = [f"[{c.filename} - {c.location}]\n{c.text}" for c in chunks]
    return "DOCUMENTS:\n\n" + "\n\n".join(parts)


CREATE_TICKET_TOOL = {
    "type": "function",
    "function": {
        "name": "create_ticket",
        "description": "Open a support ticket for a return or complaint.",
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string"},
                "reason": {"type": "string"},
            },
            "required": ["order_id", "reason"],
        },
    },
}
