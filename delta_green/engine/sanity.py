"""Sanity system — SAN loss, temporary insanity, disorders, breaking point."""

from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum

from .dice import check, roll_damage


class SanitySourceType(Enum):
    VIOLENCE = "violence"
    HELPLESSNESS = "helplessness"
    UNNATURAL = "unnatural"


DISORDERS_BY_SOURCE = {
    "violence": [
        "Intermittent Explosive Disorder",
        "PTSD — flashbacks to violence witnessed",
        "Obsessive-compulsive checking (locks, weapons, exits)",
        "Dissociative episodes during confrontation",
    ],
    "helplessness": [
        "Major Depressive Episode",
        "Generalized Anxiety Disorder",
        "Learned helplessness — difficulty making decisions",
        "Depersonalization — feeling detached from your own body",
    ],
    "unnatural": [
        "Paranoid Delusions — they're watching, always",
        "Obsession with forbidden knowledge",
        "Nightmares that bleed into waking hours",
        "Phobia tied to the entity encountered",
    ],
}

DISORDERS_BY_FEAR = {
    "Darkness": "Nyctophobia — debilitating fear of darkness",
    "Loss of control": "Dissociative Identity Disorder",
    "Insects": "Entomophobia — severe insect phobia with hallucinations",
    "Drowning": "Aquaphobia — panic at the sight of deep water",
    "Being forgotten": "Pathological need for documentation and proof of existence",
    "Confinement": "Claustrophobia — inability to enter enclosed spaces",
    "The dead returning": "Necrophobia — terror of corpses and the recently deceased",
    "Being changed": "Body dysmorphia — compulsive self-examination",
}

TEMPORARY_INSANITY_EFFECTS = {
    "flee": [
        "You bolt. Your legs move before your mind catches up.",
        "Blind panic. You run until you physically can't anymore.",
        "You scramble away, knocking things over, not caring where you go.",
    ],
    "fight": [
        "Red descends. You lash out at the nearest moving thing.",
        "Your hands find a weapon — anything — and you swing.",
        "Violence erupts from you like a reflex. Friend or foe, it doesn't matter.",
    ],
    "submit": [
        "You freeze. The world goes grey and distant.",
        "Your body locks up. You can hear everything but can't move.",
        "You drop to the ground, curling inward. The world fades.",
    ],
}


@dataclass
class SanityResult:
    """Result of a sanity check."""
    san_check_succeeded: bool
    roll: int
    san_lost: int
    triggered_temporary_insanity: bool
    temporary_insanity_text: str | None
    reached_breaking_point: bool
    disorder_gained: str | None
    bond_broken_name: str | None  # If SAN hitting 0 on a bond
    adapted: bool  # Did the character become adapted?


def apply_san_loss(
    character,
    success_loss: str | int,
    failure_loss: str | int,
    source_type: str,
) -> SanityResult:
    """Roll a SAN check and apply the result.

    success_loss / failure_loss: either an int or a dice notation like '1d6'.
    """
    san_check = check(character.sanity)

    if san_check.succeeded:
        loss = _resolve_loss(success_loss)
    else:
        loss = _resolve_loss(failure_loss)

    # Adapted characters take no SAN loss from this source type
    if source_type in character.adapted_to:
        loss = 0

    # Track adaptation progress
    triggered_insanity = False
    insanity_text = None
    adapted = False

    if loss > 0 and source_type not in character.adapted_to:
        if loss < 5:
            progress = character.adaptation_progress.get(source_type, 0) + 1
            character.adaptation_progress[source_type] = progress
            if progress >= 3:
                character.adapted_to.append(source_type)
                character.adaptation_progress[source_type] = 0
                adapted = True
        else:
            # Reset adaptation progress on major loss
            character.adaptation_progress[source_type] = 0

    # Check for temporary insanity (5+ SAN lost at once)
    if loss >= 5:
        triggered_insanity = True
        panic = character.panic_response or "flee"
        effects = TEMPORARY_INSANITY_EFFECTS.get(panic, TEMPORARY_INSANITY_EFFECTS["flee"])
        insanity_text = random.choice(effects)

    # Apply the loss
    old_san = character.sanity
    character.sanity = max(0, character.sanity - loss)

    # Check for breaking point
    reached_bp = False
    disorder = None
    if character.sanity <= character.breaking_point and old_san > character.breaking_point:
        reached_bp = True
        disorder = _select_disorder(source_type, character.greatest_fear)
        # Set new breaking point
        character.breaking_point = max(0, character.breaking_point - character.power)

    # Check if any bonds break at SAN 0
    bond_broken = None
    if character.sanity <= 0:
        for bond in character.bonds:
            if not bond.is_broken:
                bond_broken = bond.name
                break

    return SanityResult(
        san_check_succeeded=san_check.succeeded,
        roll=san_check.roll,
        san_lost=loss,
        triggered_temporary_insanity=triggered_insanity,
        temporary_insanity_text=insanity_text,
        reached_breaking_point=reached_bp,
        disorder_gained=disorder,
        bond_broken_name=bond_broken,
        adapted=adapted,
    )


def _resolve_loss(value: str | int) -> int:
    """Resolve a SAN loss value — either a fixed int or dice notation."""
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        if value.isdigit():
            return int(value)
        return roll_damage(value)
    return 0


def _select_disorder(source_type: str, greatest_fear: str) -> str:
    """Select an appropriate disorder based on source and fear."""
    # Check if fear matches a specific disorder
    for fear_key, disorder in DISORDERS_BY_FEAR.items():
        if fear_key.lower() in greatest_fear.lower():
            return disorder

    # Fall back to source-type disorders
    disorders = DISORDERS_BY_SOURCE.get(source_type, DISORDERS_BY_SOURCE["violence"])
    return random.choice(disorders)
