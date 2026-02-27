"""Character creation flow using Rich."""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

from ..engine.character import (
    Character, create_character, MOTIVATIONS, FEARS, PANIC_RESPONSES,
)
from ..engine.skills import (
    ARCHETYPES, ARCHETYPE_NAMES, ARCHETYPE_DESCRIPTIONS,
    SKILL_DEFINITIONS, get_skill_name,
)

console = Console()

BONUS_POINTS = 20
MAX_BONUS_PER_SKILL = 20


def run_character_creator() -> Character | None:
    """Run the full character creation flow. Returns a Character or None if cancelled."""

    console.clear()
    console.print(Panel(
        "[bold bright_green]AGENT DOSSIER — NEW FILE[/]\n\n"
        "[green]Welcome to Delta Green. You are about to create an agent.\n"
        "Choose carefully. The Program doesn't offer second chances.[/]",
        border_style="green",
        box=box.DOUBLE,
    ))
    console.print()

    # Step 1: Name
    name = console.input("[green]Agent name (or 'quit' to cancel): [/]").strip()
    if name.lower() == "quit" or not name:
        return None

    # Step 2: Archetype
    console.print()
    console.print("[bold bright_green]SELECT ARCHETYPE[/]")
    console.print()

    archetype_ids = list(ARCHETYPES.keys())
    for i, arch_id in enumerate(archetype_ids, 1):
        console.print(f"  [bold cyan][{i}][/] [bold]{ARCHETYPE_NAMES[arch_id]}[/]")
        console.print(f"      [dim]{ARCHETYPE_DESCRIPTIONS[arch_id]}[/]")

        # Show key skills
        skills = ARCHETYPES[arch_id]
        skill_strs = [f"{get_skill_name(sid)} {val}%" for sid, val in skills.items()]
        console.print(f"      [dim green]Skills: {', '.join(skill_strs)}[/]")
        console.print()

    while True:
        choice = console.input("[green]Archetype [1-3]: [/]").strip()
        try:
            idx = int(choice) - 1
            if 0 <= idx < len(archetype_ids):
                break
        except ValueError:
            pass
        console.print("[red]Pick 1, 2, or 3.[/]")

    archetype = archetype_ids[idx]

    # Create base character
    character = create_character(name, archetype)

    # Show rolled stats
    console.print()
    _show_stats(character)

    reroll = console.input("\n[green]Accept these stats? (y/n): [/]").strip().lower()
    while reroll == "n":
        character = create_character(name, archetype)
        _show_stats(character)
        reroll = console.input("\n[green]Accept these stats? (y/n): [/]").strip().lower()

    # Step 3: Allocate bonus points
    console.print()
    console.print(f"[bold bright_green]ALLOCATE {BONUS_POINTS} BONUS SKILL POINTS[/]")
    console.print(f"[dim]Max +{MAX_BONUS_PER_SKILL} per skill. Type 'skill_name amount' (e.g., 'alertness 10'). Type 'done' when finished.[/]")
    console.print()

    remaining = BONUS_POINTS
    bonus_spent: dict[str, int] = {}

    while remaining > 0:
        _show_allocatable_skills(character, bonus_spent)
        console.print(f"\n[green]Points remaining: {remaining}[/]")

        raw = console.input("[green]> [/]").strip().lower()
        if raw == "done":
            break

        parts = raw.split()
        if len(parts) != 2:
            console.print("[red]Format: skill_name amount (e.g., 'alertness 10')[/]")
            continue

        skill_id = parts[0]
        # Handle multi-word skill IDs
        if skill_id not in SKILL_DEFINITIONS:
            # Try joining with underscore
            for sid in SKILL_DEFINITIONS:
                if sid.replace("_", "") == skill_id.replace(" ", "").replace("_", ""):
                    skill_id = sid
                    break

        if skill_id not in character.skills:
            console.print(f"[red]Unknown skill: {parts[0]}. Use the skill ID (e.g., 'firearms', 'melee_weapons').[/]")
            continue

        try:
            amount = int(parts[1])
        except ValueError:
            console.print("[red]Amount must be a number.[/]")
            continue

        if amount <= 0:
            continue

        already_spent = bonus_spent.get(skill_id, 0)
        if already_spent + amount > MAX_BONUS_PER_SKILL:
            console.print(f"[red]Max +{MAX_BONUS_PER_SKILL} per skill. Already allocated {already_spent} here.[/]")
            continue

        if amount > remaining:
            console.print(f"[red]Only {remaining} points remaining.[/]")
            continue

        character.skills[skill_id] += amount
        bonus_spent[skill_id] = already_spent + amount
        remaining -= amount
        console.print(f"[bright_green]{get_skill_name(skill_id)} → {character.skills[skill_id]}%[/]")

    # Step 4: Bonds
    console.print()
    console.print("[bold bright_green]NAME YOUR BONDS[/]")
    console.print(f"[dim]Three people who keep you human. Each starts at {character.charisma} (your CHA score).[/]")
    console.print()

    for i, bond in enumerate(character.bonds):
        bond_name = console.input(f"[green]Bond {i+1} name: [/]").strip()
        if bond_name:
            bond.name = bond_name
        else:
            defaults = ["A spouse or partner", "A childhood friend", "A mentor"]
            bond.name = defaults[i] if i < len(defaults) else f"Bond {i+1}"
            console.print(f"  [dim]Defaulting to: {bond.name}[/]")

    # Step 5: Motivation
    console.print()
    console.print("[bold bright_green]PERSONAL MOTIVATION[/]")
    for i, mot in enumerate(MOTIVATIONS, 1):
        console.print(f"  [cyan][{i}][/] {mot}")
    console.print(f"  [cyan][0][/] Write your own")

    while True:
        raw = console.input("[green]> [/]").strip()
        if raw == "0":
            character.motivation = console.input("[green]Your motivation: [/]").strip()
            break
        try:
            idx = int(raw) - 1
            if 0 <= idx < len(MOTIVATIONS):
                character.motivation = MOTIVATIONS[idx]
                break
        except ValueError:
            pass
        console.print("[red]Pick a number.[/]")

    # Step 6: Greatest fear
    console.print()
    console.print("[bold bright_green]GREATEST FEAR[/]")
    for i, fear in enumerate(FEARS, 1):
        console.print(f"  [cyan][{i}][/] {fear}")
    console.print(f"  [cyan][0][/] Write your own")

    while True:
        raw = console.input("[green]> [/]").strip()
        if raw == "0":
            character.greatest_fear = console.input("[green]Your fear: [/]").strip()
            break
        try:
            idx = int(raw) - 1
            if 0 <= idx < len(FEARS):
                character.greatest_fear = FEARS[idx]
                break
        except ValueError:
            pass
        console.print("[red]Pick a number.[/]")

    # Step 7: Panic response
    console.print()
    console.print("[bold bright_green]PANIC RESPONSE[/]")
    console.print("[dim]When temporary insanity triggers, your agent will:[/]")
    for i, (key, desc) in enumerate(PANIC_RESPONSES, 1):
        console.print(f"  [cyan][{i}][/] {desc}")

    while True:
        raw = console.input("[green]> [/]").strip()
        try:
            idx = int(raw) - 1
            if 0 <= idx < len(PANIC_RESPONSES):
                character.panic_response = PANIC_RESPONSES[idx][0]
                break
        except ValueError:
            pass
        console.print("[red]Pick 1, 2, or 3.[/]")

    # Final review
    console.print()
    _show_full_sheet(character)

    confirm = console.input("\n[green]Confirm this agent? (y/n): [/]").strip().lower()
    if confirm != "y":
        return None

    return character


def _show_stats(character: Character) -> None:
    """Show primary stats."""
    table = Table(title="Primary Statistics", box=box.SIMPLE, border_style="green")
    table.add_column("Stat", style="bright_green")
    table.add_column("Value", style="cyan", justify="center")

    table.add_row("STR", str(character.strength))
    table.add_row("CON", str(character.constitution))
    table.add_row("DEX", str(character.dexterity))
    table.add_row("INT", str(character.intelligence))
    table.add_row("POW", str(character.power))
    table.add_row("CHA", str(character.charisma))
    table.add_row("", "")
    table.add_row("HP", str(character.hp_max))
    table.add_row("WP", str(character.wp_max))
    table.add_row("SAN", str(character.sanity))
    table.add_row("Breaking Point", str(character.breaking_point))

    console.print(table)


def _show_allocatable_skills(character: Character, bonus_spent: dict[str, int]) -> None:
    """Show skills that can receive bonus points."""
    table = Table(box=box.SIMPLE, border_style="dim green", show_header=True)
    table.add_column("Skill ID", style="dim")
    table.add_column("Skill", style="green")
    table.add_column("Value", style="cyan", justify="center")
    table.add_column("Bonus", style="yellow", justify="center")

    for sid, val in sorted(character.skills.items()):
        bonus = bonus_spent.get(sid, 0)
        bonus_str = f"+{bonus}" if bonus > 0 else ""
        table.add_row(sid, get_skill_name(sid), f"{val}%", bonus_str)

    console.print(table)


def _show_full_sheet(character: Character) -> None:
    """Show the complete character sheet for review."""
    console.print(Panel(
        f"[bold bright_green]{character.name}[/] — [dim]{ARCHETYPE_NAMES.get(character.archetype, character.archetype)}[/]",
        border_style="green",
        box=box.DOUBLE,
    ))

    _show_stats(character)

    # Key skills
    console.print("\n[bold bright_green]KEY SKILLS[/]")
    notable = {sid: val for sid, val in character.skills.items() if val > 20}
    for sid in sorted(notable, key=notable.get, reverse=True):
        console.print(f"  {get_skill_name(sid)}: [cyan]{notable[sid]}%[/]")

    # Bonds
    console.print("\n[bold bright_green]BONDS[/]")
    for bond in character.bonds:
        console.print(f"  {bond.name}: [cyan]{bond.score}[/]")

    console.print(f"\n[bold bright_green]Motivation:[/] {character.motivation}")
    console.print(f"[bold bright_green]Greatest Fear:[/] {character.greatest_fear}")
    console.print(f"[bold bright_green]Panic Response:[/] {character.panic_response}")
