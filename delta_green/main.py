"""Delta Green Interactive Fiction Engine — entry point and game loop."""

from __future__ import annotations

import sys
from datetime import datetime

from rich.console import Console

from delta_green.engine.dice import check, roll_damage
from delta_green.engine.sanity import apply_san_loss
from delta_green.engine.combat import (
    Approach, ThreatLevel, resolve_combat_encounter,
)
from delta_green.engine.skills import get_skill_name, SKILL_DEFINITIONS
from delta_green.engine.state import GameState
from delta_green.story.loader import load_story, list_scenarios
from delta_green.story.schema import Story, Scene, Choice
from delta_green.ui.renderer import (
    console, clear_screen, render_title_screen, render_mode_selection,
    render_scenario_selection, render_hud, render_scene, render_choices,
    get_player_choice, render_skill_check, render_san_loss,
    render_combat_encounter, render_combat_round, render_combat_result,
    render_ending, render_save_confirmation, render_message,
    render_skill_improvement, render_hud_with_inventory, render_inventory,
)
from delta_green.ui.character_creator import run_character_creator


def test_play_scene(story: Story, start_scene_id: str) -> None:
    """Launch the game loop at a specific scene with a max-stats test character.

    Used by the editor's test-play feature. Creates a disposable test character
    and fresh game state, runs the game loop, then returns to the caller.
    """
    from delta_green.engine.character import create_test_character

    character = create_test_character()
    game_state = GameState(
        scenario_id=story.id,
        current_scene=start_scene_id,
        character=character,
        started_at=datetime.now().isoformat(),
    )

    console.print()
    console.print("[bold bright_green]── TEST PLAY ──[/]")
    console.print(f"[dim]Starting at scene: {start_scene_id}[/]")
    console.print(f"[dim]Character: {character.name} (all skills 99)[/]")
    console.print()

    run_game_loop(story, game_state)

    console.print()
    console.print("[bold bright_green]── TEST PLAY ENDED ──[/]")
    console.print("[dim]Returning to editor...[/]")
    console.input("[dim]Press Enter...[/]")


def main() -> None:
    """Main entry point."""
    while True:
        clear_screen()
        render_title_screen()
        mode = render_mode_selection()

        if mode == "play":
            play_mode()
        elif mode == "develop":
            develop_mode()
        elif mode == "quit":
            console.print("[green]The night is long, Agent. Stay vigilant.[/]")
            sys.exit(0)


def play_mode() -> None:
    """Play mode — select scenario, create character, play."""
    clear_screen()

    # Select scenario
    scenarios = list_scenarios()
    scenario_path = render_scenario_selection(scenarios)
    if not scenario_path:
        return

    # Load story
    try:
        story = load_story(scenario_path)
    except Exception as e:
        console.print(f"[red]Error loading scenario: {e}[/]")
        console.input("[dim]Press Enter...[/]")
        return

    # Check for saved games
    saves = GameState.list_saves()
    game_state = None

    if saves:
        console.print()
        console.print("[bold bright_green]SAVED GAMES FOUND[/]")
        for i, save_name in enumerate(saves, 1):
            console.print(f"  [cyan][{i}][/] {save_name}")
        console.print(f"  [cyan][0][/] New game")

        raw = console.input("[green]> [/]").strip()
        if raw != "0":
            try:
                idx = int(raw) - 1
                if 0 <= idx < len(saves):
                    game_state = GameState.load(saves[idx])
                    console.print(f"[bright_green]Loaded save: {saves[idx]}[/]")
            except (ValueError, Exception) as e:
                console.print(f"[red]Error loading save: {e}[/]")

    # Create character if no save loaded
    if game_state is None or game_state.character is None:
        character = run_character_creator()
        if character is None:
            return

        game_state = GameState(
            scenario_id=story.id,
            current_scene=story.starting_scene,
            character=character,
            started_at=datetime.now().isoformat(),
        )

    # Game loop
    run_game_loop(story, game_state)


def run_game_loop(story: Story, game_state: GameState) -> None:
    """Main game loop — process scenes until ending or quit."""
    character = game_state.character
    if not character:
        return

    while True:
        scene = story.get_scene(game_state.current_scene)
        if not scene:
            console.print(f"[red]Scene not found: {game_state.current_scene}[/]")
            break

        # Enter scene
        game_state.visit_scene(scene.id)

        # Process on_enter effects
        if scene.on_enter:
            _process_on_enter(scene, game_state, character)

        # Render
        clear_screen()
        render_hud_with_inventory(character, game_state.inventory)
        render_scene(scene, game_state)

        # Check if this is an ending
        if scene.is_ending:
            render_ending(scene, game_state)
            return

        # Check if character is dead
        if not character.is_alive():
            render_message("Your vision fades to black. The mission is over.", "bold red")
            console.input("[dim]Press Enter...[/]")
            return

        # Handle combat encounter
        if scene.combat:
            next_scene = _handle_combat(scene, game_state, character)
            if next_scene:
                game_state.current_scene = next_scene
                continue
            elif not character.is_alive():
                return

        # Show choices
        if not scene.choices:
            console.input("[dim green]Press Enter to continue...[/]")
            return

        valid_choices = render_choices(scene.choices, game_state)

        if not valid_choices:
            render_message("There are no available choices. Your path ends here.")
            console.input("[dim green]Press Enter...[/]")
            return

        # Get player input
        raw = get_player_choice(valid_choices)

        if raw == "i":
            render_inventory(game_state.inventory)
            console.input("[dim]Press Enter...[/]")
            continue

        if raw == "s":
            path = game_state.save()
            render_save_confirmation(str(path))
            console.input("[dim]Press Enter...[/]")
            # Re-render same scene
            continue

        if raw == "q":
            # Offer to save
            save_choice = console.input("[green]Save before quitting? (y/n): [/]").strip().lower()
            if save_choice == "y":
                path = game_state.save()
                render_save_confirmation(str(path))
            return

        # Process choice
        choice_idx = int(raw) - 1
        _, chosen = valid_choices[choice_idx]

        game_state.record_choice(scene.id, chosen.text)

        # Apply choice flags
        for flag, value in chosen.set_flags.items():
            game_state.set_flag(flag, value)

        # Apply choice items
        for item_id in chosen.gives_items:
            game_state.add_item(item_id)
        for item_id in chosen.removes_items:
            game_state.remove_item(item_id)

        # Handle SAN check on choice
        if chosen.san_check:
            san_result = apply_san_loss(
                character,
                chosen.san_check.success_loss,
                chosen.san_check.failure_loss,
                chosen.san_check.type,
            )
            render_san_loss(san_result)
            console.input("[dim]Press Enter...[/]")

        # Handle skill check
        if chosen.skill_check:
            next_scene = _handle_skill_check(chosen, game_state, character)
            game_state.current_scene = next_scene
        elif chosen.next_scene:
            game_state.current_scene = chosen.next_scene
        else:
            # No next scene defined — stay
            render_message("Nothing happens.")


def _process_on_enter(scene: Scene, game_state: GameState, character) -> None:
    """Process on_enter effects for a scene."""
    on_enter = scene.on_enter
    if not on_enter:
        return

    # Set flags
    for flag, value in on_enter.set_flags.items():
        game_state.set_flag(flag, value)

    # Apply items
    for item_id in on_enter.gives_items:
        game_state.add_item(item_id)
    for item_id in on_enter.removes_items:
        game_state.remove_item(item_id)

    # SAN loss
    if on_enter.san_loss:
        san_result = apply_san_loss(
            character,
            on_enter.san_loss.success_loss,
            on_enter.san_loss.failure_loss,
            on_enter.san_loss.type,
        )
        if san_result.san_lost > 0:
            render_san_loss(san_result)

    # Skill improvements
    for skill_id, amount in on_enter.skill_improvement.items():
        if skill_id in character.skills:
            character.skills[skill_id] = min(99, character.skills[skill_id] + amount)
            render_skill_improvement(get_skill_name(skill_id), amount)

    # Healing
    if on_enter.heal_hp > 0:
        old_hp = character.hp
        character.hp = min(character.hp_max, character.hp + on_enter.heal_hp)
        healed = character.hp - old_hp
        if healed > 0:
            render_message(f"Recovered {healed} HP.")

    if on_enter.heal_wp > 0:
        old_wp = character.willpower
        character.willpower = min(character.wp_max, character.willpower + on_enter.heal_wp)
        healed = character.willpower - old_wp
        if healed > 0:
            render_message(f"Recovered {healed} WP.")


def _handle_skill_check(chosen: Choice, game_state: GameState, character) -> str:
    """Handle a skill check on a choice. Returns the next scene ID."""
    sc = chosen.skill_check
    if not sc:
        return chosen.next_scene or game_state.current_scene

    skill_id = sc.skill
    # Handle 'sanity' as a special skill
    if skill_id == "sanity" or skill_id == "san":
        skill_val = character.sanity
        skill_name = "Sanity"
    elif skill_id == "dexterity" or skill_id == "dex":
        skill_val = character.dexterity * 5  # Use stat × 5 for stat checks
        skill_name = "Dexterity"
    elif skill_id in character.skills:
        skill_val = character.get_skill(skill_id)
        skill_name = get_skill_name(skill_id)
    else:
        # Try as a stat check
        stat_val = character.stat_value(skill_id)
        if stat_val > 0:
            skill_val = stat_val * 5
            skill_name = skill_id.title()
        else:
            skill_val = 0
            skill_name = skill_id

    result = check(skill_val, sc.modifier)
    render_skill_check(skill_name, skill_val, result)
    console.input("[dim]Press Enter...[/]")

    # Determine next scene
    if result.is_critical and sc.on_critical:
        game_state.record_choice(game_state.current_scene, f"[{skill_name}] Critical!", "critical_success")
        return sc.on_critical
    elif result.is_fumble and sc.on_fumble:
        game_state.record_choice(game_state.current_scene, f"[{skill_name}] Fumble!", "fumble")
        return sc.on_fumble
    elif result.succeeded:
        game_state.record_choice(game_state.current_scene, f"[{skill_name}] Success", "success")
        return sc.on_success
    else:
        game_state.record_choice(game_state.current_scene, f"[{skill_name}] Failure", "failure")
        return sc.on_failure


def _handle_combat(scene: Scene, game_state: GameState, character) -> str | None:
    """Handle a combat encounter in a scene. Returns next scene ID or None."""
    combat = scene.combat
    if not combat:
        return None

    description = combat.description or "Hostile contact!"
    approaches_available = combat.approaches_available or ["fight", "evade", "outsmart"]

    # Collect approach choices for each round
    approach_list: list[Approach] = []
    for rnd_num in range(combat.rounds):
        if not character.is_alive():
            break

        if rnd_num > 0:
            render_message(f"Round {rnd_num + 1}...")

        chosen_approach = render_combat_encounter(
            f"{description}\n\nRound {rnd_num + 1} of {combat.rounds}",
            approaches_available,
        )
        approach_list.append(Approach(chosen_approach))

    # Resolve
    threat = ThreatLevel(combat.threat_level)
    result = resolve_combat_encounter(
        character,
        approach_list,
        threat,
        combat.enemy_skill,
        combat.lethality,
    )

    for i, rnd in enumerate(result.rounds):
        render_combat_round(rnd, i + 1)

    render_combat_result(result)
    console.input("[dim]Press Enter...[/]")

    # SAN check after combat
    if combat.san_check:
        san_result = apply_san_loss(
            character,
            combat.san_check.success_loss,
            combat.san_check.failure_loss,
            combat.san_check.type,
        )
        if san_result.san_lost > 0:
            render_san_loss(san_result)
            console.input("[dim]Press Enter...[/]")

    if result.survived:
        return combat.on_survive
    else:
        if combat.on_death:
            game_state.current_scene = combat.on_death
            # Let the game loop render the death scene
            return combat.on_death
        return None


def develop_mode() -> None:
    """Launch the developer mode TUI editor."""
    try:
        from delta_green.ui.editor import run_editor
        run_editor()
    except ImportError:
        console.print("[yellow]Developer mode requires the 'textual' package.[/]")
        console.print("[dim]Install with: pip install textual[/]")
        console.input("[dim]Press Enter...[/]")
    except Exception as e:
        console.print(f"[red]Error launching editor: {e}[/]")
        console.input("[dim]Press Enter...[/]")


if __name__ == "__main__":
    main()
