"""Tests du resolver {{ node.key }} : remplacement des valeurs et règle de la valeur manquante."""

import pytest

from app.engine.resolver import MissingValueError, resolve

# valeurs publiées pendant un run fictif
VALUES = {
    "trigger": {"title": "Bug login", "temperature": 12, "body": ""},
    "issue": {"url": "https://github.com/x/1"},
}


def test_text_without_reference_is_unchanged():
    """Un texte sans {{ }} est renvoyé tel quel."""
    assert resolve("Bonjour", VALUES) == "Bonjour"


def test_single_reference_keeps_type():
    """Une référence seule garde le type de la valeur (nombre)."""
    assert resolve("{{ trigger.temperature }}", VALUES) == 12


def test_references_inside_text_are_converted():
    """Des références au milieu d'un texte sont converties en texte et insérées."""
    text = "{{ trigger.title }} : {{ trigger.temperature }}°"
    assert resolve(text, VALUES) == "Bug login : 12°"


def test_nested_params_are_resolved():
    """Les dicts et listes imbriqués sont parcourus, les non-textes renvoyés tels quels."""
    params = {"subject": "{{ trigger.title }}", "links": ["{{ issue.url }}"], "count": 3}
    assert resolve(params, VALUES) == {
        "subject": "Bug login",
        "links": ["https://github.com/x/1"],
        "count": 3,
    }


def test_params_are_not_modified():
    """Le resolver renvoie une copie : les params du workflow gardent leurs {{ }}."""
    params = {"subject": "{{ trigger.title }}"}
    resolve(params, VALUES)
    assert params == {"subject": "{{ trigger.title }}"}


def test_empty_string_is_a_real_value():
    """Une chaîne vide (mail sans body) n'est pas une valeur manquante."""
    assert resolve("{{ trigger.body }}", VALUES) == ""


@pytest.mark.parametrize(
    "text",
    [
        # clé non publiée par le node
        "{{ trigger.author }}",
        # node qui n'a rien publié
        "{{ notify.url }}",
    ],
)
def test_missing_value_fails(text):
    """Une valeur absente fait échouer le run avec MissingValueError."""
    with pytest.raises(MissingValueError):
        resolve(text, VALUES)


def test_none_is_missing():
    """Une valeur None est considérée comme manquante."""
    with pytest.raises(MissingValueError):
        resolve("{{ trigger.subject }}", {"trigger": {"subject": None}})