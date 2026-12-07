# web/ — AREA web client

Single-page application used from the browser. It handles **presentation and interaction only**; every rule is enforced by the application server.

## Stack

| Concern | Choice |
|---|---|
| Framework | React + TypeScript, built with Vite (static SPA, no SSR meta-framework) |
| Serving | Static build served by nginx in Docker |
| API client | Typed client generated from the server's `/api/v1/openapi.json` |
| Tests | Vitest + Testing Library, Playwright for end-to-end |
| Accessibility | `eslint-plugin-jsx-a11y`, audit tooling documented in `docs/` |


## Getting started


The server address is read from the environment at build/run time). The server must allow the web origin through.

## Principles

- **Contract first**: types come from the OpenAPI description, not from hand-written copies.
- **No hard-coded catalogue**: Services, Actions and REActions are discovered from the server and rendered dynamically.
- **Builder**: ordered list of steps with a condition block as the primary, accessible builder (WCAG AA). A canvas is a possible later addition.
- **Security**: no long-lived tokens in `localStorage`; no raw HTML rendering (`dangerouslySetInnerHTML` banned by lint); authorization code flow with PKCE; `{{ ... }}` references are inserted, never evaluated, by the client.
- **Accessibility and i18n**: WCAG AA and at least two languages across the main flow (registration to AREA creation).

## Docker

The web image is built and run through the root `docker-compose.yml`. Commands and resulting endpoints are listed in the root `README.md`.
