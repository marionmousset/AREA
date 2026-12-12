# How to contribute

Rules every group member follows. A PR that breaks them is not merged.

## Branches

Never commit on `main`: every change goes through a pull request.

Name: `<scope>/<short-description>`, lowercase, words separated by `-`.
The scope is the part of the project the branch works on, the same as the issue's label:

`db`, `api`, `auth`, `engine`, `service`, `web`, `mobile`, `infra`, `ci`, `security`, `ai`, `docs`

Examples: `db/seed-script`, `engine/about-json`, `docs/persistence`.

One branch = one issue. Delete the branch once merged.

## Commits

[Conventional Commits](https://www.conventionalcommits.org/): `<type>(<scope>): <summary>`.
The scope is the same as the branch's.

| Type | For |
|---|---|
| `feat` | a new feature |
| `fix` | a bug fix |
| `docs` | documentation only |
| `test` | tests only |
| `refactor` | code change with no behaviour change |
| `chore` | tooling, dependencies, config |
| `ci` | CI workflows |

```
feat(db): seed script for services catalogue and first admin
fix(db): store Role enum values instead of member names
```

## Pull requests

- Fill in the template: what, why, how to test, and the checklist.
- Link the issue with `Closes #<number>` in the description: it closes the issue on merge
  and moves it to *Done* in the GitHub Project. Use one `Closes` line per issue.
- CI must be green before merging.
- At least one other member reviews before merging.

## HOW TO ADD A NODE

Overview:

1. Add the service (new service only)
2. Connect it to OAuth (services with user accounts only)
3. Write the code that talks to the service's API
4. Write the node class
5. Register it in `ALL_NODES`
6. Test it
7. Check and open the PR

### 1. Add the service

> **Skip if** the service is already in `SERVICE_IDS` in `server/app/seed.py`.

1. Add the service id to `SERVICE_IDS` in `server/app/seed.py`.
2. From `server/`, run `python -m app.seed` to insert it in the `services` table.

A service without OAuth (e.g. weather) needs nothing more: go to step 3.

> Example to read: `SERVICE_IDS` in `server/app/seed.py`.

### 2. Connect it to OAuth

> **Skip if** the user does not need to connect an account (e.g. weather), or if
> the service already appears in `Settings.oauth_provider()` in `server/app/core/config.py`.

Everything happens in `server/app/core/config.py`.

**If the provider is Google, Microsoft or GitHub**, one line is enough:

1. In `Settings.oauth_provider()`, add the service to the `providers` dict.
   Example: `"youtube": self.google`.

**Otherwise (new provider, e.g. Spotify)**:

1. Create an OAuth app on the provider's developer site, with this redirect URI:
   `<AREA_PUBLIC_API_URL>/api/v1/subscriptions/<service>/callback`.
2. In `Settings`, add a field for the provider, like the `github` field.
3. Add its name to the list in `preserve_oauth_provider_defaults`.
4. In `Settings.oauth_provider()`, add the service to the `providers` dict.
5. Add `AREA_<PROVIDER>__CLIENT_ID` and `__CLIENT_SECRET` to both `.env.example`
   files, and to the `server` and `poller` services in `docker-compose.yml`.

Check: `GET /about.json` shows `"oauth": true` for the service.

> Example to read: the `github` field and `oauth_provider()` in `server/app/core/config.py`.

### 3. Write the code that talks to the service's API

In `server/app/connectors/<service>.py`:

- Plain functions that call the API and return clean Python data.
- For an OAuth service, they take the **access token as a parameter**, never a
  database session. The node will receive the token in its `ExecutionContext`.
- On failure, they raise `ConnectorError` (`server/app/connectors/base.py`).

This file knows nothing about nodes or workflows, so other nodes of the same
service can reuse it.

If the connector already has a function that does what your node needs, use it
instead of writing a new one.

> Example to read: `server/app/connectors/weather.py` (no OAuth), or
> `list_messages_with_access_token` in `server/app/connectors/gmail.py` (OAuth).

### 4. Write the node class

In `server/app/engine/nodes/<service>_nodes.py` (create the file for a new
service, otherwise add the class to the existing one).

Every attribute is explained in [docs/nodes.md](docs/nodes.md#anatomy-of-a-node).
Copy the template matching your node and replace every `<...>` :

**Action** (starts a workflow):

```python
class <NodeName>(Node):
    type = "<service>.<node_name>"
    kind = NodeKind.ACTION
    service = "<service>"
    description = "<Triggers when ...>"

    class Params(BaseModel):
        <param>: <type>

    outputs = ("<key>", ...)

    async def execute(self, params: Params, context: ExecutionContext) -> list[TriggerEvent]:
        # call the connector (step 3) to fetch what happened since the last poll
        ...
        # nothing new: empty list, never None
        if <nothing happened>:
            return []
        # one TriggerEvent per thing detected
        return [TriggerEvent(id=<unique event id>, outputs={"<key>": <value>, ...})]
```

**Reaction** (does something):

```python
class <NodeName>(Node):
    type = "<service>.<node_name>"
    kind = NodeKind.REACTION
    service = "<service>"
    description = "<Does ...>"

    class Params(BaseModel):
        <param>: <type>

    outputs = ("<key>", ...)

    async def execute(self, params: Params, context: ExecutionContext) -> dict[str, Any]:
        # call the connector (step 3); use context.access_token for an OAuth service
        ...
        # exactly the keys of outputs
        return {"<key>": <value>, ...}
```



Rules not to miss:

- `type` is `"<service>.<name>"`. It is stored in users' workflows: **never rename it**
  once merged.
- `service` is the id from step 1.
- An action returns a list of `TriggerEvent`, `[]` if nothing happened, never `None`.
- The `id` of each `TriggerEvent` must be unique for one real event: an `id` already
  seen is ignored. So it sets how often the action can fire. Example: weather uses
  `<city>-<date>`, so it fires at most once a day per city. With the hour in the id,
  it would fire at every new reading.
- A reaction returns a dict with exactly the keys of `outputs`.
- On failure, raise an error. Never return `None` or `{}` to signal it.
- The node never touches the database: it only uses `params` and `context`.

> Example to read: `server/app/engine/nodes/weather_nodes.py` (action) and
> `GmailSendEmail` in `server/app/engine/nodes/gmail_nodes.py` (reaction).

### 5. Register it in `ALL_NODES`

In `server/app/engine/nodes/__init__.py`:

1. Import your class.
2. Add it to the `ALL_NODES` list.

A node missing from this list does not exist for the server: it is not in
`/about.json` and workflows using it are refused.

At startup, the registry refuses a node with a missing attribute or a `type`
already used, so a mistake makes the server fail immediately instead of later.

> Example to read: `server/app/engine/nodes/__init__.py`.

### 6. Test it

In `server/tests/test_<service>_nodes.py`. Tests never call the real API: replace
the connector function with a fake one using `monkeypatch`.

```python
monkeypatch.setattr(
    "app.engine.nodes.<service>_nodes.<connector_function>",
    fake_function,
)
```

Patch the function **where the node imports it** (`app.engine.nodes...`), not in
the connector file, otherwise the real API is called.

Test at least:

- **Action**: one test where something happened (one `TriggerEvent` with the right
  `id` and every key of `outputs`), and one where nothing happened (`[]`).
- **Reaction**: the connector is called with the params and `context.access_token`,
  and the returned dict has exactly the keys of `outputs`.
- **Params**: a missing or invalid param is refused by `<NodeName>.validate(...)`.

You do not need to test `/about.json`, validation or execution: they already work
for any node (`tests/test_about.py`, `tests/test_execute_workflow.py`).

> Example to read: `server/tests/test_weather_nodes.py` (action) and
> `server/tests/test_gmail_nodes.py` (action and reaction).

### 7. Check and open the PR

From `server/`:

```bash
ruff check --fix .
pytest
```

- `ruff check --fix .` checks the code style and fixes what it can by itself
  (errors marked `[*]`, e.g. import order, unused import). The other errors stay
  listed (e.g. `E501` line too long): fix them by hand, then run it again until it
  prints `All checks passed!`. The CI runs the same check and refuses the PR otherwise.
- `pytest` runs every test of the server, not only yours: it proves your node did
  not break anything else. The tests that need a database use a separate one,
  `area_test` (tables are created and dropped by the tests, no migration needed).

  Once per machine:

  1. In `server/.env`, set `AREA_TEST_DATABASE_URL` as shown in `server/.env.example`:
     same user and password as `AREA_DATABASE_URL` (`DB_APP_PASSWORD` from the root
     `.env`), database `area_test`. The tests drop and recreate all its tables, so it
     must never be the real database.
  2. The Compose database publishes no port. To reach it from your machine, create
     `docker-compose.override.yml` at the repository root (it is not committed):

     ```yaml
     services:
       db:
         ports:
           - "127.0.0.1:5432:5432"
     ```

  3. Start the database and create `area_test` (from the repository root):

     ```bash
     docker compose up -d db
     docker compose exec db psql -U area_admin -d area -c "CREATE DATABASE area_test OWNER area_app;"
     ```

  Each time, from `server/`:

  ```bash
  set -a; source .env; set +a      # loads AREA_TEST_DATABASE_URL in the terminal
  pytest
  ```

  If `pytest` shows `s` (skipped) instead of `.`, the database is not reachable:
  those tests did not run.

Then check by hand:

- `GET /about.json` lists your node under its service, with its params and outputs.
- `git status` only shows your files: the connector (step 3), the node file (step 4),
  `nodes/__init__.py` (step 5), the tests (step 6), plus `seed.py`, `config.py`,
  `.env.example` and `docker-compose.yml` if you did steps 1 and 2.

If the diff touches `server/app/engine/` outside `nodes/` (executor, validation,
registry...), stop: a node must be added without changing the engine. Ask the
engine owner before going further.

Open the PR as described in [Pull requests](#pull-requests), with a branch named
`service/<service>-<node-name>` (e.g. `service/weather-temperature-above`).