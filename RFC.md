# RFC: Support Desk – store customer-support assistant

## Problem
Customers ask the same questions about returns, refunds and damaged items. Answers live in policy documents, and opening a return/complaint ticket is a manual step. Agents waste time on repeated questions.

## Goals
- Answer customer questions **only from the store's policy documents**, with the source shown.
- Let the assistant open a support ticket when the customer clearly asks for a return/complaint and gives an order id.
- Accept new policy documents safely (PDF, TXT, MD).

## Non-goals
- No payments, refunds execution or order-status lookup.
- No user accounts / authentication.
- No vector database or embeddings (keyword search is enough for v1).
- No long-term chat memory.

## Requirements
| # | Requirement | Source |
|---|---|---|
| R1 | Answer questions using uploaded documents and cite the file + page/section | Course sheet S1 (use documents) |
| R2 | The model must not invent policy; if unknown, say so | Course sheet S1 (4 attempts: where each failed) |
| R3 | Opening a ticket is done by our code, after validating the arguments | Course sheet rule: "action the model can't do alone" |
| R4 | Upload accepts only pdf/txt/md, size limit, random disk name, magic-bytes check | Course sheet S4 |
| R5 | Every error has one JSON shape | Course sheet S3 |
| R6 | Settings validated at startup; logs via structlog | Course sheet S2 |

## Constraints (who can be hurt)
- **Customers** get wrong policy answers if the model hallucinates -> answer only from documents, show sources.
- **The store** is harmed if a malicious file is uploaded -> allowlist, size limit, magic bytes, random filename.
- **The store** is harmed if the API key leaks -> `.env` is git-ignored, only `.env.example` is committed.
- **Customers** can get fake tickets if the model passes bad arguments -> pydantic validation before creating a ticket.

## Architecture
Calls go one way: `api -> services -> providers / prompts -> core`.
- `core`: settings, logging, domain errors
- `providers`: `LLMProvider` (one OpenAI client, one timeout)
- `services`: ingest, assistant, tickets
- `prompts`: system prompt + `create_ticket` tool definition
- `api`: routes, schemas, dependencies, error-to-HTTP mapping (`api/errors.py`)

Services are built once in `lifespan` and reach routes through `Depends`.

## API contract
| Endpoint | Method | Success | Possible errors |
|---|---|---|---|
| `/health` | GET | 200 | - |
| `/documents` | POST | 201 | 400 content doesn't match type, 413 too large, 415 type not allowed, 422 empty / bad input |
| `/documents` | GET | 200 | - |
| `/chat` | POST | 200 | 422 bad input, 503 LLM unavailable |
| `/tickets` | GET | 200 | - |

Error shape (always): `{"error": {"code": "...", "message": "..."}}`

## Chunking
800 characters per chunk, 120 overlap. Each chunk keeps filename and page/section.

## Open questions
- Replace keyword search with embeddings?
- Persist documents and tickets in a database?
