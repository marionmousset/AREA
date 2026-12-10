"""Modèle d'un workflow, tel qu'il est stocké dans `workflows.definition` (JSONB).

La forme même du modèle garantit les règles du sujet :
- chaîne linéaire : `reactions` est une liste exécutée dans l'ordre ;
- au plus une condition : `condition` est un seul champ, optionnel ;
- pas d'imbrication : les branches ne contiennent que des réactions, et extra="forbid"
  refuse toute `condition` cachée ailleurs ;
- les branches terminent le workflow : les réactions de la branche choisie (then ou else)
  sont les dernières exécutées, aucune suite commune après ;
- pas de maximum de réactions : ce sont des listes, sans limite.

Ce fichier ne vérifie que la FORME. La validation contre le registre (types existants,
action/réaction, params) se fait à part.
"""

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Operator(StrEnum):
    """Comparaisons autorisées dans une condition (liste fermée :
    toute autre valeur est refusée)."""

    # left == right
    EQUALS = "equals"
    # left != right
    NOT_EQUALS = "not_equals"
    # right est contenu dans left (ex : "urgent" dans le sujet)
    CONTAINS = "contains"
    # left > right (nombres)
    GREATER_THAN = "greater_than"
    # left < right (nombres)
    LESS_THAN = "less_than"


class StrictModel(BaseModel):
    """Classe parente de tous les modèles du workflow, jamais utilisée seule.

    - extra="forbid" : un champ inconnu (faute de frappe, condition imbriquée, 2e condition)
      provoque une erreur au lieu d'être ignoré en silence.
    - populate_by_name=True : un champ avec alias accepte aussi son nom Python
      (`else_` en plus de "else"), utile pour construire les objets dans le code et les tests.
    """

    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class NodeRef(StrictModel):
    """Un emplacement du workflow qui pointe vers un node du registre.

    Ce n'est pas le node lui-même : le même node (ex: gmail.new_email) peut être utilisé
    par plusieurs workflows, chacun avec ses propres params.
    """

    # identifiant du node dans le registre, ex : "gmail.new_email"
    type: str
    # valeurs choisies par l'utilisateur, validées par le Params du node
    params: dict[str, Any] = {}


class Condition(StrictModel):
    """Node condition : compare deux valeurs et envoie l'exécution dans une des deux branches.

    C'est le seul node qui n'est pas dans le registre : il n'en existe qu'une sorte
    (left operator right) et il n'appelle aucun service, donc ce modèle suffit à le décrire.
    Stockée dans le JSON du workflow, sans table dédiée.

    Exemple : "{{ trigger.temperature }}" greater_than 10
      -> vrai : réactions de `then` ; faux : réactions de `else`.
    Le workflow se termine au bout de la branche choisie.
    """

    # valeur testée, en général une variable : "{{ trigger.subject }}"
    left: str
    # comparaison à faire
    operator: Operator
    # valeur de référence : "urgent", 10...
    right: str | float
    # réactions exécutées si le test est vrai
    then: list[NodeRef] = []
    # réactions exécutées si le test est faux
    # "else" est un mot réservé en Python : l'attribut s'appelle else_, la clé JSON "else"
    else_: list[NodeRef] = Field(default=[], alias="else")

    @model_validator(mode="after")
    def at_least_one_branch(self) -> "Condition":
        """Règle du groupe : une branche peut être vide, pas les deux (sinon
        la condition ne sert à rien)."""
        if not self.then and not self.else_:
            raise ValueError("a condition needs at least one non-empty branch")
        return self


class WorkflowDefinition(StrictModel):
    """Le workflow complet : point d'entrée de la validation
    (model_validate valide tout l'arbre)."""

    # l'Action qui déclenche le workflow, obligatoire et unique
    trigger: NodeRef
    # chaîne linéaire, exécutée dans l'ordre
    reactions: list[NodeRef] = []
    # optionnelle, toujours après les réactions
    condition: Condition | None = None

    @model_validator(mode="after")
    def at_least_one_reaction(self) -> "WorkflowDefinition":
        """Règle du groupe : un workflow doit faire au moins une chose.
        Si une condition existe, at_least_one_branch garantit déjà qu'elle contient une réaction."""
        if not self.reactions and self.condition is None:
            raise ValueError("a workflow needs at least one reaction")
        return self
