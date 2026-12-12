#!/usr/bin/env python3
"""
SEC-AUTH — Brute-force baseline (preuve "avant/apres")
Projet AREA · issue #89

Cible l'endpoint de login d'AREA et mesure l'absence (ou la presence) de
protection contre la brute-force : throttling, lockout, HTTP 429.

API AREA (server/app/api/v1/auth.py) :
    POST /api/v1/auth/login
    body JSON : {"identifier": "<email|username>", "password": "...", "client": "mobile"}
    -> 200 + access_token (succes, client mobile)
    -> 401 invalid_credentials (mauvais identifiants)
    -> 403 email_not_confirmed (mot de passe bon mais email non confirme)

Exemple :
    # 1. lancer le serveur :  docker compose up  (ou  uvicorn app.main:app --port 8080)
    # 2. baseline "avant" :
    python3 sec_auth_bruteforce.py \
        --identifier admin@area.local \
        --wordlist passwords.txt \
        --out results_before.json

    # 3. apres avoir ajoute le rate-limit, rejouer :
    python3 sec_auth_bruteforce.py \
        --identifier admin@area.local \
        --wordlist passwords.txt \
        --out results_after.json

Zero dependance externe (urllib + concurrent.futures de la stdlib).

Regles de preuve (cf. docs/security/security_evidence.pdf) :
  - A lancer UNIQUEMENT sur votre application, sur un compte seed de test.
  - Le JSON de preuve est sanitize : aucun mot de passe ne s'y trouve.
  - Le mot de passe trouve est affiche en console seulement (ephemere), pas ecrit.
"""

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib import error, request

DEFAULT_URL = "http://localhost:8080/api/v1/auth/login"

DEFAULT_WORDLIST = [
    "123456", "password", "azerty", "qwerty", "123456789", "12345678",
    "motdepasse", "admin", "letmein", "welcome", "test1234", "Password1",
    "iloveyou", "000000", "abc123", "root", "toor", "changeme", "area2026",
]


def attempt(url, identifier, id_field, pw_field, extra, password, timeout):
    """Une tentative. Retourne (status, elapsed_ms, blocked, success, password)."""
    body = dict(extra)
    body[id_field] = identifier
    body[pw_field] = password
    data = json.dumps(body).encode("utf-8")

    req = request.Request(
        url, data=data, method="POST",
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )

    t0 = time.perf_counter()
    status, raw = None, b""
    try:
        with request.urlopen(req, timeout=timeout) as resp:
            status = resp.status
            raw = resp.read(4096)
    except error.HTTPError as e:
        status = e.code
        raw = e.read(4096) if hasattr(e, "read") else b""
    except error.URLError as e:
        status = -1  # connexion refusee / reseau
        raw = str(e.reason).encode()
    elapsed_ms = (time.perf_counter() - t0) * 1000

    text = raw.decode("utf-8", "replace").lower()
    blocked = status == 429 or "too many" in text or "rate" in text or "lock" in text
    success = status == 200 and ("access_token" in text or '"token_type"' in text)
    return status, elapsed_ms, blocked, success, password


def main():
    ap = argparse.ArgumentParser(description="Brute-force baseline login (AREA SEC-AUTH #89)")
    ap.add_argument("--url", default=DEFAULT_URL, help=f"Endpoint login (def: {DEFAULT_URL})")
    ap.add_argument("--identifier", required=True, help="Compte de TEST cible (email ou username)")
    ap.add_argument("--wordlist", help="Fichier de mots de passe (1 par ligne)")
    ap.add_argument("--id-field", default="identifier", help="Champ identifiant (def: identifier)")
    ap.add_argument("--pass-field", default="password", help="Champ mot de passe (def: password)")
    ap.add_argument("--client", default="mobile", choices=["mobile", "web"],
                    help="Champ client requis par l'API (def: mobile)")
    ap.add_argument("--concurrency", type=int, default=20, help="Requetes en parallele (def: 20)")
    ap.add_argument("--timeout", type=float, default=10.0, help="Timeout par requete (s)")
    ap.add_argument("--out", default="results_before.json", help="Fichier de preuve JSON")
    args = ap.parse_args()

    extra = {"client": args.client}

    if args.wordlist:
        with open(args.wordlist, encoding="utf-8", errors="replace") as f:
            passwords = [l.rstrip("\n") for l in f if l.strip()]
    else:
        passwords = DEFAULT_WORDLIST
        print(f"[!] Pas de --wordlist : liste integree ({len(passwords)} entrees)", file=sys.stderr)

    print(f"[*] Cible     : {args.url}")
    print(f"[*] Compte    : {args.identifier}  (client={args.client})")
    print(f"[*] Tentatives: {len(passwords)}  (parallelisme: {args.concurrency})")
    print("[*] Attaque en cours...\n")

    status_counts, times = {}, []
    blocked_count = 0
    first_block_at = None
    found_password = None
    t_start = time.perf_counter()

    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        futures = [
            ex.submit(attempt, args.url, args.identifier, args.id_field,
                      args.pass_field, extra, pw, args.timeout)
            for pw in passwords
        ]
        for done, fut in enumerate(as_completed(futures), 1):
            status, elapsed, blocked, success, pw = fut.result()
            status_counts[status] = status_counts.get(status, 0) + 1
            times.append(elapsed)
            if blocked:
                blocked_count += 1
                if first_block_at is None:
                    first_block_at = done
            if success and found_password is None:
                found_password = pw

    duration = time.perf_counter() - t_start
    rate = len(passwords) / duration if duration else 0.0
    avg_ms = sum(times) / len(times) if times else 0.0

    print("================ RESULTAT ================")
    print(f"Duree totale        : {duration:.2f} s")
    print(f"Debit               : {rate:.1f} req/s")
    print(f"Codes HTTP          : {dict(sorted(status_counts.items()))}")
    print(f"Temps reponse moyen : {avg_ms:.1f} ms")
    print(f"Tentatives bloquees : {blocked_count} / {len(passwords)}")
    print(f"Premier blocage a   : {first_block_at if first_block_at else 'AUCUN'}")
    if found_password is not None:
        print(f"Login REUSSI        : mot de passe = {found_password!r}")
    else:
        print("Login reussi        : non")
    print("==========================================")
    if blocked_count == 0:
        print("\n[AVANT] Aucune protection : toutes les tentatives sont passees sans throttling.")
    else:
        print(f"\n[APRES] Protection active : blocage des la tentative #{first_block_at}.")

    evidence = {
        "feature": "SEC-AUTH",
        "claim": "Le login resiste a une attaque par brute-force (rate-limit / lockout).",
        "scenario": {
            "target": args.url,
            "account": args.identifier,
            "client": args.client,
            "attempts": len(passwords),
            "concurrency": args.concurrency,
        },
        "observed": {
            "duration_s": round(duration, 2),
            "requests_per_s": round(rate, 1),
            "status_code_distribution": dict(sorted(status_counts.items())),
            "avg_response_ms": round(avg_ms, 1),
            "blocked_attempts": blocked_count,
            "first_block_at_attempt": first_block_at,
            "login_success_detected": found_password is not None,
        },
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "note": "Mots de passe exclus de la preuve (sanitisation, cf. security_evidence.pdf).",
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2, ensure_ascii=False)
    print(f"\n[+] Preuve ecrite dans : {args.out}")


if __name__ == "__main__":
    main()
