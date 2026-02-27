"""Skill definitions and base ratings for Delta Green agents."""

from dataclasses import dataclass, field
from enum import Enum


class SkillCategory(Enum):
    COMBAT = "combat"
    INVESTIGATION = "investigation"
    INTERPERSONAL = "interpersonal"
    SURVIVAL = "survival"
    TECHNICAL = "technical"
    KNOWLEDGE = "knowledge"


@dataclass
class SkillDef:
    name: str
    base: int
    category: SkillCategory
    description: str = ""


# All Delta Green skills with base ratings
SKILL_DEFINITIONS: dict[str, SkillDef] = {
    # Combat
    "firearms": SkillDef("Firearms", 20, SkillCategory.COMBAT, "Shooting handguns, rifles, and shotguns"),
    "melee_weapons": SkillDef("Melee Weapons", 30, SkillCategory.COMBAT, "Fighting with knives, clubs, and improvised weapons"),
    "unarmed_combat": SkillDef("Unarmed Combat", 40, SkillCategory.COMBAT, "Hand-to-hand fighting"),
    "dodge": SkillDef("Dodge", 30, SkillCategory.COMBAT, "Evading attacks and hazards"),

    # Investigation
    "alertness": SkillDef("Alertness", 20, SkillCategory.INVESTIGATION, "Noticing things through senses"),
    "search": SkillDef("Search", 20, SkillCategory.INVESTIGATION, "Deliberately searching an area"),
    "forensics": SkillDef("Forensics", 0, SkillCategory.INVESTIGATION, "Analyzing crime scenes and evidence"),
    "sigint": SkillDef("SIGINT", 0, SkillCategory.INVESTIGATION, "Signals intelligence and electronic surveillance"),

    # Interpersonal
    "humint": SkillDef("HUMINT", 10, SkillCategory.INTERPERSONAL, "Reading people, detecting lies, eliciting information"),
    "persuade": SkillDef("Persuade", 20, SkillCategory.INTERPERSONAL, "Convincing others through argument or charm"),
    "bureaucracy": SkillDef("Bureaucracy", 10, SkillCategory.INTERPERSONAL, "Navigating organizations and red tape"),

    # Survival
    "athletics": SkillDef("Athletics", 30, SkillCategory.SURVIVAL, "Running, climbing, swimming, jumping"),
    "drive": SkillDef("Drive", 20, SkillCategory.SURVIVAL, "Operating ground vehicles"),
    "stealth": SkillDef("Stealth", 10, SkillCategory.SURVIVAL, "Moving unseen and unheard"),
    "navigate": SkillDef("Navigate", 10, SkillCategory.SURVIVAL, "Finding your way in unfamiliar territory"),
    "survival": SkillDef("Survival", 10, SkillCategory.SURVIVAL, "Enduring harsh conditions"),
    "swim": SkillDef("Swim", 20, SkillCategory.SURVIVAL, "Swimming and underwater operations"),

    # Technical
    "computer_science": SkillDef("Computer Science", 0, SkillCategory.TECHNICAL, "Programming, hacking, digital forensics"),
    "demolitions": SkillDef("Demolitions", 0, SkillCategory.TECHNICAL, "Explosives and breaching"),
    "first_aid": SkillDef("First Aid", 10, SkillCategory.TECHNICAL, "Emergency medical treatment"),
    "medicine": SkillDef("Medicine", 0, SkillCategory.TECHNICAL, "Advanced medical knowledge and surgery"),
    "pharmacy": SkillDef("Pharmacy", 0, SkillCategory.TECHNICAL, "Knowledge of drugs and their effects"),
    "craft": SkillDef("Craft", 0, SkillCategory.TECHNICAL, "Making and repairing things"),
    "heavy_machinery": SkillDef("Heavy Machinery", 10, SkillCategory.TECHNICAL, "Operating heavy equipment"),

    # Knowledge
    "science": SkillDef("Science", 0, SkillCategory.KNOWLEDGE, "Scientific knowledge and method"),
    "law": SkillDef("Law", 0, SkillCategory.KNOWLEDGE, "Legal knowledge and procedure"),
    "foreign_language": SkillDef("Foreign Language", 0, SkillCategory.KNOWLEDGE, "Speaking non-native languages"),
    "history": SkillDef("History", 10, SkillCategory.KNOWLEDGE, "Historical knowledge"),
    "occult": SkillDef("Occult", 10, SkillCategory.KNOWLEDGE, "Knowledge of the paranormal and mythos"),
    "military_science": SkillDef("Military Science", 0, SkillCategory.KNOWLEDGE, "Tactics, strategy, military operations"),
    "unnatural": SkillDef("Unnatural", 0, SkillCategory.KNOWLEDGE, "Forbidden knowledge of cosmic horrors"),
}


def get_default_skills() -> dict[str, int]:
    """Return a dict of skill_id -> base rating for all skills."""
    return {sid: sd.base for sid, sd in SKILL_DEFINITIONS.items()}


def get_skill_name(skill_id: str) -> str:
    """Get the display name for a skill."""
    if skill_id in SKILL_DEFINITIONS:
        return SKILL_DEFINITIONS[skill_id].name
    return skill_id.replace("_", " ").title()


# Archetype profession skill sets
ARCHETYPES: dict[str, dict[str, int]] = {
    "federal_agent": {
        "humint": 50,
        "firearms": 40,
        "bureaucracy": 40,
        "law": 30,
        "persuade": 40,
        "search": 40,
        "drive": 40,
        "alertness": 50,
    },
    "scientist": {
        "science": 60,
        "medicine": 40,
        "computer_science": 30,
        "forensics": 40,
        "pharmacy": 40,
        "first_aid": 40,
        "bureaucracy": 30,
        "foreign_language": 30,
    },
    "operator": {
        "athletics": 60,
        "firearms": 60,
        "melee_weapons": 50,
        "stealth": 40,
        "navigate": 40,
        "survival": 40,
        "demolitions": 40,
        "military_science": 40,
    },
}

ARCHETYPE_NAMES: dict[str, str] = {
    "federal_agent": "Federal Agent (FBI/DEA)",
    "scientist": "Scientist (CDC/DARPA)",
    "operator": "Operator (Special Forces)",
}

ARCHETYPE_DESCRIPTIONS: dict[str, str] = {
    "federal_agent": "You work for a three-letter agency. Trained in investigation, interrogation, and the judicious application of force. You know how to work the system — and when to break the rules.",
    "scientist": "You push the boundaries of human knowledge. Whether in a lab or a field hospital, you apply rigorous method to impossible problems. Some answers, you'll wish you hadn't found.",
    "operator": "You are the sharp end of the spear. Special operations trained you to survive, fight, and complete the mission at any cost. Delta Green found a use for those skills.",
}
