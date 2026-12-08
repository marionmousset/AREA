users: local accounts (email, password hash, role user/admin, email confirmation, disabled flag).
external_identities: links a user to an external identity provider login (OIDC), identified by (provider, subject).
services: one row per service declared in the connector registry; only stores DB-side state (disabled flag), never name/description.
subscriptions: a user connected to a service, with the OAuth tokens and granted scopes used to act on their behalf.
workflows: a user's workflow; its nodes (trigger, condition, reactions) are stored as JSONB in `definition`.
runs: one row per workflow execution, with status, per-node results, error and timing.
hook_events: external events already seen by a workflow's hook; unique (workflow_id, external_event_id) prevents triggering twice.