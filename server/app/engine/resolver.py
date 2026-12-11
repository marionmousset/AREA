"""Remplacement des références {{ node.key }} par les vraies valeurs, à l'exécution.

Substitution de données uniquement : le contenu d'un {{ }} n'est jamais exécuté,
seule la forme node.key est acceptée (voir references.py).

Règle de la valeur manquante : si la clé n'a pas été publiée ou vaut None,
le run échoue avec MissingValueError. "", 0 et False sont de vraies valeurs et passent.
"""

import re
from typing import Any

from app.engine.references import PLACEHOLDER, parse_reference

# valeurs publiées pendant le run : {"trigger": {"title": "Bug"}, "issue": {"url": "..."}}
Values = dict[str, dict[str, Any]]

class MissingValueError(Exception):
    """Une référence pointe vers une valeur absente au moment de l'exécution."""

    def __init__(self, node: str, key: str) -> None:
        # à utiliser pour les logs
        self.node = node
        self.key = key
        super().__init__(f"Missing value for [{node}.{key}].")

def _get_value(values: Values, node: str, key: str) -> Any:
    """Renvoie la valeur publiée par `node` sous `key`, ou lève MissingValueError."""

    # .get(node, {}) : un node absent donne un dict vide, donc une clé introuvable
    value = values.get(node, {}).get(key)

    if value is None:
        raise MissingValueError(node, key)
    return value

def _resolve_text(text: str, values: Values) -> Any:
    """Remplace les {{ node.key }} d'un texte par leurs valeurs.
    - Le texte n'est qu'une référence ("{{ trigger.temperature }}") : on renvoie
        la valeur telle quelle, en gardant son type (12 reste un nombre).
    - La référence est au milieu d'un texte ("Il fait {{ trigger.temperature }}°") :
        la valeur est convertie en texte et insérée.
    """

    #cas où tout le texte est une seule ref
    whole = PLACEHOLDER.fullmatch(text)
    if whole:
        ref = parse_reference(whole.group(1))
        if ref:
            return _get_value(values, *ref)

    def replace(match: re.Match[str]) -> str:
        ref = parse_reference(match.group(1))
        if ref is None:
            return match.group(0)
        return str(_get_value(values, *ref))

    return PLACEHOLDER.sub(replace, text)

def resolve(value: Any, values: Values) -> Any:
    """Renvoie une copie de `value` où chaque {{ node.key }} est remplacé par sa valeur.
    Point d'entrée du resolver : l'exécuteur l'appelle sur les params d'un node,
    juste avant `execute`. Lève MissingValueError si une valeur manque.
    """

    # un texte
    if isinstance(value, str):
        return _resolve_text(value, values)

    # un dict
    if isinstance(value, dict):
        return {key: resolve(item, values) for key, item in value.items()}

    # une liste
    if isinstance(value, list):
        return [resolve(item, values) for item in value]

    return value

