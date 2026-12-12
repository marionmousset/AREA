# server/ — AREA application server

FastAPI application that holds **all the business logic**: authentication, service catalogue, workflow engine and hooks. Web and mobile clients only handle presentation and talk to this server through the HTTP API described by OpenAPI (the contract between clients and server).

## Stack

| Concern | Choice |
|---|---|
| Language / framework | Python, FastAPI |
| Configuration | `pydantic-settings`, read from the environment (`AREA_*`) |
| Persistence | PostgreSQL 17 through SQLAlchemy 2 (`psycopg`), migrations with Alembic |
| Tests / lint | pytest, Schemathesis (OpenAPI contract), ruff |

See `docs/` for the selection documents and the reasons behind each choice.

## Layout

```
server/
├── pyproject.toml
├── .env.example          # versioned template; the real .env is git-ignored
├── Dockerfile
├── app/
│   ├── main.py           # create_app() + lifespan
│   ├── core/config.py    # Settings (pydantic-settings)
│   ├── core/log.py       # logging setup + secret redaction
│   ├── api/              # HTTP only: routing, validation, status codes
│   │   ├── deps.py
│   │   └── v1/           # versioned routers: health, auth, catalog, workflows
│   ├── schemas/          # Pydantic models (API input/output, errors included)
│   ├── models/           # persistence models
│   ├── connectors/       # one module per Service (Actions / REActions)
│   ├── engine/           # workflow execution
│   └── hooks/            # event detection and scheduling
└── tests/
```

Rule: `api/` contains HTTP concerns only. Business logic lives in `connectors/`, `engine/` and `hooks/`, behind abstractions.

## Getting started (local)

Run everything from `server/` (the `.env` file is looked up in the current directory).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

cp .env.example .env        # then edit the values
uvicorn app.main:app --reload --reload-dir app
```

- Interactive API docs: http://localhost:8000/docs
- OpenAPI description: http://localhost:8000/api/v1/openapi.json
- Health check: http://localhost:8000/api/v1/health

The health endpoint checks PostgreSQL and, when configured, SMTP connectivity
without authenticating or sending an email. It responds with HTTP `200` when all
configured dependencies are available and HTTP `503` otherwise. The JSON body
includes the overall `status` and a status for each dependency (for example,
`{"status":"ok","dependencies":{"database":"ok","smtp":"not_configured"}}`).

## Configuration


| Variable | Required | Description |
|---|---|---|
| `AREA_DATABASE_URL` | yes | PostgreSQL DSN. In Docker Compose the host is the service name (`db`), not `localhost` |
| `AREA_SECRET_KEY` | yes | Token signing key. No default on purpose: the app refuses to start without it |
| `AREA_ENVIRONMENT` | no | `dev` (default), `test` or `prod` |
| `AREA_CORS_ORIGINS` | no | Allowed web origins (JSON list) |
| `AREA_WEB_URL` | no | Web frontend URL used after OAuth; defaults to `http://localhost:5173` |
| `AREA_POLL_INTERVAL_SECONDS` | no | Poller interval in seconds; defaults to `30` |
| `AREA_GOOGLE__CLIENT_ID` / `__CLIENT_SECRET` | no | Shared OAuth2 credentials for Google Calendar and Gmail subscriptions |
| `AREA_MICROSOFT__CLIENT_ID` / `__CLIENT_SECRET` | no | OAuth2 credentials for Outlook subscriptions |
| `AREA_GITHUB__CLIENT_ID` / `__CLIENT_SECRET` | no | OAuth2 credentials for GitHub subscriptions |
| `AREA_<PROVIDER>__REDIRECT_URI` | no | Optional callback URI registered with the provider; defaults to `AREA_PUBLIC_API_URL` + `/api/v1/subscriptions/<service>/callback` (leave unset for Google when using both services) |

Authenticated clients can list and disconnect subscriptions at `/api/v1/subscriptions`, and start an OAuth2 authorization at `/api/v1/subscriptions/{service_id}/authorize`. Google Calendar uses the `calendar` service id and requests permission to read and manage events; Gmail uses `gmail` and requests permission to read and send messages. Both use the same Google OAuth client but separate subscriptions and scopes. The callback stores only provider-granted scopes and encrypted tokens. Gmail messages can be listed at `GET /api/v1/gmail/messages` (Gmail search syntax is accepted in the optional `query` parameter, with pagination); each result includes its sender address, subject, and plain-text body (HTML body when no plain-text part exists). Messages can be sent at `POST /api/v1/gmail/messages/send` using `{ "to": "...", "subject": "...", "body": "..." }`. These routes require an authenticated AREA user with Gmail connected. Hooks should obtain delegated credentials through `app.hooks.oauth_tokens.get_hook_access_token`; it refreshes credentials close to expiry and the caller commits the database transaction. Keep `AREA_SECRET_KEY` stable: it also encrypts stored provider tokens.

Authenticated clients can create, list, retrieve, patch and delete their workflows at
`/api/v1/workflows`. Creation and patching validate the workflow structure, node types,
parameters and references before storing the definition. A workflow is always scoped to
the authenticated user.

`GET /api/v1/catalog` returns the services, actions and reactions from the server's
node registry. Each node includes its JSON Schema parameters and publishable outputs;
OAuth-backed services are marked with `requires_oauth`.

Docker Compose runs a separate `poller` service. It reads enabled workflows every
`AREA_POLL_INTERVAL_SECONDS`, dispatches Gmail and Calendar triggers to their observers,
and calls `run_workflow` for each event that has not already been seen by that workflow.



The OpenAPI contract test must fail whenever the implementation and the description disagree.

## Logging

`configure_logging()` (called in `create_app()`) sends every log line, uvicorn's included, through a formatter that redacts secrets: known values from the settings, credentials in URLs, `Bearer` tokens and `key=value` pairs with sensitive keys (`password`, `token`, `secret`, `api_key`, `authorization`). Use the standard `logging.getLogger(__name__)`: nothing else to do. A new secret setting must be added to the list in `configure_logging()`.

## Test

Test are started by CI on every pull request using ruff. To avoid easy fixable errors, start ```ruff check .``` from the ```server/``` directory to fix fixable errors start ```ruff check . --fix``` and ```ruff format .```. 

# Command to start test:
```
cd server
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```
## Contributing

Adding a Service, Action, REAction or workflow node: see `HOWTOCONTRIBUTE.md` at the repository root.
