# MVP: plan update and changes

## Scope and schedule

Several tasks of the GitHub Project planned for last week are not done: the initial plan
was too ambitious for the time available. We chose to focus on what makes the product
work end to end, the workflow engine and its hooks, while moving our additional features
forward.

What this choice gave us at the MVP: a workflow with a trigger, two reactions and a condition
runs end to end on real accounts (Gmail, Google Calendar), and the product starts from a
fresh clone with Docker Compose.

After the MVP, a team meeting will reorganise the unfinished tasks.

## Team

A fifth member joined the group at the end of last week. The meeting after the MVP will
assign tasks to them and spread the work again across the five members.

## Method

Unchanged: Scrum. Meetings were held and written down with daily reports as much as
possible. Most of the project was done together in the same room, so discussion was the main
way of coordinating. Issues and tasks are tracked in GitHub Project only.

## Additional features

### Change: SEC-AUTH becomes a priority feature

With five members, the subject requires `D ≥ 2 × M = 10` points, and the four-member
selection gave 8. SEC-AUTH (2 points), until now a secondary feature, moves to the priority
features and is the feature of the fifth member. The selection now reaches exactly 10 points.

The rest of the selection is unchanged.

### Priority features

| Feature | Points | Owner | State at the MVP |
|---|---|---|---|
| ENG-ADMIN: Administration area | 2 | Marion | Observable: admin role, first admin created by the seed, admin route listing the users |
| SYS-SECRETS: Secrets management | 1 | Marion | Observable: no secret in the repository (`.env.example` only), gitleaks in CI, `docs/secrets.md` |
| ENG-EXT: Extensible connectors | 2 | Alice | Observable: `/about.json` generated from the node registry, generic poller, test proving a new node changes nothing else, procedure in the contributing guide |
| SYS-HEALTH: Health checks | 1 | Thibaut | Observable: `/api/v1/health`, Docker Compose health checks |
| SEC-CRYPTO: Encryption at rest | 2 | Titouan | Started: the OAuth tokens of the users are encrypted in the database |
| SEC-AUTH: Authentication hardening | 2 | Ronan | Started: brute-force test script and evidence in `docs/security/` |

### Secondary features

- AI-PROMPT: Prompt versioning (1 pt).
- ENG-TEMPLATES: Shareable templates (3 pts).