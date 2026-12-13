# Mémo curl

Commandes pour tester l'API à la main sur la stack Docker (http://localhost:8080).
Remplacer les valeurs entre `<...>`.

## Sans connexion

```bash
curl http://localhost:8080/api/v1/health
curl http://localhost:8080/about.json
```

Doc interactive : http://localhost:8080/docs

## Compte

S'inscrire (un mail de confirmation est envoyé, cliquer sur son lien) :

```bash
read -s USER_PASSWORD
curl -X POST http://localhost:8080/api/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d "{\"username\": \"<pseudo>\", \"email\": \"<adresse>\", \"password\": \"$USER_PASSWORD\"}"
```

Se connecter et garder le token dans `$TOKEN` (valable 30 minutes, se reconnecter ensuite) :

```bash
read -s USER_PASSWORD
TOKEN=$(curl -s -X POST http://localhost:8080/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d "{\"identifier\": \"<pseudo ou adresse>\", \"password\": \"$USER_PASSWORD\", \"client\": \"mobile\"}" \
  | python3 -c 'import sys, json; print(json.load(sys.stdin)["access_token"])')
```

## Services

Connecter un service (`gmail`, `calendar`...) : ouvrir l'`url` renvoyée dans le navigateur.
L'erreur finale sur `mobile://services` est normale.

```bash
docker compose up -d --force-recreate server
curl -s "http://localhost:8080/api/v1/subscriptions/<service>/authorize?format=json" \
  -H "Authorization: Bearer $TOKEN"
```

if dont work try:
```
docker compose run --rm server python -m app.seed
docker compose up -d --force-recreate server
```

Lister les services connectés :

```bash
curl -s http://localhost:8080/api/v1/subscriptions -H "Authorization: Bearer $TOKEN"
```

## Workflows

Lister (id, actif, nom) :

```bash
curl -s http://localhost:8080/api/v1/workflows -H "Authorization: Bearer $TOKEN" \
  | python3 -c 'import sys, json; [print(w["id"], "actif" if w["enabled"] else "inactif", w["name"]) for w in json.load(sys.stdin)]'
```

Désactiver :

```bash
curl -s -X PATCH http://localhost:8080/api/v1/workflows/<id_du_workflow> \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -d '{"enabled": false}'
```

Runs d'un workflow :

```bash
curl -s http://localhost:8080/api/v1/workflows/<id_du_workflow>/runs -H "Authorization: Bearer $TOKEN"
```

Un workflow Gmail ignore les mails déjà présents : attendre environ une minute après sa
création avant d'envoyer le mail de test. Le mail envoyé par la réaction ne doit pas
correspondre à la recherche du déclencheur, sinon le workflow se redéclenche en boucle.

### Gmail → Gmail

```bash
curl -s -X POST http://localhost:8080/api/v1/workflows \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{
    "name": "Gmail vers Gmail",
    "definition": {
      "trigger": {"type": "gmail.newemail", "params": {"query": "subject:area-declencheur"}},
      "reactions": [{
        "type": "gmail.send_email",
        "params": {
          "to": "<adresse>",
          "subject": "AREA a vu ton mail",
          "body": "Mail recu de {{ trigger.sender }} : {{ trigger.subject }}"
        }
      }]
    }
  }'
```

Test : s'envoyer un mail avec le sujet `area-declencheur test`.

### Gmail → Calendar

```bash
curl -s -X POST http://localhost:8080/api/v1/workflows \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{
    "name": "Gmail vers Calendar",
    "definition": {
      "trigger": {"type": "gmail.newemail", "params": {"query": "blabla"}},
      "reactions": [{
        "type": "calendar.create_event",
        "params": {
          "summary": "AREA : {{ trigger.subject }}",
          "description": "Cree par AREA depuis un mail de {{ trigger.sender }}",
          "start": "<AAAA-MM-JJ>T10:00:00+01:00",
          "end": "<AAAA-MM-JJ>T11:00:00+01:00"
        }
      }]
    }
  }'
```

Test : s'envoyer un mail qui contient `blabla`.

### Condition (Gmail → Calendar ou Gmail)

```bash
curl -s -X POST http://localhost:8080/api/v1/workflows \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{
    "name": "Test condition",
    "definition": {
      "trigger": {"type": "gmail.newemail", "params": {"query": "subject:area-condition"}},
      "condition": {
        "left": "{{ trigger.subject }}",
        "operator": "contains",
        "right": "urgent",
        "ignore_case": true,
        "then": [{
          "type": "calendar.create_event",
          "params": {
            "summary": "URGENT : {{ trigger.subject }}",
            "start": "<AAAA-MM-JJ>T14:00:00+01:00",
            "end": "<AAAA-MM-JJ>T15:00:00+01:00"
          }
        }],
        "else": [{
          "type": "gmail.send_email",
          "params": {
            "to": "<adresse>",
            "subject": "Pas urgent",
            "body": "Pas urgent : {{ trigger.subject }}"
          }
        }]
      }
    }
  }'
```

Test : s'envoyer `area-condition URGENT reunion` (événement Calendar), puis
`area-condition simple info` (mail).

### Météo → Gmail

Se déclenche au plus une fois par jour et par ville. `threshold: -50` le fait se déclencher
chaque jour, la condition vérifie ensuite la vraie température (`right` doit être un nombre).

```bash
curl -s -X POST http://localhost:8080/api/v1/workflows \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{
    "name": "Froid a Rennes",
    "definition": {
      "trigger": {"type": "weather.temperature_above", "params": {"city": "Rennes", "threshold": -50}},
      "condition": {
        "left": "{{ trigger.temperature }}",
        "operator": "less_than",
        "right": 10,
        "then": [{
          "type": "gmail.send_email",
          "params": {
            "to": "<adresse>",
            "subject": "Il fait froid a {{ trigger.city }}",
            "body": "Il fait {{ trigger.temperature }} degres a {{ trigger.city }}."
          }
        }]
      }
    }
  }'
```