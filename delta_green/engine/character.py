"""Character sheet, stats, creation, and archetypes."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from .bonds import Bond
from .skills import ARCHETYPES, get_default_skills


MOTIVATIONS = [
    "Protecting the innocent from things they can't understand",
    "Atoning for past failures",
    "The pursuit of forbidden knowledge",
    "Duty to country, no matter the cost",
    "Proving the impossible is real",
    "Keeping a promise to someone who didn't come back",
    "Revenge against forces that destroyed your old life",
    "The thrill of staring into the abyss",
]

FEARS = [
    "Darkness — the vast, empty kind",
    "Loss of control over your own mind",
    "Insects and crawling things",
    "Drowning or suffocation",
    "Being forgotten or erased",
    "Confinement in tight spaces",
    "The dead returning wrong",
    "Discovering you've been changed without knowing",
]

PANIC_RESPONSES = [
    ("flee", "Flee — you run from the threat"),
    ("fight", "Fight — you lash out at the nearest target"),
    ("submit", "Submit — you freeze, unable to act"),
]


def roll_stat() -> int:
    """Roll 4d6, drop lowest, for a stat value in 3-18."""
    rolls = [random.randint(1, 6) for _ in range(4)]
    rolls.sort()
    return sum(rolls[1:])


@dataclass
class Character:
    name: str = "Agent"
    archetype: str = "federal_agent"

    # Primary stats (3-18)
    strength: int = 10
    constitution: int = 10
    dexterity: int = 10
    intelligence: int = 10
    power: int = 10
    charisma: int = 10

    # Derived stats (computed after creation)
    hp: int = 0
    hp_max: int = 0
    willpower: int = 0
    wp_max: int = 0
    sanity: int = 0
    san_max: int = 99
    breaking_point: int = 0

    # Skills: skill_id -> current value
    skills: dict[str, int] = field(default_factory=dict)

    # Bonds
    bonds: list[Bond] = field(default_factory=list)

    # Personal details
    motivation: str = ""
    greatest_fear: str = ""
    panic_response: str = "flee"

    # Adaptation tracking: source_type -> count of losses without insanity
    adaptation_progress: dict[str, int] = field(default_factory=dict)
    adapted_to: list[str] = field(default_factory=list)

    # Combat state
    wounds: list[str] = field(default_factory=list)
    modifier_penalty: int = 0

    def compute_derived(self) -> None:
        """Compute HP, WP, SAN, and breaking point from primary stats."""
        self.hp_max = math.ceil((self.strength + self.constitution) / 2)
        self.hp = self.hp if self.hp > 0 else self.hp_max
        self.wp_max = self.power
        self.willpower = self.willpower if self.willpower > 0 else self.wp_max
        if self.sanity == 0:
            self.sanity = self.power * 5
        self.breaking_point = self.sanity - self.power

    def get_skill(self, skill_id: str) -> int:
        """Get current skill value including any temporary penalties."""
        base = self.skills.get(skill_id, 0)
        return max(0, base - self.modifier_penalty)

    def is_alive(self) -> bool:
        return self.hp > 0

    def is_sane(self) -> bool:
        return self.sanity > 0

    def stat_value(self, stat_name: str) -> int:
        """Get a primary stat by name string."""
        mapping = {
            "str": self.strength, "strength": self.strength,
            "con": self.constitution, "constitution": self.constitution,
            "dex": self.dexterity, "dexterity": self.dexterity,
            "int": self.intelligence, "intelligence": self.intelligence,
            "pow": self.power, "power": self.power,
            "cha": self.charisma, "charisma": self.charisma,
        }
        return mapping.get(stat_name.lower(), 0)

    def to_dict(self) -> dict:
        """Serialize to a JSON-safe dict."""
        return {
            "name": self.name,
            "archetype": self.archetype,
            "strength": self.strength,
            "constitution": self.constitution,
            "dexterity": self.dexterity,
            "intelligence": self.intelligence,
            "power": self.power,
            "charisma": self.charisma,
            "hp": self.hp,
            "hp_max": self.hp_max,
            "willpower": self.willpower,
            "wp_max": self.wp_max,
            "sanity": self.sanity,
            "san_max": self.san_max,
            "breaking_point": self.breaking_point,
            "skills": self.skills,
            "bonds": [b.to_dict() for b in self.bonds],
            "motivation": self.motivation,
            "greatest_fear": self.greatest_fear,
            "panic_response": self.panic_response,
            "adaptation_progress": self.adaptation_progress,
            "adapted_to": self.adapted_to,
            "wounds": self.wounds,
            "modifier_penalty": self.modifier_penalty,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Character":
        """Deserialize from a dict."""
        bonds = [Bond(**b) for b in data.get("bonds", [])]
        c = cls(
            name=data.get("name", "Agent"),
            archetype=data.get("archetype", "federal_agent"),
            strength=data.get("strength", 10),
            constitution=data.get("constitution", 10),
            dexterity=data.get("dexterity", 10),
            intelligence=data.get("intelligence", 10),
            power=data.get("power", 10),
            charisma=data.get("charisma", 10),
            hp=data.get("hp", 0),
            hp_max=data.get("hp_max", 0),
            willpower=data.get("willpower", 0),
            wp_max=data.get("wp_max", 0),
            sanity=data.get("sanity", 0),
            san_max=data.get("san_max", 99),
            breaking_point=data.get("breaking_point", 0),
            skills=data.get("skills", {}),
            bonds=bonds,
            motivation=data.get("motivation", ""),
            greatest_fear=data.get("greatest_fear", ""),
            panic_response=data.get("panic_response", "flee"),
            adaptation_progress=data.get("adaptation_progress", {}),
            adapted_to=data.get("adapted_to", []),
            wounds=data.get("wounds", []),
            modifier_penalty=data.get("modifier_penalty", 0),
        )
        return c


def create_test_character() -> Character:
    """Create a max-stats test character for editor test-play."""
    c = Character(name="TEST AGENT", archetype="federal_agent")

    # Max primary stats
    c.strength = 18
    c.constitution = 18
    c.dexterity = 18
    c.intelligence = 18
    c.power = 18
    c.charisma = 18

    # All skills at 99
    c.skills = get_default_skills()
    for skill_id in c.skills:
        c.skills[skill_id] = 99

    # Compute derived stats
    c.compute_derived()

    # Bonds
    c.bonds = [
        Bond(name="Test Bond A", score=18),
        Bond(name="Test Bond B", score=18),
        Bond(name="Test Bond C", score=18),
    ]

    c.motivation = "Testing scenarios"
    c.greatest_fear = "Bugs in the story graph"
    c.panic_response = "fight"

    return c


def create_character(name: str, archetype: str) -> Character:
    """Create a new character with rolled stats and archetype skills."""
    c = Character(name=name, archetype=archetype)

    # Roll primary stats
    c.strength = roll_stat()
    c.constitution = roll_stat()
    c.dexterity = roll_stat()
    c.intelligence = roll_stat()
    c.power = roll_stat()
    c.charisma = roll_stat()

    # Set skills: start from defaults, apply archetype bonuses
    c.skills = get_default_skills()
    archetype_skills = ARCHETYPES.get(archetype, {})
    for skill_id, value in archetype_skills.items():
        c.skills[skill_id] = max(c.skills.get(skill_id, 0), value)

    # Compute derived stats
    c.compute_derived()

    # Default bonds (empty, to be filled by player)
    c.bonds = [
        Bond(name="", score=c.charisma),
        Bond(name="", score=c.charisma),
        Bond(name="", score=c.charisma),
    ]

    return c
