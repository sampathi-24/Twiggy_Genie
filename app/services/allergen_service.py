"""Conservative allergen normalization shared by menu and commerce services.

Known synonyms are grouped only when they are direct naming variants. The broad
"shellfish" category covers crustaceans and mollusks; fish and other allergens
remain separate. Unknown labels are compared literally after normalization.
"""

from __future__ import annotations

import re


def _normalize(value: object) -> str:
    text = str(value or "").strip().casefold()
    text = re.sub(r"[_-]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


# Canonical groups intentionally avoid broad guesses such as seafood == shellfish.
_ALIAS_GROUPS: dict[str, set[str]] = {
    "prawn_shrimp": {
        "prawn", "prawns", "shrimp", "shrimps",
    },
    "crab": {"crab", "crabs"},
    "lobster": {"lobster", "lobsters"},
    "crayfish": {"crayfish", "crawfish", "crawdads"},
    "clam": {"clam", "clams"},
    "mussel": {"mussel", "mussels"},
    "oyster": {"oyster", "oysters"},
    "scallop": {"scallop", "scallops"},
    "squid": {"squid"},
    "octopus": {"octopus"},
    "abalone": {"abalone"},
}

_ALIAS_TO_GROUP = {
    alias: group
    for group, aliases in _ALIAS_GROUPS.items()
    for alias in aliases
}

_CRUSTACEAN_GROUPS = {"prawn_shrimp", "crab", "lobster", "crayfish"}
_MOLLUSK_GROUPS = {
    "clam", "mussel", "oyster", "scallop", "squid", "octopus", "abalone"
}


def _expand(value: object) -> set[str]:
    label = _normalize(value)
    if not label:
        return set()

    if label in {"shellfish", "shell fish", "shellfishes"}:
        return {"shellfish", "crustacean", "mollusk", *_CRUSTACEAN_GROUPS, *_MOLLUSK_GROUPS}

    if label in {"crustacean", "crustaceans"}:
        return {"crustacean", *_CRUSTACEAN_GROUPS}

    if label in {"mollusk", "mollusks", "mollusc", "molluscs"}:
        return {"mollusk", *_MOLLUSK_GROUPS}

    group = _ALIAS_TO_GROUP.get(label)
    if group:
        return {group}

    return {label}


def allergens_conflict(user_allergens, dish_allergens) -> bool:
    """Return True when dish allergen labels conflict with user restrictions."""
    restricted = set()
    for allergen in (user_allergens or []):
        restricted.update(_expand(allergen))

    present = set()
    for allergen in (dish_allergens or []):
        present.update(_expand(allergen))

    return bool(restricted.intersection(present))
