"""Lance un workflow enregistré et écrit son run dans la table `runs`.
Couche autour de l'exécuteur : c'est ici, et seulement ici, que l'on touche la base
et les vrais tokens. L'exécuteur, lui, reste testable sans Postgres.
"""

import asyncio
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.connectors.oauth import get_valid_access_token
from app.core.config import Settings
from app.engine.executor import execute_workflow
from app.engine.registry import NodeRegistry
from app.engine.workflow import WorkflowDefinition
from app.models.run import Run, RunStatus
from app.models.workflow import Workflow


def fake_token(service: str) -> str:
    """Créer un faux token pour les services sans oauth genre météo
    Avec la date, l'heure et le nom du service pour qu'ils soient tous distinct"""

    created_at = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    return f"{created_at}-{service}"

async def run_workflow(
        db: Session,
        workflow: Workflow,
        trigger_outputs: dict[str, Any],
        registry: NodeRegistry,
        settings: Settings
) -> Run:
    """Exécute `workflow` avec ce que son trigger a publié et renvoie le run enregistré."""

    # run créer directement en RUNNING et si ça crash, on sait quand ça arrive
    run = Run(workflow_id=workflow.id, status=RunStatus.RUNNING)
    db.add(run)
    db.commit()

    async def get_token(service: str) -> str:
        """Token de l'utilisateur pour `service`, factice si le service n'a pas d'OAuth."""

        if settings.oauth_provider(service) is None:
            return fake_token(service)
        # fonction synchrone (base + réseau pour rafraîchir) : lancée dans un thread
        # pour ne pas bloquer le serveur pendant l'attente
        return await asyncio.to_thread(get_valid_access_token, db, workflow.user_id, service,
                                    settings)

    # la définition a été validée à l'enregistrement : on la relit en objet Python
    definition = WorkflowDefinition.model_validate(workflow.definition)
    result = await execute_workflow(definition, trigger_outputs, registry, get_token)

    run.status = result.status
    run.node_results = result.node_results
    run.error = result.error
    run.finished_at = datetime.now(UTC)
    db.commit()
    return run