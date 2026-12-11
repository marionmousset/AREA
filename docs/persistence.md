# Persistence model

PostgreSQL 17, accessed through SQLAlchemy 2.0. The schema is versioned with Alembic (`server/migrations/`).

## Schema

```mermaid
erDiagram
    users ||--o{ external_identities : "logs in with"
    users ||--o{ subscriptions : "connects"
    users ||--o{ workflows : "owns"
    services ||--o{ subscriptions : "is connected by"
    workflows ||--o{ runs : "executes"
    workflows ||--o{ hook_events : "has seen"

    users {
        uuid id PK
        string username UK "nullable for existing accounts"
        string email UK
        string password_hash "nullable, argon2"
        string role "user | admin"
        timestamptz email_verified_at
        timestamptz confirmation_email_sent_at
        timestamptz disabled_at
        timestamptz created_at
    }
    external_identities {
        uuid id PK
        uuid user_id FK
        string provider "UK (provider, subject)"
        string subject
        timestamptz created_at
    }
    services {
        string id PK "calendar, gmail, github..."
        timestamptz disabled_at
        timestamptz created_at
    }
    subscriptions {
        uuid id PK
        uuid user_id FK "UK (user_id, service_id)"
        string service_id FK
        text access_token
        text refresh_token
        timestamptz token_expires_at
        string scopes
        timestamptz created_at
    }
    workflows {
        uuid id PK
        uuid user_id FK
        string name
        bool enabled
        jsonb definition "trigger, conditions, reactions"
        timestamptz created_at
        timestamptz updated_at
    }
    runs {
        uuid id PK
        uuid workflow_id FK
        string status "running | succeeded | failed"
        jsonb node_results
        text error
        timestamptz started_at
        timestamptz finished_at
    }
    hook_events {
        uuid id PK
        uuid workflow_id FK "UK (workflow_id, external_event_id)"
        string external_event_id
        timestamptz seen_at
    }
```

Subscription token columns contain authenticated ciphertext (AES-GCM), not provider
credentials in clear text. The encryption key is derived from `AREA_SECRET_KEY`, so
changing that setting requires reconnecting existing services. OAuth hooks request a
valid delegated token through `app.hooks.oauth_tokens.get_hook_access_token`; an
expired token is refreshed and the caller commits the resulting transaction.

## Design decisions

### Services: state only, not definition
`services` holds one row per connector, created by the seed (`python -m app.seed`).
What a service *can do* (actions, reactions, OAuth config) lives in code, in the connector registry.
The table only stores what changes at runtime: whether an admin disabled it (`disabled_at`).
It also gives `subscriptions.service_id` a foreign key target.

### Workflows as JSONB
A workflow's nodes (trigger, conditions, reactions) are stored in one `definition` JSONB column
instead of one table per node type. Workflows are always read and written as a whole,
and new node types can be added without a migration.

### Hook event deduplication
A hook may see the same external event several times (polling overlap, webhook retries).
The unique constraint `(workflow_id, external_event_id)` makes the database reject the second insert,
so a workflow is triggered at most once per event, even with concurrent hook runners.
The same event can still trigger several different workflows.

### Soft disable
`users.disabled_at` and `services.disabled_at` disable without deleting:
history (runs, subscriptions) is kept, and re-enabling is just clearing the column.

### Enums stored as values
`users.role` and `runs.status` are stored as their lowercase values (`admin`, `succeeded`),
so raw SQL queries match the Python enums.