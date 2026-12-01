# Spike MongoDB

MongoDB 8.3.17 (Docker `mongo:8`), Python 3.14 + pymongo, sous WSL.

Résultat : 6/6 étapes faites.

## Étapes

- 0 : docker compose up, ok. L'image a mis ~20s à se télécharger.
- 1 : connexion ok, version 8.3.17.
- 2 : rien à créer, les collections se créent toutes seules quand on insère. J'ai mis un drop_database au début pour repartir de zéro à chaque fois.
- 3 : insertion ok (1 user, 2 workflows, 1 run). Le lien entre workflow et user c'est juste un owner_id, mongo ne vérifie pas si l'id existe.
- 4 : ok, ça trouve bien que le workflow A. Chercher dans le json c'est simple (`"definition.nodes.type": "send_mail"`), par contre pour récupérer le nom du user il faut faire une agrégation avec $match, $lookup et $unwind, j'ai trouvé ça compliqué.
- 5 : ok, avec un index unique sur hook_id + external_event_id la base refuse le doublon (DuplicateKeyError).

## PROS

- Mise en place rapide : un `docker compose up` et la base tourne, rien d'autre à configurer.
- Pas de schéma à écrire : on insère directement des dictionnaires Python, les collections se créent toutes seules.
- Le refus des doublons fonctionne nativement : avec un index unique, la base bloque le 2e événement avec une erreur claire (`DuplicateKeyError`).

## CONS

- Impossible de trouver une documentation simple avec uniquement du code. La plupart des résultats renvoyaient vers le site de MongoDB, qui pousse à passer par leur interface et par une vidéo YouTube.
- Deux fautes de frappe d'une fonction m'ont donné une erreur "object is not callable" au lieu de dire que la fonction n'existe pas. PyMongo prend n'importe quel nom inconnu pour une base ou une collection, donc une faute dans un nom de collection en crée une nouvelle sans aucune erreur.
- La manière de coder ne m'a pas paru claire en général.
