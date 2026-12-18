# Support Desk

A customer-support assistant for an online store. It answers questions **from the store's policy documents** (with sources) and can **open a support ticket** when a customer asks for a return/complaint and gives an order id.

Design details: [docs/RFC.md](docs/RFC.md)

## Run it
```bash
uv sync
cp .env.example .env        # then put your real OPENAI_API_KEY in .env
uv run fastapi dev app/main.py
```
Open http://127.0.0.1:8000/docs

## Try it
```bash
# 1) upload the sample policy
curl -F "file=@data/sample/return_policy.md" http://127.0.0.1:8000/documents

# 2) ask a question
curl -X POST http://127.0.0.1:8000/chat -H "Content-Type: application/json" \
  -d '{"message": "How many days do I have to return an item?"}'

# 3) the model decides to act (opens a ticket)
curl -X POST http://127.0.0.1:8000/chat -H "Content-Type: application/json" \
  -d '{"message": "My order 1234 arrived damaged, please open a complaint"}'

curl http://127.0.0.1:8000/tickets
```

## Tests
```bash
uv run pytest
```

## Structure
```
app/core       settings, logging, domain errors
app/providers  the one LLM client
app/services   ingest, assistant, tickets
app/prompts    system prompt + tool definition
app/api        routes, schemas, deps, error mapping
```
Never commit `.env`. Only `.env.example` is tracked.
