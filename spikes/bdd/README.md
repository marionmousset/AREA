# Spikes base de données

## Objectif
Comparer PostgreSQL, MySQL et MongoDB sur les besoins réels d'AREA :
des données liées (utilisateurs → workflows → exécutions), une définition
de workflow au format JSON, et le refus des événements en double.

## Objectif commun (identique pour les trois)
0. La base tourne dans Docker.
1. Un script Python s'y connecte et affiche la version de la base.
2. La structure existe : utilisateurs, workflows, exécutions (runs), événements.
3. Les données de test sont insérées (voir ci-dessous).
4. Une requête renvoie les workflows contenant un nœud `send_mail`,
   avec le nom de leur propriétaire. Résultat attendu : 1 workflow, alice.
5. Insérer deux fois le même événement : la base elle-même refuse le
   second (pas de vérification dans le code Python).

## Conditions
 
- MongoDB : driver brut (PyMongo), car SQLAlchemy ne le supporte pas.
- MySQL et PostgreSQL : SQLAlchemy, l'ORM prévu pour le projet.

## Lancer un spike
 
```bash
cd postgres   # ou mysql, mongodb
docker compose up -d
python spike.py
```

## Résultats
 
| | PostgreSQL | MySQL | MongoDB |
|---|---|---|---|
| Étapes | 6/6 | 6/6 | 6/6 |
| Recherche dans le JSON | méthode SQLAlchemy (`.contains()`) | fonction MySQL (`JSON_CONTAINS`) | une ligne (`"definition.nodes.type"`) |
| Nom du propriétaire | `wf.owner.name` | `wf.owner.name` | agrégation en 3 étapes |
| Doublon exact | refusé | refusé | refusé |
| `ABC2` après `abc2` | accepté (différent) | refusé (confondu) | pas testé |
 
Détails dans `postgres/SPIKE.md`, `mysql/SPIKE.md` et `mongodb/SPIKE.md`.
Choix final et justification : page wiki "Persistence technology selection".