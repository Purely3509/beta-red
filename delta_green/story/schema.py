"""Story data models — Pydantic models for scenes, choices, skill checks."""

from __future__ import annotations

from pydantic import BaseModel, Field


class SkillCheck(BaseModel):
    """A skill check attached to a choice."""
    skill: str
    modifier: int = 0
    on_success: str  # scene ID
    on_failure: str  # scene ID
    on_critical: str | None = None  # scene ID for critical success
    on_fumble: str | None = None    # scene ID for fumble


class SanCheck(BaseModel):
    """A sanity check triggered by a choice or scene."""
    success_loss: int | str = 0     # Fixed int or dice notation like '1d4'
    failure_loss: int | str = 1
    type: str = "violence"          # violence, helplessness, unnatural


class CombatEncounter(BaseModel):
    """A combat encounter embedded in a scene."""
    description: str = ""
    threat_level: str = "moderate"  # light, moderate, severe, lethal
    enemy_skill: int = 40
    lethality: int = 0              # 0 = no lethality roll
    rounds: int = 1                 # 1-3 rounds
    approaches_available: list[str] = Field(default_factory=lambda: ["fight", "evade", "outsmart"])
    on_survive: str = ""            # scene ID after surviving
    on_death: str = ""              # scene ID on death (game over scene)
    san_check: SanCheck | None = None  # Optional SAN check after combat


class ChoiceCondition(BaseModel):
    """Conditions required to show a choice."""
    requires_flags: dict[str, bool] = Field(default_factory=dict)
    requires_skill: dict[str, int] = Field(default_factory=dict)  # skill_id >= value
    requires_visited: list[str] = Field(default_factory=list)  # scene IDs that must be visited
    requires_items: list[str] = Field(default_factory=list)  # item IDs the player must have


class Choice(BaseModel):
    """A single choice within a scene."""
    text: str
    next_scene: str | None = None
    skill_check: SkillCheck | None = None
    san_check: SanCheck | None = None
    conditions: ChoiceCondition | None = None
    set_flags: dict[str, bool] = Field(default_factory=dict)
    gives_items: list[str] = Field(default_factory=list)
    removes_items: list[str] = Field(default_factory=list)
    tooltip: str | None = None  # Hint shown on hover/inspect


class OnEnter(BaseModel):
    """Actions triggered when entering a scene."""
    set_flags: dict[str, bool] = Field(default_factory=dict)
    gives_items: list[str] = Field(default_factory=list)
    removes_items: list[str] = Field(default_factory=list)
    san_loss: SanCheck | None = None
    skill_improvement: dict[str, int] = Field(default_factory=dict)  # skill_id -> amount
    heal_hp: int = 0
    heal_wp: int = 0


class Scene(BaseModel):
    """A single scene in the story."""
    id: str
    title: str = ""
    text: str
    text_variants: dict[str, str] = Field(default_factory=dict)  # condition -> alt text
    choices: list[Choice] = Field(default_factory=list)
    on_enter: OnEnter | None = None
    conditions: ChoiceCondition | None = None  # Conditions to even reach this scene
    combat: CombatEncounter | None = None
    is_ending: bool = False
    ending_type: str | None = None  # "victory", "death", "insanity", "other"


class Story(BaseModel):
    """A complete story/scenario."""
    id: str
    title: str
    author: str = ""
    description: str = ""
    starting_scene: str
    scenes: dict[str, Scene]

    def get_scene(self, scene_id: str) -> Scene | None:
        return self.scenes.get(scene_id)

    def get_all_scene_ids(self) -> list[str]:
        return list(self.scenes.keys())

    def validate_graph(self) -> list[str]:
        """Check for dead ends, orphan scenes, and missing references. Returns list of issues."""
        issues = []
        all_ids = set(self.scenes.keys())
        referenced_ids: set[str] = {self.starting_scene}

        if self.starting_scene not in all_ids:
            issues.append(f"Starting scene '{self.starting_scene}' does not exist")

        for scene_id, scene in self.scenes.items():
            for i, choice in enumerate(scene.choices):
                if choice.next_scene:
                    referenced_ids.add(choice.next_scene)
                    if choice.next_scene not in all_ids:
                        issues.append(f"Scene '{scene_id}' choice {i} references missing scene '{choice.next_scene}'")

                if choice.skill_check:
                    for attr in ("on_success", "on_failure", "on_critical", "on_fumble"):
                        target = getattr(choice.skill_check, attr)
                        if target:
                            referenced_ids.add(target)
                            if target not in all_ids:
                                issues.append(f"Scene '{scene_id}' choice {i} skill check '{attr}' references missing scene '{target}'")

            if scene.combat:
                if scene.combat.on_survive:
                    referenced_ids.add(scene.combat.on_survive)
                    if scene.combat.on_survive not in all_ids:
                        issues.append(f"Scene '{scene_id}' combat on_survive references missing scene '{scene.combat.on_survive}'")
                if scene.combat.on_death:
                    referenced_ids.add(scene.combat.on_death)
                    if scene.combat.on_death not in all_ids:
                        issues.append(f"Scene '{scene_id}' combat on_death references missing scene '{scene.combat.on_death}'")

            # Dead-end check: non-ending scene with no choices and no combat
            if not scene.is_ending and not scene.choices and not scene.combat:
                issues.append(f"Scene '{scene_id}' is a dead end (no choices, no combat, not an ending)")

        # Orphan scenes (unreferenced)
        orphans = all_ids - referenced_ids
        for orphan in orphans:
            issues.append(f"Scene '{orphan}' is never referenced (orphan)")

        return issues
