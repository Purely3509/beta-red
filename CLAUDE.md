# Delta Green Interactive Fiction Engine

## Project Overview

Terminal-based interactive fiction engine powered by Delta Green RPG mechanics. Branching narratives with d100 skill checks, sanity degradation, bond mechanics, and light combat. Content is separated from mechanics — stories are authored as JSON files and played through a Rich-rendered terminal UI. A Textual TUI editor provides developer mode for story authoring.

Think Disco Elysium meets Zork meets Delta Green.

## Tech Stack

- **Python 3.10+**
- **Rich** — terminal rendering (panels, tables, styled text)
- **Textual** — TUI framework for the developer editor
- **Pydantic** — story data validation and schema models
- **JSON** — story/scenario data format

## Project Structure

```
delta_green/
├── main.py              # Entry point, mode selection, game loop
├── engine/              # Core RPG mechanics
│   ├── dice.py          # d100 checks, criticals/fumbles, opposed checks
│   ├── skills.py        # 30 skills, 3 archetypes, base ratings
│   ├── character.py     # Character sheet, stat rolling, serialization
│   ├── sanity.py        # SAN loss, insanity, disorders, adaptation
│   ├── bonds.py         # Bond degradation, trauma projection
│   ├── combat.py        # Opposed skill checks with narrative framing
│   └── state.py         # Game state, flags, conditions, save/load
├── story/               # Story data system
│   ├── schema.py        # Pydantic models (Story, Scene, Choice, etc.)
│   ├── loader.py        # Load/save/validate story JSON
│   └── scenarios/       # JSON story files
│       └── example.json # "Last Things Last" — 35 scenes, 4 endings
├── ui/                  # User interface
│   ├── renderer.py      # Rich player UI (green phosphor aesthetic)
│   ├── character_creator.py  # Interactive character creation
│   └── editor.py        # Textual TUI story editor
├── requirements.txt
└── play.bat             # Windows launcher (sets UTF-8 codepage)
```

## Running

```bash
pip install rich textual pydantic
python -m delta_green.main
```

Or double-click `play.bat` on Windows.

## Key Design Decisions

- **Content/mechanics separation**: Stories are pure JSON data. The engine interprets them. This means non-programmers could author scenarios with just the editor.
- **Condition system**: Text variants and choice visibility use a string-based condition evaluator (`"alertness >= 60"`, `"flag:found_journal"`, `"san <= 40"`). This keeps the JSON human-readable.
- **Combat as skill checks**: No turn-by-turn tactical grid. Combat encounters are 1-3 rounds of opposed rolls with narrative consequences. Keeps the fiction-first focus.
- **Windows compatibility**: The renderer forces UTF-8 and VT100 mode on Windows. The title art uses ASCII-safe characters to avoid cp1252 encoding crashes.

## Example Scenario: "Last Things Last"

A cleanup op at a dead agent's storage unit. 35 scenes, 55 choices, 14 skill checks, 9 on-enter SAN checks, 4 endings. Branching paths include:
- Researching Benson before going (Bureaucracy check, two depth levels)
- Multiple entry methods (lock pick, fence cut, climb, perimeter scout)
- The journal path (found through a vent grate, reveals artifact lore)
- Artifact interaction (look vs. contain blind vs. burn it all)
- Nephew confrontation (HUMINT read, Persuade bluff, emotional dialogue)

## Conventions

- Skill IDs are snake_case (`melee_weapons`, `computer_science`, `foreign_language`)
- Scene IDs follow `scene_XXX` pattern; endings prefix with `scene_ending_` or `scene_gameover_`
- Story flags are arbitrary strings set to `true`/`false` in scene `on_enter` or choice `set_flags`
- SAN loss values can be integers or dice notation strings (`"1d4"`, `"1d6"`)

---

## Improvement Suggestions

### High Priority

1. **Choice editing in the editor**: The Textual editor can add/remove choices but can't edit choice text, next_scene targets, or skill check parameters inline. Needs a choice detail modal with fields for all Choice properties (text, next_scene, skill_check, san_check, conditions, flags).

2. **Test-play from editor**: The plan called for jumping into any scene with a test character. This would mean launching the game loop targeting a specific scene ID with a pre-built max-stats character, then returning to the editor after. Not yet implemented.

3. **Inventory system**: The example scenario naturally wants items (Benson's journal, bolt cutters, the artifact). Right now these are faked with flags. A lightweight inventory system (list of item IDs on the character, conditions like `"has_item:journal"`) would make story authoring more intuitive.

4. **Error handling in the game loop**: If a choice's `next_scene` points to a missing scene ID, the game just prints an error and stops. Should gracefully fall back (show the error, offer to return to the previous scene or quit).

### Medium Priority

5. **Typewriter text effect**: The plan mentioned typewriter-style text reveal. Currently scene text renders all at once. A character-by-character print with a configurable speed (and skip on keypress) would add atmosphere.

##### User note: I think creating a continuity so the terminal scrolls down the screen as the game progresses would help. It feels like we're jumping from scene to scene - but discuss this with me once we start working on the typewriter effect. I don't want to fuck with the underlying system too much because it's solid.

6. **Sound/ambiance hooks**: Story JSON could include optional `ambient` or `sound_cue` fields on scenes. Even without actual audio playback, these could trigger terminal bell, change color schemes, or print atmospheric text (e.g., `[The humming intensifies]`).

7. **More archetypes**: Only 3 exist. Adding Journalist, Physician, Anthropologist, and Criminal would cover more Delta Green character concepts. Each just needs a name, description, and profession skill set in `skills.py`.

8. **Skill improvement on success**: Delta Green rules allow marking skills for improvement after a successful check. The engine could track which skills succeeded during a session and offer improvement rolls between missions.

9. **Home vignettes**: Between-mission scenes where agents interact with bonds, recover SAN through mundane activities, and deal with the fallout of what they've seen. The bond system is built but has no narrative hooks yet.

10. **Multiple save slots with names**: Currently saves are named slots (`quicksave`). A proper save menu with timestamps, scenario name, and scene title would be more usable.

### Lower Priority / Polish

11. **Story graph visualization**: The editor shows a text-based graph (`scene_id -> targets`). An actual tree or DAG visualization using Rich's Tree widget would make large scenarios easier to navigate.

12. **Scenario packaging**: Stories could include metadata like recommended skill levels, content warnings, estimated play time, and difficulty rating. The scenario selection screen could display these.

13. **Unit tests**: The dice, skill check, sanity, and combat systems all have deterministic edge cases worth testing (critical on 01, fumble on 100, matching digits, adaptation after 3 losses, breaking point transitions, lethality rolls). A pytest suite would catch regressions.

14. **Undo/history**: Allow the player to go back one choice. Store a snapshot of game state before each choice so reverting is possible. Optionally disable this for "ironman" mode.

15. **Modding support**: Allow scenarios to define custom skills, custom disorder tables, or override base skill ratings. This would let scenario authors create non-standard Delta Green settings (historical, sci-fi, etc.).
