"""Rich-based player UI — scene rendering, choices, rolls, HUD."""

from __future__ import annotations

import io
import os
import sys
import time
from typing import TYPE_CHECKING

# Force UTF-8 on Windows
if sys.platform == "win32":
    os.system("")  # Enable VT100 escape sequences
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

from rich.console import Console
from rich.layout import Layout
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.columns import Columns
from rich import box

if TYPE_CHECKING:
    from ..engine.character import Character
    from ..engine.dice import CheckResult
    from ..engine.sanity import SanityResult
    from ..engine.combat import CombatRound, CombatResult
    from ..engine.state import GameState
    from ..story.schema import Scene, Choice

console = Console(force_terminal=True)

# Theme colors — green phosphor terminal aesthetic
STYLE_SCENE_TEXT = "green"
STYLE_SCENE_TITLE = "bold bright_green"
STYLE_CHOICE = "cyan"
STYLE_CHOICE_NUM = "bold bright_cyan"
STYLE_SKILL_CHECK = "yellow"
STYLE_SUCCESS = "bold bright_green"
STYLE_FAILURE = "bold red"
STYLE_CRITICAL = "bold bright_yellow on green"
STYLE_FUMBLE = "bold bright_white on red"
STYLE_SAN_LOSS = "bold red"
STYLE_COMBAT = "bold bright_red"
STYLE_HUD_LABEL = "dim green"
STYLE_HUD_VALUE = "bright_green"
STYLE_DAMAGE = "bold red"
STYLE_NARRATOR = "italic dim green"
STYLE_WHISPER = "italic bright_red"


def clear_screen() -> None:
    console.clear()


def render_title_screen() -> None:
    """Display the game title screen."""
    title_art = r"""
  ____  _____ _  _____  _
 |  _ \| ____| ||_   _|/ \
 | | | |  _| | |  | | / _ \
 | |_| | |___| |__| |/ ___ \
 |____/|_____|____|_/_/   \_\
   ____ ____  _____ _____ _   _
  / ___|  _ \| ____| ____| \ | |
 | |  _| |_) |  _| |  _| |  \| |
 | |_| |  _ <| |___| |___| |\  |
  \____|_| \_\_____|_____|_| \_|"""

    console.print(Text(title_art, style="bright_green"), justify="center")
    console.print()
    console.print(Text("INTERACTIVE FICTION ENGINE", style="bold green"), justify="center")
    console.print(Text("The truth is a slow poison.", style="italic dim green"), justify="center")
    console.print()


def render_mode_selection() -> str:
    """Show mode selection menu. Returns 'play' or 'develop'."""
    console.print(Panel(
        "[bold bright_green]SELECT MODE[/]\n\n"
        "[cyan][1][/] Play a scenario\n"
        "[cyan][2][/] Developer mode (story editor)\n"
        "[cyan][3][/] Quit",
        border_style="green",
        box=box.DOUBLE,
    ))

    while True:
        choice = console.input("[green]> [/]").strip()
        if choice == "1":
            return "play"
        elif choice == "2":
            return "develop"
        elif choice == "3":
            return "quit"
        console.print("[red]Invalid choice.[/]")


def render_scenario_selection(scenarios: list[dict]) -> str | None:
    """Show available scenarios. Returns selected scenario path or None."""
    if not scenarios:
        console.print("[red]No scenarios found in story/scenarios/[/]")
        return None

    console.print(Panel("[bold bright_green]AVAILABLE SCENARIOS[/]", border_style="green"))

    for i, s in enumerate(scenarios, 1):
        console.print(f"  [{STYLE_CHOICE_NUM}][{i}][/] [bold]{s['title']}[/]")
        if s.get("author"):
            console.print(f"      [dim]by {s['author']}[/]")
        if s.get("description"):
            console.print(f"      [dim]{s['description']}[/]")
        console.print(f"      [dim]{s['scene_count']} scenes[/]")
        console.print()

    console.print(f"  [{STYLE_CHOICE_NUM}][0][/] Back")

    while True:
        choice = console.input("[green]> [/]").strip()
        if choice == "0":
            return None
        try:
            idx = int(choice) - 1
            if 0 <= idx < len(scenarios):
                return scenarios[idx]["path"]
        except ValueError:
            pass
        console.print("[red]Invalid choice.[/]")


def render_hud(character: "Character") -> None:
    """Render the character status HUD."""
    # HP bar
    hp_pct = character.hp / character.hp_max if character.hp_max > 0 else 0
    hp_color = "bright_green" if hp_pct > 0.5 else "yellow" if hp_pct > 0.25 else "red"

    # SAN bar
    san_pct = character.sanity / 99 if character.sanity > 0 else 0
    san_color = "bright_green" if san_pct > 0.5 else "yellow" if san_pct > 0.25 else "red"

    # WP bar
    wp_pct = character.willpower / character.wp_max if character.wp_max > 0 else 0

    hud = Table(box=box.SIMPLE, show_header=False, padding=(0, 1), expand=True)
    hud.add_column(ratio=1)
    hud.add_column(ratio=1)
    hud.add_column(ratio=1)
    hud.add_column(ratio=1)

    hud.add_row(
        f"[{STYLE_HUD_LABEL}]HP[/] [{hp_color}]{character.hp}/{character.hp_max}[/]",
        f"[{STYLE_HUD_LABEL}]SAN[/] [{san_color}]{character.sanity}[/]",
        f"[{STYLE_HUD_LABEL}]WP[/] [bright_green]{character.willpower}/{character.wp_max}[/]",
        f"[{STYLE_HUD_LABEL}]BP[/] [yellow]{character.breaking_point}[/]",
    )

    if character.wounds:
        wound_text = " | ".join(character.wounds[-2:])
        hud.add_row(f"[{STYLE_DAMAGE}]Wounds: {wound_text}[/]", "", "", "")

    console.print(Panel(hud, border_style="dim green", box=box.ROUNDED, title="[dim green]AGENT STATUS[/]"))


def render_hud_with_inventory(character: "Character", inventory: list[str]) -> None:
    """Render the character status HUD with inventory count."""
    render_hud(character)
    if inventory:
        console.print(f"  [{STYLE_HUD_LABEL}]Items: {len(inventory)}[/] [dim](press [bold]i[/dim][dim] to view)[/]")


def render_inventory(inventory: list[str]) -> None:
    """Display the player's current inventory."""
    if not inventory:
        console.print(Panel(
            "[dim]Your pockets are empty.[/]",
            border_style="dim green",
            box=box.ROUNDED,
            title="[dim green]INVENTORY[/]",
            padding=(1, 2),
        ))
        return

    items_text = "\n".join(f"  [cyan]•[/] [green]{item.replace('_', ' ').title()}[/]" for item in inventory)
    console.print(Panel(
        items_text,
        border_style="dim green",
        box=box.ROUNDED,
        title=f"[dim green]INVENTORY ({len(inventory)})[/]",
        padding=(1, 2),
    ))


def render_scene(scene: "Scene", game_state: "GameState") -> None:
    """Render a scene's text with variants."""
    console.print()

    # Title
    if scene.title:
        console.print(f"  [{STYLE_SCENE_TITLE}]— {scene.title} —[/]")
        console.print()

    # Determine which text to show
    text = scene.text
    variant_additions = []

    if game_state and game_state.character:
        for condition, variant_text in scene.text_variants.items():
            if game_state.evaluate_condition(condition, game_state.character):
                variant_additions.append(variant_text)

    # Typewriter-style render for scene text
    full_text = text
    if variant_additions:
        full_text += "\n\n" + "\n\n".join(variant_additions)

    panel = Panel(
        Text(full_text, style=STYLE_SCENE_TEXT),
        border_style="green",
        box=box.ROUNDED,
        padding=(1, 2),
    )
    console.print(panel)


def render_choices(choices: list["Choice"], game_state: "GameState") -> list[tuple[int, "Choice"]]:
    """Render available choices, filtering by conditions. Returns list of (index, choice) for valid choices."""
    from ..story.schema import ChoiceCondition

    console.print()
    valid_choices: list[tuple[int, "Choice"]] = []

    for i, choice in enumerate(choices):
        # Check conditions
        if choice.conditions:
            visible = True
            cond = choice.conditions
            for flag, required in cond.requires_flags.items():
                if game_state.has_flag(flag) != required:
                    visible = False
                    break
            for skill_id, min_val in cond.requires_skill.items():
                if game_state.character and game_state.character.get_skill(skill_id) < min_val:
                    visible = False
                    break
            for scene_id in cond.requires_visited:
                if scene_id not in game_state.visited_scenes:
                    visible = False
                    break
            if visible and cond.requires_items:
                for item_id in cond.requires_items:
                    if item_id not in game_state.inventory:
                        visible = False
                        break
            if not visible:
                continue

        valid_choices.append((i, choice))

    for display_idx, (_, choice) in enumerate(valid_choices, 1):
        skill_hint = ""
        if choice.skill_check:
            from ..engine.skills import get_skill_name
            skill_name = get_skill_name(choice.skill_check.skill)
            skill_val = 0
            if game_state.character:
                skill_val = game_state.character.get_skill(choice.skill_check.skill)
                if choice.skill_check.skill == "sanity":
                    skill_val = game_state.character.sanity
            skill_hint = f" [dim yellow][{skill_name} {skill_val}%][/]"

        san_hint = ""
        if choice.san_check:
            san_hint = f" [dim red][SAN check][/]"

        console.print(f"  [{STYLE_CHOICE_NUM}][{display_idx}][/] [{STYLE_CHOICE}]{choice.text}[/]{skill_hint}{san_hint}")

    # Save/Load/Inventory options
    console.print()
    console.print(f"  [{STYLE_CHOICE_NUM}][I][/] [dim]Inventory[/]")
    console.print(f"  [{STYLE_CHOICE_NUM}][S][/] [dim]Save game[/]")
    console.print(f"  [{STYLE_CHOICE_NUM}][Q][/] [dim]Quit to menu[/]")

    return valid_choices


def get_player_choice(valid_choices: list) -> str:
    """Get player's choice input. Returns choice number string or 's'/'q' for save/quit."""
    while True:
        raw = console.input(f"\n[green]> [/]").strip().lower()
        if raw in ("s", "q", "i"):
            return raw
        try:
            idx = int(raw)
            if 1 <= idx <= len(valid_choices):
                return str(idx)
        except ValueError:
            pass
        console.print("[red]Invalid choice. Enter a number, I, S, or Q.[/]")


def render_skill_check(skill_name: str, skill_value: int, result: "CheckResult") -> None:
    """Render a dramatic skill check with reveal."""
    console.print()

    # Show the check header
    console.print(f"  [{STYLE_SKILL_CHECK}]{skill_name} ({skill_value}%)[/]", end="")

    # Dramatic pause
    console.print(f" [{STYLE_SKILL_CHECK}]... rolling ...[/]", end="")
    time.sleep(0.8)

    # Result
    if result.is_critical:
        style = STYLE_CRITICAL
        label = "CRITICAL SUCCESS"
    elif result.is_fumble:
        style = STYLE_FUMBLE
        label = "FUMBLE"
    elif result.succeeded:
        style = STYLE_SUCCESS
        label = "SUCCESS"
    else:
        style = STYLE_FAILURE
        label = "FAILURE"

    console.print(f" [{style}][{result.roll:02d}] {label}[/]")
    console.print()


def render_san_loss(result: "SanityResult") -> None:
    """Render sanity loss event."""
    console.print()

    if result.san_lost == 0:
        console.print(f"  [{STYLE_NARRATOR}]Your mind holds. No SAN lost.[/]")
        return

    panel_text = f"SAN CHECK: {'Passed' if result.san_check_succeeded else 'Failed'} (rolled {result.roll:02d})\n"
    panel_text += f"SAN LOST: {result.san_lost}"

    if result.triggered_temporary_insanity and result.temporary_insanity_text:
        panel_text += f"\n\n[{STYLE_WHISPER}]{result.temporary_insanity_text}[/]"

    if result.reached_breaking_point and result.disorder_gained:
        panel_text += f"\n\n[bold]BREAKING POINT REACHED[/]\nDisorder: {result.disorder_gained}"

    if result.adapted:
        panel_text += f"\n\n[dim]You've grown numb to this kind of horror. Adapted.[/]"

    console.print(Panel(
        panel_text,
        border_style="red",
        box=box.HEAVY,
        title="[bold red]SANITY[/]",
        padding=(1, 2),
    ))


def render_combat_encounter(description: str, approaches: list[str]) -> str:
    """Show combat encounter and get player's approach choice."""
    console.print()
    console.print(Panel(
        description,
        border_style="bright_red",
        box=box.DOUBLE,
        title=f"[{STYLE_COMBAT}]COMBAT[/]",
        padding=(1, 2),
    ))

    approach_labels = {
        "fight": "Fight (Firearms/Melee/Unarmed)",
        "evade": "Evade (Dodge/Athletics)",
        "outsmart": "Outsmart (Stealth/HUMINT)",
    }

    for i, approach in enumerate(approaches, 1):
        label = approach_labels.get(approach, approach.title())
        console.print(f"  [{STYLE_CHOICE_NUM}][{i}][/] [{STYLE_COMBAT}]{label}[/]")

    while True:
        raw = console.input(f"\n[red]> [/]").strip()
        try:
            idx = int(raw)
            if 1 <= idx <= len(approaches):
                return approaches[idx - 1]
        except ValueError:
            pass
        console.print("[red]Choose your approach.[/]")


def render_combat_round(rnd: "CombatRound", round_num: int) -> None:
    """Render a single combat round result."""
    from ..engine.skills import get_skill_name

    console.print()
    skill_name = get_skill_name(rnd.skill_used)

    # Narrative
    console.print(f"  [{STYLE_COMBAT}]{rnd.narrative}[/]")
    console.print()

    # Mechanical result
    render_skill_check(skill_name, rnd.check_result.target, rnd.check_result)

    if rnd.damage_taken > 0:
        if rnd.is_lethal and rnd.lethality_roll is not None:
            console.print(f"  [{STYLE_DAMAGE}]LETHALITY ROLL: {rnd.lethality_roll:02d} — {rnd.damage_notation}[/]")
        console.print(f"  [{STYLE_DAMAGE}]Damage taken: {rnd.damage_taken} HP[/]")

        if rnd.wounded:
            console.print(f"  [{STYLE_DAMAGE}]WOUNDED — skill penalties apply[/]")


def render_combat_result(result: "CombatResult") -> None:
    """Render the overall combat outcome."""
    console.print()
    if result.survived:
        if result.total_damage == 0:
            console.print(f"  [{STYLE_SUCCESS}]You emerge unscathed.[/]")
        else:
            console.print(f"  [{STYLE_SKILL_CHECK}]You survive. Total damage: {result.total_damage} HP[/]")
    else:
        console.print(Panel(
            "[bold bright_white]You are dead.[/]\n\nThe darkness takes you. Your story ends here.",
            border_style="bright_red",
            box=box.DOUBLE,
            title="[bold red]DEATH[/]",
        ))


def render_ending(scene: "Scene", game_state: "GameState") -> None:
    """Render an ending scene with special styling."""
    console.print()

    ending_labels = {
        "victory": ("MISSION COMPLETE", "bright_green"),
        "death": ("AGENT LOST", "bright_red"),
        "insanity": ("MIND BROKEN", "bright_magenta"),
        "other": ("THE END", "bright_yellow"),
    }

    label, color = ending_labels.get(scene.ending_type or "other", ("THE END", "bright_yellow"))

    # Render the scene text
    render_scene(scene, game_state)

    console.print()
    console.print(Panel(
        f"[bold {color}]{label}[/]",
        border_style=color,
        box=box.DOUBLE,
    ), justify="center")

    # Show final stats
    if game_state.character:
        console.print()
        render_hud(game_state.character)

    # Recap
    if game_state.choice_history:
        console.print()
        console.print(Panel(
            "\n".join(game_state.get_recap(10)),
            border_style="dim green",
            title="[dim green]YOUR CHOICES[/]",
            padding=(1, 2),
        ))

    console.print()
    console.input("[dim green]Press Enter to continue...[/]")


def render_save_confirmation(path: str) -> None:
    console.print(f"  [{STYLE_SUCCESS}]Game saved: {path}[/]")


def render_message(text: str, style: str = STYLE_NARRATOR) -> None:
    console.print(f"  [{style}]{text}[/]")


def render_skill_improvement(skill_name: str, amount: int) -> None:
    console.print(f"  [{STYLE_SUCCESS}]{skill_name} improved by {amount}[/]")
