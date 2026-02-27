"""Load, validate, and manage story JSON files."""

from __future__ import annotations

import json
from pathlib import Path

from .schema import Story, Scene


SCENARIOS_DIR = Path(__file__).parent / "scenarios"


def load_story(path: str | Path) -> Story:
    """Load a story from a JSON file and validate it."""
    path = Path(path)
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return Story(**data)


def save_story(story: Story, path: str | Path) -> None:
    """Save a story to a JSON file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(story.model_dump(), f, indent=2, ensure_ascii=False)


def list_scenarios() -> list[dict[str, str]]:
    """List all available scenario files with their metadata."""
    scenarios = []
    if not SCENARIOS_DIR.exists():
        return scenarios

    for p in sorted(SCENARIOS_DIR.glob("*.json")):
        try:
            story = load_story(p)
            scenarios.append({
                "file": p.name,
                "path": str(p),
                "id": story.id,
                "title": story.title,
                "author": story.author,
                "description": story.description,
                "scene_count": len(story.scenes),
            })
        except Exception as e:
            scenarios.append({
                "file": p.name,
                "path": str(p),
                "id": "error",
                "title": f"Error loading: {e}",
                "author": "",
                "description": "",
                "scene_count": 0,
            })
    return scenarios


def validate_story(path: str | Path) -> tuple[bool, list[str]]:
    """Validate a story file. Returns (is_valid, list_of_issues)."""
    try:
        story = load_story(path)
    except Exception as e:
        return False, [f"Failed to load story: {e}"]

    issues = story.validate_graph()
    return len(issues) == 0, issues
