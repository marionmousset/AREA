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