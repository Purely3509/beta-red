"""Dice rolling and skill check resolution for Delta Green."""

import random
from dataclasses import dataclass
from enum import Enum


class Outcome(Enum):
    CRITICAL_SUCCESS = "critical_success"
    SUCCESS = "success"
    FAILURE = "failure"
    FUMBLE = "fumble"


@dataclass
class CheckResult:
    roll: int
    target: int
    outcome: Outcome

    @property
    def is_critical(self) -> bool:
        return self.outcome == Outcome.CRITICAL_SUCCESS

    @property
    def is_fumble(self) -> bool:
        return self.outcome == Outcome.FUMBLE

    @property
    def succeeded(self) -> bool:
        return self.outcome in (Outcome.CRITICAL_SUCCESS, Outcome.SUCCESS)


@dataclass
class OpposedResult:
    attacker: CheckResult
    defender: CheckResult
    winner: str  # "attacker", "defender", or "tie"


def roll_d100() -> int:
    return random.randint(1, 100)


def roll_d10() -> int:
    return random.randint(1, 10)


def roll_d6() -> int:
    return random.randint(1, 6)


def roll_d4() -> int:
    return random.randint(1, 4)


def roll_d8() -> int:
    return random.randint(1, 8)


def _is_matching_digits(roll: int) -> bool:
    """Check if a d100 roll has matching digits (11, 22, 33, etc.) or is 100."""
    if roll == 100:
        return True
    return roll % 11 == 0


def check(skill_value: int, modifier: int = 0) -> CheckResult:
    """Perform a d100 skill check against a target number.

    Critical success: roll is 01 OR matching digits AND success.
    Fumble: roll is 100 OR matching digits AND failure.
    """
    modifier = max(-40, min(40, modifier))
    target = max(1, min(99, skill_value + modifier))
    roll = roll_d100()

    success = roll <= target
    matching = _is_matching_digits(roll)

    if roll == 1:
        outcome = Outcome.CRITICAL_SUCCESS
    elif roll == 100:
        outcome = Outcome.FUMBLE
    elif matching and success:
        outcome = Outcome.CRITICAL_SUCCESS
    elif matching and not success:
        outcome = Outcome.FUMBLE
    elif success:
        outcome = Outcome.SUCCESS
    else:
        outcome = Outcome.FAILURE

    return CheckResult(roll=roll, target=target, outcome=outcome)


def opposed_check(attacker_skill: int, defender_skill: int) -> OpposedResult:
    """Resolve an opposed skill check. Both sides roll; highest success wins."""
    atk = check(attacker_skill)
    dfn = check(defender_skill)

    if atk.succeeded and not dfn.succeeded:
        winner = "attacker"
    elif dfn.succeeded and not atk.succeeded:
        winner = "defender"
    elif atk.succeeded and dfn.succeeded:
        # Both succeeded — higher roll wins (closer to target still counts)
        if atk.is_critical and not dfn.is_critical:
            winner = "attacker"
        elif dfn.is_critical and not atk.is_critical:
            winner = "defender"
        elif atk.roll >= dfn.roll:
            winner = "attacker"
        else:
            winner = "defender"
    else:
        # Both failed — attacker wins ties on mutual failure
        winner = "attacker"

    return OpposedResult(attacker=atk, defender=dfn, winner=winner)


def luck_roll() -> CheckResult:
    """Flat 50% luck roll."""
    return check(50)


def roll_damage(notation: str) -> int:
    """Roll damage from a string like '1d6', '2d4', '1d8+1'."""
    notation = notation.strip().lower()

    bonus = 0
    if "+" in notation:
        parts = notation.split("+")
        notation = parts[0]
        bonus = int(parts[1])
    elif "-" in notation:
        parts = notation.split("-")
        notation = parts[0]
        bonus = -int(parts[1])

    count_str, die_str = notation.split("d")
    count = int(count_str) if count_str else 1
    die = int(die_str)

    total = sum(random.randint(1, die) for _ in range(count)) + bonus
    return max(0, total)
