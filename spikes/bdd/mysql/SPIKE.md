# Spike MySQL

MySQL 8.4.13 (Docker `mysql:8.4`), Python 3.14 + SQLAlchemy 2.1 (driver pymysql), sous WSL.
Contrairement au spike MongoDB (driver brut), j'ai utilisé SQLAlchemy, l'ORM prévu pour le projet.

Résultat : 6/6 étapes faites.

## Étapes

- 0 : docker compose up, ok. L'image a mis ~20s à se télécharger. Il faut obligatoirement donner un mot de passe root, et attendre ~30s que MySQL soit prêt avant de pouvoir se connecter.
- 1 : connexion ok, version 8.4.13.
- 2 : il faut décrire les tables avant d'insérer, avec des classes Python. MySQL oblige à donner une longueur max aux textes (`String(100)`). Les liens entre tables (`ForeignKey`) sont vérifiés par la base.
- 3 : insertion ok (1 user, 2 workflows, 1 run). On crée des objets, on les ajoute à la session puis `commit()`, et tout est enregistré d'un coup ou rien du tout. J'ai d'abord eu 0 run parce que je ne l'avais pas créé, et SQLAlchemy ne dit rien si un objet manque.
- 4 : ok, ça trouve bien que le workflow A. Pour le propriétaire, `wf.owner.name` suffit. Par contre pour chercher dans le json il faut utiliser `JSON_CONTAINS`, une fonction propre à MySQL, donc ce code ne marcherait pas sur une autre base.
- 5 : ok, la contrainte unique sur hook_id + external_event_id refuse le doublon. Mais `ABC2` a aussi été refusé après `abc2` : par défaut MySQL ne fait pas la différence entre majuscules et minuscules (ni les accents). Ça se corrige en changeant la collation de la colonne (`utf8mb4_bin`), mais il faut le savoir.

## PROS

- La structure est déclarée à l'avance, donc les erreurs de nom de table ou de colonne sont détectées.
- Les liens entre les données sont vérifiés par la base.
- Récupérer des données liées est simple (`wf.owner.name`).
- Les transactions : soit tout est enregistré, soit rien.
- Le refus des doublons fonctionne nativement avec une contrainte unique.

## CONS

- Longueur obligatoire pour chaque colonne texte.
- La recherche dans le json passe par une fonction propre à MySQL (`JSON_CONTAINS`), pas par SQLAlchemy directement.
- Par défaut, `abc2` et `ABC2` sont considérés comme identiques. Pour nos hooks, ça veut dire qu'un nouvel événement pourrait être ignoré sans aucune erreur.
- Un objet oublié dans la session n'est pas enregistré, sans aucun message.