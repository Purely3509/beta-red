"""Light combat — skill check sequences with narrative framing."""

from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum

from .dice import check, opposed_check, roll_d100, roll_damage, CheckResult, Outcome


class ThreatLevel(Enum):
    LIGHT = "light"          # 1d4 damage
    MODERATE = "moderate"    # 1d6 damage
    SEVERE = "severe"        # 1d8 damage
    LETHAL = "lethal"        # Lethality roll


class Approach(Enum):
    FIGHT = "fight"
    EVADE = "evade"
    OUTSMART = "outsmart"


APPROACH_SKILLS = {
    Approach.FIGHT: ["firearms", "melee_weapons", "unarmed_combat"],
    Approach.EVADE: ["dodge", "athletics"],
    Approach.OUTSMART: ["stealth", "humint"],
}

THREAT_DAMAGE = {
    ThreatLevel.LIGHT: "1d4",
    ThreatLevel.MODERATE: "1d6",
    ThreatLevel.SEVERE: "1d8",
}


@dataclass
class CombatRound:
    """Result of a single combat exchange."""
    approach: Approach
    skill_used: str
    check_result: CheckResult
    damage_taken: int
    damage_notation: str
    is_lethal: bool
    lethality_roll: int | None
    narrative: str
    wounded: bool


@dataclass
class CombatResult:
    """Full result of a combat encounter."""
    rounds: list[CombatRound]
    survived: bool
    total_damage: int
    wounds_gained: list[str]


COMBAT_NARRATIVES = {
    Approach.FIGHT: {
        "critical_success": [
            "Your training takes over. The shot is perfect — center mass.",
            "A brutal, efficient strike. They never saw it coming.",
        ],
        "success": [
            "You connect. They stagger back, hurt but not finished.",
            "Your attack lands true. Blood. Movement. You press the advantage.",
        ],
        "failure": [
            "You swing wide. They close the distance before you can recover.",
            "The shot goes wide. Return fire tears through the space you just occupied.",
        ],
        "fumble": [
            "Your weapon jams at the worst possible moment.",
            "You slip. The world tilts. They're on you before you hit the ground.",
        ],
    },
    Approach.EVADE: {
        "critical_success": [
            "You vanish like smoke. They're shooting at where you were three seconds ago.",
            "Over the wall, through the gap, gone. They won't catch you.",
        ],
        "success": [
            "You dodge the worst of it, but it's close. Too close.",
            "You roll aside at the last moment. Something tears at your sleeve.",
        ],
        "failure": [
            "Not fast enough. The impact spins you around.",
            "You stumble. They capitalize on the opening.",
        ],
        "fumble": [
            "You run straight into a dead end. Nowhere left to go.",
            "Your foot catches. You go down hard.",
        ],
    },
    Approach.OUTSMART: {
        "critical_success": [
            "They don't even know you're there. You control this situation completely.",
            "Misdirection. They look left. You go right. It's almost too easy.",
        ],
        "success": [
            "Your bluff works — for now. You've bought time.",
            "They hesitate. That moment of doubt is all you need.",
        ],
        "failure": [
            "They see through it. Your clever plan unravels in an instant.",
            "Not convincing enough. They advance.",
        ],
        "fumble": [
            "Your plan backfires spectacularly. You've made things worse.",
            "They were expecting exactly this. It was a trap.",
        ],
    },
}


def get_best_skill(character, approach: Approach) -> tuple[str, int]:
    """Find the character's best skill for a given approach."""
    skills = APPROACH_SKILLS[approach]
    best_id = skills[0]
    best_val = character.get_skill(skills[0])
    for sid in skills[1:]:
        val = character.get_skill(sid)
        if val > best_val:
            best_id = sid
            best_val = val
    return best_id, best_val


def resolve_combat_round(
    character,
    approach: Approach,
    threat_level: ThreatLevel,
    enemy_skill: int = 40,
    lethality: int = 0,
) -> CombatRound:
    """Resolve one round of combat."""
    skill_id, skill_val = get_best_skill(character, approach)

    result = opposed_check(skill_val, enemy_skill)
    player_won = result.winner == "attacker"
    player_check = result.attacker

    damage = 0
    damage_notation = ""
    is_lethal = False
    lethal_roll = None
    wounded = False

    if not player_won:
        if threat_level == ThreatLevel.LETHAL and lethality > 0:
            is_lethal = True
            lethal_roll = roll_d100()
            if lethal_roll <= lethality:
                damage = character.hp  # Lethal — instant death
            else:
                # Failed lethality — still takes sum of digits as damage
                damage = (lethal_roll // 10) + (lethal_roll % 10)
            damage_notation = f"Lethality {lethality}%"
        else:
            damage_notation = THREAT_DAMAGE.get(threat_level, "1d6")
            damage = roll_damage(damage_notation)

        character.hp = max(0, character.hp - damage)

        if damage >= character.hp_max // 2:
            wounded = True
            character.modifier_penalty += 20
            wound_desc = f"Wounded ({damage} damage)"
            character.wounds.append(wound_desc)

    # Narrative
    outcome_key = player_check.outcome.value
    narratives = COMBAT_NARRATIVES[approach][outcome_key]
    narrative = random.choice(narratives)

    return CombatRound(
        approach=approach,
        skill_used=skill_id,
        check_result=player_check,
        damage_taken=damage,
        damage_notation=damage_notation,
        is_lethal=is_lethal,
        lethality_roll=lethal_roll,
        narrative=narrative,
        wounded=wounded,
    )


def resolve_combat_encounter(
    character,
    approaches: list[Approach],
    threat_level: ThreatLevel,
    enemy_skill: int = 40,
    lethality: int = 0,
) -> CombatResult:
    """Resolve a full combat encounter (1-3 rounds)."""
    rounds: list[CombatRound] = []
    total_damage = 0
    wounds: list[str] = []

    for approach in approaches:
        if not character.is_alive():
            break

        rnd = resolve_combat_round(
            character, approach, threat_level, enemy_skill, lethality
        )
        rounds.append(rnd)
        total_damage += rnd.damage_taken
        if rnd.wounded:
            wounds.append(f"Round {len(rounds)}: {rnd.damage_taken} damage")

    return CombatResult(
        rounds=rounds,
        survived=character.is_alive(),
        total_damage=total_damage,
        wounds_gained=wounds,
    )
