# SEC-AUTH — Security evidence: login brute-force

> Structure required by `security_evidence.pdf`. Issue #89 (parent #85).
> The evidence must be **reproducible live** by the evaluator.

## Feature
- **Identifier**: `SEC-AUTH`
- **Security claim**: the login endpoint resists a brute-force attack
  (the rate of attempts is limited: rate-limit / account lockout).

## Attack scenario
- **Attacker**: unauthenticated client, starting from outside, knowing only a
  valid identifier (email or username) — not the password.
- **Target / asset**: the targeted account and its `access_token` (session).
- **Action**: a burst of `POST /api/v1/auth/login` requests with a password list.
- **Expected impact without protection**: unlimited number of attempts →
  account compromise through brute-force.

## Reproduction
Server running locally (`docker compose up`, port **8080**), with a confirmed
seed test account.

```bash
# BEFORE-protection baseline
python3 sec_auth_bruteforce.py \
    --identifier test.user@area.local \
    --wordlist passwords.txt \
    --out results_before.json
```
> No real credentials / tokens / personal data appear in the evidence
> (the JSON output is sanitized; the cracked password is printed to the
> console only, never written to file).

## Observed evidence (BEFORE)
Extract from `results_before.json` (account anonymized):

```json
{
  "feature": "SEC-AUTH",
  "claim": "The login resists a brute-force attack (rate-limit / lockout).",
  "scenario": {
    "target": "http://localhost:8080/api/v1/auth/login",
    "account": "<test-account>",
    "client": "mobile",
    "attempts": 19,
    "concurrency": 20
  },
  "observed": {
    "duration_s": 1.02,
    "requests_per_s": 18.6,
    "status_code_distribution": {
      "200": 1,
      "401": 18
    },
    "avg_response_ms": 905.5,
    "blocked_attempts": 0,
    "first_block_at_attempt": null,
    "login_success_detected": true
  },
  "timestamp_utc": "2026-12-12T15:22:05Z",
  "note": "The login resists a brute-force attack (sanitisation, cf. security_evidence.pdf)."
}
```

**Reading**: 19 attempts went through in ~1 s at 18.6 req/s with **no throttling**
(`blocked_attempts: 0`, no `429`, `first_block_at_attempt: null`). A weak password
was cracked (`login_success_detected: true`). **Without protection, the claim does
not hold**: the login accepts an unlimited rate of attempts and is brute-forceable.

## Protection
- **Mechanism**: _(to implement — separate subtask of #85)_ rate limiting per IP
    + identifier on `POST /auth/login`, and/or temporary account lockout after N
      failed attempts.
- **Where**: middleware / dependency on the `login` route in
  `server/app/api/v1/auth.py` (e.g. `slowapi`, or an application-level counter).
- **HTTP status returned**: `429 Too Many Requests` (the label already exists in
  `server/app/schemas/errors.py`).

## Verification (AFTER)
Same scenario replayed against the protected product:

```bash
python3 sec_auth_bruteforce.py \
    --identifier test.user@area.local \
    --wordlist passwords.txt \
    --out results_after.json
```
Expected after protection: `429` responses appear, `first_block_at_attempt` is
non-null, `login_success_detected: false`. The `before` vs `after` difference
**is** the evidence.

## Limits
- Protects against online brute-force, not against a leak of the password-hash
  database (→ depends on the password hashing algorithm).
- A distributed attacker (IP rotation) bypasses an IP-only rate-limit; hence the
  value of an identifier-bound lockout.
- Assumptions: reliable server clock, counter that the attacker cannot reset.
- Side note observed during testing: login returns `401` on a wrong password but
  `403` when the password is correct and the email is unconfirmed → enables
  account enumeration (tracked separately).