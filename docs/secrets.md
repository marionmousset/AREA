# Secrets: scanning and log redaction

Two safeguards keep secrets out of the repository and out of the logs. Both run in CI on every pull request, and each leaves evidence that can be shown.

## 1. Secret scanning (gitleaks)

**What:** [gitleaks](https://github.com/gitleaks/gitleaks) v8.30.0 looks for API keys, tokens, private keys and passwords.

**Where:** `.github/workflows/gitleaks-ci.yml`, on every pull request to `main` and on every push to `main`.

**Scope:** the **whole git history** (`fetch-depth: 0`), not only the latest commit. A secret committed and then deleted is still found.

**Blocking:** if a secret is found, the job fails and the pull request cannot be merged.

**Evidence:**
- the run's **Summary** tab shows the number of commits scanned and of secrets found;
- the JSON report is kept as the `gitleaks-report` artifact for 14 days (bottom of the run page). Secret values are redacted in it (`--redact`).

**Locally**, from the repository root:

```
gitleaks git . --redact
```

The same check also runs as a pre-commit hook (`.pre-commit-config.yaml`).

## 2. Log redaction

**What:** every server log line goes through `RedactingFormatter` (`server/app/core/log.py`), which replaces secrets with `[REDACTED]` before the line is written. Tracebacks are redacted too.

**What is masked:**

| Kind | Example | Becomes |
|---|---|---|
| Known secrets from the settings | `AREA_SECRET_KEY`, OAuth client secrets, database password | `[REDACTED]` wherever they appear |
| Credentials in URLs | `postgresql://user:p4ssw0rd@db/area` | `postgresql://user:[REDACTED]@db/area` |
| Bearer tokens | `Authorization: Bearer abc.def` | `Authorization: Bearer [REDACTED]` |
| `key=value` / `"key": "value"` pairs whose key contains `password`, `token`, `secret`, `api_key` or `authorization` | `access_token=xyz789` | `access_token=[REDACTED]` |

The rest of the line is kept, so the logs stay useful for debugging.

**Proof:** `server/tests/test_logs.py`. It checks each pattern above, that the rest of the line is untouched, that tracebacks are redacted, and that `configure_logging` masks the real secrets from the settings.

**In CI:** `.github/workflows/server-ci.yml` runs it as its own step, **"Redaction test (secrets masked in logs)"**, so its result is visible by name in every run.

**Locally**, from `server/` with the virtualenv active:

```
pytest -v tests/test_logs.py
```

## Latest evidence

<!-- Replace with the link of the latest green run on main before the defense. -->
- Gitleaks run: _link to the run_
- Server CI run (redaction test): _link to the run_
