"""Game state management — tracking, saving, loading."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .character import Character


SAVE_DIR = Path("saves")


@dataclass
class GameState:
    """Complete game state for save/load."""
    scenario_id: str = ""
    current_scene: str = ""
    character: Character | None = None
    visited_scenes: list[str] = field(default_factory=list)
    choice_history: list[dict] = field(default_factory=list)
    flags: dict[str, object] = field(default_factory=dict)
    inventory: list[str] = field(default_factory=list)
    turn_count: int = 0
    started_at: str = ""
    last_saved: str = ""

    def set_flag(self, key: str, value: object = True) -> None:
        self.flags[key] = value

    def get_flag(self, key: str, default: object = None) -> object:
        return self.flags.get(key, default)

    def has_flag(self, key: str) -> bool:
        return key in self.flags and self.flags[key]

    def add_item(self, item_id: str) -> None:
        """Add an item to inventory if not already present."""
        if item_id not in self.inventory:
            self.inventory.append(item_id)

    def remove_item(self, item_id: str) -> None:
        """Remove an item from inventory if present."""
        if item_id in self.inventory:
            self.inventory.remove(item_id)

    def has_item(self, item_id: str) -> bool:
        """Check if an item is in inventory."""
        return item_id in self.inventory

    def visit_scene(self, scene_id: str) -> None:
        if scene_id not in self.visited_scenes:
            self.visited_scenes.append(scene_id)
        self.current_scene = scene_id
        self.turn_count += 1

    def record_choice(self, scene_id: str, choice_text: str, outcome: str = "") -> None:
        self.choice_history.append({
            "scene": scene_id,
            "choice": choice_text,
            "outcome": outcome,
            "turn": self.turn_count,
        })

    def evaluate_condition(self, condition: str, character: Character | None = None) -> bool:
        """Evaluate a condition string like 'alertness >= 60' or 'flag:found_journal'."""
        char = character or self.character
        if not char:
            return False

        condition = condition.strip()

        # Flag check: "flag:key_name" or just check flags dict
        if condition.startswith("flag:"):
            flag_name = condition[5:].strip()
            return self.has_flag(flag_name)

        # Item check: "has_item:item_id"
        if condition.startswith("has_item:"):
            item_id = condition[9:].strip()
            return self.has_item(item_id)

        # Skill/stat check: "skill_name >= value" or "san <= value"
        for op in (">=", "<=", ">", "<", "==", "!="):
            if op in condition:
                parts = condition.split(op)
                if len(parts) == 2:
                    attr = parts[0].strip().lower()
                    try:
                        target = int(parts[1].strip())
                    except ValueError:
                        return False

                    # Check skills first, then special attributes
                    if attr == "san" or attr == "sanity":
                        actual = char.sanity
                    elif attr == "hp":
                        actual = char.hp
                    elif attr == "wp" or attr == "willpower":
                        actual = char.willpower
                    elif attr in char.skills:
                        actual = char.get_skill(attr)
                    else:
                        actual = char.stat_value(attr)

                    if op == ">=":
                        return actual >= target
                    elif op == "<=":
                        return actual <= target
                    elif op == ">":
                        return actual > target
                    elif op == "<":
                        return actual < target
                    elif op == "==":
                        return actual == target
                    elif op == "!=":
                        return actual != target

        return False

    def to_dict(self) -> dict:
        return {
            "scenario_id": self.scenario_id,
            "current_scene": self.current_scene,
            "character": self.character.to_dict() if self.character else None,
            "visited_scenes": self.visited_scenes,
            "choice_history": self.choice_history,
            "flags": self.flags,
            "inventory": self.inventory,
            "turn_count": self.turn_count,
            "started_at": self.started_at,
            "last_saved": datetime.now().isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "GameState":
        char = None
        if data.get("character"):
            char = Character.from_dict(data["character"])
        return cls(
            scenario_id=data.get("scenario_id", ""),
            current_scene=data.get("current_scene", ""),
            character=char,
            visited_scenes=data.get("visited_scenes", []),
            choice_history=data.get("choice_history", []),
            flags=data.get("flags", {}),
            inventory=data.get("inventory", []),
            turn_count=data.get("turn_count", 0),
            started_at=data.get("started_at", ""),
            last_saved=data.get("last_saved", ""),
        )

    def save(self, slot_name: str = "quicksave") -> Path:
        """Save game state to a JSON file."""
        SAVE_DIR.mkdir(parents=True, exist_ok=True)
        path = SAVE_DIR / f"{slot_name}.json"
        with open(path, "w") as f:
            json.dump(self.to_dict(), f, indent=2)
        return path

    @classmethod
    def load(cls, slot_name: str = "quicksave") -> "GameState":
        """Load game state from a JSON file."""
        path = SAVE_DIR / f"{slot_name}.json"
        with open(path, "r") as f:
            data = json.load(f)
        return cls.from_dict(data)

    @staticmethod
    def list_saves() -> list[str]:
        """List available save slots."""
        if not SAVE_DIR.exists():
            return []
        return [p.stem for p in SAVE_DIR.glob("*.json")]

    def get_recap(self, last_n: int = 5) -> list[str]:
        """Get a recap of recent choices."""
        recent = self.choice_history[-last_n:]
        return [f"- {entry['choice']}" + (f" → {entry['outcome']}" if entry.get('outcome') else "") for entry in recent]
