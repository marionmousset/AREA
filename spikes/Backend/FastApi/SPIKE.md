J'ai utilisé FastApi + Uvicorn

**Positif** :
- Swagger integré (url/docs)
- OpenAPI integré (url/openapi.json) -> demandé par le sujet
- syntax intuitive
- beaucoup de documentations (grosse fanbase)
- permet de lancer des tests facilement pour les requêtes : https://fastapi.tiangolo.com/tutorial/testing/

Avec les infos de : https://dev.to/fuadrafid/fastapi-the-good-the-bad-and-the-ugly-20ob

- d'après les calculs, c'est le framework le plus rapide de ceux de python :

| Framework | Case a | Case b |
| --- | --- | --- |
| FastApi | 17 ms | 6.2 ms |
| Django | 517.2 ms | 8.834 ms |
| Flask | 507.2 ms | 508.9 ms |

a. Average time for the first call after server start up.  
b. Average time for consecutive calls after the first call.

**Négatif**:
- le main peut devenir très rapidement "surstimulant", dans le sens où tout est lié à FastApi app
    - on peut utiliser APIRouter pour contrer ça, ça permet de découper FastApi dans d'autres fichiers
- très chiant d'avoir des messages custom pour les erreurs à envoyer au frontend

**Temps**:
- ça m'a pris 10 minutes maximum à mettre en place
- le plus long c'était de comprendre la différence entre ces deux commandes de lancement:
    - python main.py
    - fastapi dev main.py