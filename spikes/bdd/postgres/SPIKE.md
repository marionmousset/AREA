# Spike PostgreSQL

PostgreSQL 17.12 (Docker `postgres:17`), Python 3.14 + SQLAlchemy 2.1 (driver psycopg), sous WSL.
Même ORM que pour le spike MySQL.

Résultat : 6/6 étapes faites.

## Ce qui a changé par rapport au code MySQL

- L'adresse de connexion.
- Le type de la colonne json : `JSONB` au lieu de `JSON`.
- La recherche dans le json : `Workflow.definition.contains(...)` au lieu de la fonction MySQL `JSON_CONTAINS`.

Tout le reste (tables, insertion, propriétaire, doublons) est identique.

## Étapes

- 0 : docker compose up, ok. Mot de passe obligatoire comme MySQL.
- 1 : connexion ok, PostgreSQL 17.12.
- 2 : mêmes classes que MySQL. J'ai laissé une colonne texte sans longueur (`external_event_id`) et Postgres l'accepte, MySQL aurait refusé.
- 3 : insertion ok (1 user, 2 workflows, 1 run), même code que MySQL.
- 4 : ok, ça trouve bien que le workflow A. La recherche dans le json se fait avec une méthode de SQLAlchemy (`.contains()`), pas besoin d'écrire une fonction SQL. Le propriétaire avec `wf.owner.name`.
- 5 : ok, le doublon `abc2` est refusé. Et `ABC2` est accepté comme un événement différent : contrairement à MySQL, Postgres fait la différence entre majuscules et minuscules par défaut.

## PROS

- Presque rien à changer en venant de MySQL grâce à SQLAlchemy.
- La recherche dans le json est gérée directement par SQLAlchemy (`.contains()`), c'est plus lisible.
- Pas besoin de donner une longueur aux colonnes texte.
- Les doublons sont refusés, et `abc2` / `ABC2` sont bien différents sans rien configurer.
- Comme MySQL : structure déclarée, liens vérifiés par la base, transactions.

## CONS

- Il faut décrire les tables avant d'insérer (comme MySQL), donc plus de choses à écrire qu'avec MongoDB au début.
- `JSONB` est propre à Postgres : si on change de base un jour, cette partie du code est à reprendre.