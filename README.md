# AREA

Action-REAction platform: connect services (Gmail, Google Calendar, weather...) with
workflows such as "when a new email arrives, create a calendar event".

## Getting started

Requirements: Docker with Docker Compose, and `openssl` to generate secrets.

### 1. Create the configuration

```bash
cp .env.example .env
```

In `.env`, replace every `change-me` with a generated value:

- `POSTGRES_PASSWORD`, `DB_APP_PASSWORD` and `AREA_ADMIN_PASSWORD`: `openssl rand -hex 16`
- `AREA_SECRET_KEY`: `openssl rand -hex 32`

The other values work as they are for a local run, except for registration: creating an
account sends a confirmation email, so it needs real SMTP settings. Without them, use the
admin account. OAuth credentials are needed to connect Google services (see the comments
in `.env.example`).

### 2. Start the stack

```bash
docker compose up -d --build db server poller web
```

The server applies the database migrations by itself when it starts.
After a `git pull`, run the same command again: `--build` rebuilds the images with the new code.

Run `docker compose` in a terminal where you did **not** load `server/.env`
(`set -a; source .env`): variables already set in the terminal override the root
`.env`, so the containers would get the wrong secrets.

### 3. Create the services and the first admin

Once, after the first start:

```bash
docker compose run --rm server python -m app.seed
```

You can then log in with `AREA_ADMIN_EMAIL` / `AREA_ADMIN_PASSWORD`.

### 4. Check

- API: http://localhost:8080/api/v1/health
- Services, actions and reactions: http://localhost:8080/about.json
- API documentation: http://localhost:8080/docs
- Web client: http://localhost:8081

Android app: `docker compose up mobile` builds the APK into `build/client.apk`
(several minutes). Install it on a phone and set the server address to
`http://<IP of this machine>:8080`.

## Documentation

- [docs/nodes.md](docs/nodes.md): nodes, actions, reactions, conditions, runs.
- [docs/about-json.md](docs/about-json.md): the `/about.json` format.
- [docs/persistence.md](docs/persistence.md): the database model.
- [CONTRIBUTING.md](CONTRIBUTING.md): branches, commits, PRs, and how to add a node type.
- [server/README.md](server/README.md): running the server without Docker.