A **workflow** (an AREA) is a chain of **nodes**. A node is one step: it
*watches* a service, *does something* on a service, or *chooses a path*.

```
trigger ──► reaction ──► ... ──► [condition] ──┬─ then ──► reaction ──► ...
                                               └─ else ──► reaction ──► ...
```

## The three kinds of node

| Kind | Role | Example | Position in a workflow |
|---|---|---|---|
| `action` | Detects an event on a service and **starts** the workflow | "a new email arrived in Gmail" | Always first, exactly one (`trigger`) |
| `reaction` | **Does something** on a service; its params can use what previous nodes published, but don't have to | "send an email", "create a GitHub issue" | After the trigger, one or more |
| `condition` | **Compares** two values and picks a branch (`then` or `else`) | "`{{ trigger.temperature }}` greater_than 10" | Optional, at most one; usually right after the trigger, or after the common reactions |

Actions and reactions are written the same way: a Python class inheriting from
`Node` (`server/app/engine/node.py`), registered in the node registry. Only
`kind` tells them apart.

## The condition

The condition is the only **built-in** node: it calls no service and there is
only one sort of it (`left operator right`), so it is not a `Node` class and is
not in the registry. It is described by the `Condition` model
(`server/app/engine/workflow.py`) and stored inside the workflow JSON:

```json
"condition": {
  "left": "{{ trigger.subject }}",
  "operator": "contains",
  "right": "urgent",
  "then": [{ "type": "discord.send_message", "params": { "...": "..." } }],
  "else": []
}
```

- `operator`: `equals`, `not_equals`, `contains`, `greater_than`, `less_than`.
- `then` / `else`: reactions run if the test is true / false. One branch may be
  empty, not both.
- Branches end the workflow.
- It may directly follow the trigger (no common reactions).
- It publishes no outputs: it cannot be referenced with `{{ }}`.
- `ignore_case` (default `false`): when `true`, `equals`, `not_equals` and `contains` ignore upper/lower case.
- Comparison rules:
  - `equals` / `not_equals`: compared as numbers when both sides are numbers
    (`12` equals `"12.0"`), as text otherwise.
  - `contains`: `right` searched in `left`, as text.
  - `greater_than` / `less_than`: both sides must be numbers, otherwise the run fails.

## Anatomy of a node

Actions and reactions are classes inheriting from `Node`. Example of a reaction:

```python
class SendEmail(Node):
    type = "gmail.send_email"
    kind = NodeKind.REACTION
    service = "gmail"
    description = "Send an email from the user's Gmail account."

    class Params(BaseModel):
        to: EmailStr
        subject: str
        body: str

    outputs = ("message_id",)

    async def execute(self, params: Params, context: ExecutionContext) -> dict[str, Any]:
        message_id = await gmail.send(context.access_token, params.to, params.subject, params.body)
        return {"message_id": message_id}
```

| Attribute | Meaning | Rule |
|---|---|---|
| `type` | Unique id of the node, `"<service>.<name>"` | Stored in saved workflows: **never rename it** once released |
| `kind` | `NodeKind.ACTION` or `NodeKind.REACTION` | An action can only be the trigger, a reaction never |
| `service` | Service the node belongs to | Must exist in the `services` table |
| `description` | Sentence shown to users in the catalog | Short, user-facing |
| `Params` | Pydantic model of what the user configures | Validates the workflow on save; becomes the JSON Schema of the client form in `/about.json` |
| `outputs` | Keys the node publishes, usable as `{{ <node>.<key> }}` | Reaction: `execute` returns exactly these keys. Action: each event's `outputs` has exactly these keys. `()` if nothing |
| `execute` | Does the actual work | Receives final params (references already replaced) and an `ExecutionContext`. Returns a dict (reaction) or a list of `TriggerEvent` (action), see below |

### `ExecutionContext`

What the executor gives the node besides its params:

- `access_token`: the user's OAuth token for the node's service, already
  valid (refreshed by the executor). For a service without OAuth (e.g. weather)
  it is a dummy value: ignore it.

A node never touches the database: everything it needs is in `params` and
`context`. This keeps nodes small and testable with fake values.

### What an action returns

An action is polled regularly and often has nothing to report. Its `execute`
returns a **list of `TriggerEvent`** (`server/app/engine/node.py`):

```python
[]                                                              # nothing new
[TriggerEvent(id="msg_123", outputs={"subject": "Hello", ...})]  # one event
```

- `[]` when nothing happened, **never `None`**.
- One `TriggerEvent` per thing detected (e.g. 3 new emails → 3 events, 3 runs).
- `id`: unique id of the event at the service (email id, reading date...). It is
  stored in `hook_events`: the same `id` never starts two runs for a workflow.
  Choose it to set how often the action can fire: the weather action uses
  `<city>-<date>`, so it fires at most once a day per city.
- `outputs`: the values published for the next nodes, with every key of the
  action's `outputs`.

A reaction always returns a plain dict, keyed by its `outputs`.

### What a reaction returns

A reaction runs once per run and always acts on its service, so it always has
values to publish. Its `execute` returns a **plain dict**, keyed by its `outputs`:

```python
{"message_id": "msg_456"}   # gmail.send_email
```

- Every key of `outputs`, nothing more. `{}` if `outputs` is `()`.
- When a value is empty, return `""`, never `None` (see "References at run time").
- If the reaction fails (API error, invalid data), it **raises**: the run stops
  and is marked `failed`. It never returns `None` or an empty dict to signal an error.

## Life of a node

Example: `gmail.send_email`.

| # | When | Who uses the node | What it reads | Result |
|---|---|---|---|---|
| 1 | Server starts | Registry | All class attributes | Node is known (only if listed in `ALL_NODES`) |
| 2 | App opens the catalog | `GET /about.json` | `type`, `description`, `Params`, `outputs` | Apps show a form with `to`, `subject`, `body` |
| 3 | User saves a workflow | Validation | `kind`, `Params`, `outputs` | Workflow saved, or 422 `invalid_workflow` |
| 4 | Workflow runs | Executor | `execute()` | Email sent, `message_id` available to next nodes |

Steps 1–3 only read the class attributes (what the node *is*): nothing is sent.
Only step 4 calls `execute` (what the node *does*): the email is really sent.

## References at run time

Before calling `execute`, the executor replaces every `{{ node.key }}` in the
params with the value published during the run (`server/app/engine/resolver.py`).

| Params value | Published value | Node receives |
|---|---|---|
| `"{{ trigger.temperature }}"` (reference alone) | `12` | `12`, type kept |
| `"It is {{ trigger.temperature }}°"` (inside text) | `12` | `"It is 12°"` |
| `"{{ trigger.body }}"` | `""` | `""`, a real value |
| `"{{ trigger.body }}"` | key not published, or `None` | **run fails** (`MissingValueError`) |

- Data substitution only: the content of `{{ }}` is never evaluated as code.
- The stored workflow is never modified: its references are kept for the next run.

**Rule for node authors:** always return every key of `outputs`. When a value is
empty (e.g. an email without body), return `""`, never `None` or nothing:
otherwise the next nodes using it make the run fail.

## A run

Once the trigger has detected an event, `run_workflow`
(`server/app/engine/runner.py`) creates a row in `runs` with status `running`,
then the executor (`server/app/engine/executor.py`):

1. runs the common reactions in order,
2. evaluates the condition, if any,
3. runs the reactions of the chosen branch.

| Situation | Run status | `error` |
|---|---|---|
| Every node succeeded | `succeeded` | `null` |
| A node raised, a value is missing, or the condition cannot be evaluated | `failed` | e.g. `MissingValueError: ...` |

- **The first error stops the run**: the next reactions are not run.
- `node_results` lists every node run, in order: the trigger's outputs, the
  condition's result, then each reaction's `outputs`, or its `error` if it failed.
- Services without OAuth receive a dummy token, `<date>-<service>`
  (e.g. `20261211T220709Z-weather`).