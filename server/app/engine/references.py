"""Repérage des références {{ node.key }} dans les valeurs d'un workflow.

Une référence désigne une valeur publiée par un node précédent :
- node : "trigger" ou l'id d'une réaction ;
- key : une des clés déclarées dans les `outputs` de ce node.
Ce fichier ne fait que lire le texte : il ne remplace rien et n'exécute rien.
"""

import re
from typing import Any

# repère tous les {{ ... }}
PLACEHOLDER = re.compile(r"\{\{(.*?)\}\}")

# vérifie la forme de chaque trou
REFERENCE = re.compile(r"^\s*([a-z][a-z0-9_]*)\.([A-Za-z0-9_]+)\s*$")


def find_placeholders(value: Any) -> list[str]:
    """Renvoie le contenu de chaque {{ ... }} trouvé dans `value`, à n'importe quelle profondeur.
    Les params peuvent contenir des listes et des dicts imbriqués : on descend dedans.
    """

    # un texte, on cherche les {{ ... }}
    if isinstance(value, str):
        return PLACEHOLDER.findall(value)

    # un dict : on cherche dans chacune de ses valeurs
    if isinstance(value, dict):
        return [found for item in value.values() for found in find_placeholders(item)]

    # une liste : on cherche dans chacun de ses éléments
    if isinstance(value, list):
        return [found for item in value for found in find_placeholders(item)]

    return []


def parse_reference(placeholder: str) -> tuple[str, str] | None:
    """Découpe le contenu d'un {{ ... }} en (node, key), ou renvoie None s'il est mal formé."""

    match = REFERENCE.match(placeholder)
    if match is None:
        return None
    return match.group(1), match.group(2)
