"""Textual TUI developer mode editor for story authoring."""

from __future__ import annotations

import json
from pathlib import Path

from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import (
    Button, Footer, Header, Input, Label, ListItem, ListView,
    RichLog, Select, Static, TextArea, Tree,
)
from textual.widgets.tree import TreeNode

from ..story.loader import load_story, save_story, list_scenarios, validate_story, SCENARIOS_DIR
from ..story.schema import (
    Story, Scene, Choice, SkillCheck, SanCheck, OnEnter,
    CombatEncounter, ChoiceCondition,
)

SCENARIOS_DIR.mkdir(parents=True, exist_ok=True)


class NewStoryScreen(ModalScreen[dict | None]):
    """Modal for creating a new story."""

    def compose(self) -> ComposeResult:
        with Vertical(id="new-story-dialog"):
            yield Label("Create New Story", classes="dialog-title")
            yield Label("Story ID (no spaces):")
            yield Input(id="story-id", placeholder="my_scenario")
            yield Label("Title:")
            yield Input(id="story-title", placeholder="My Scenario")
            yield Label("Author:")
            yield Input(id="story-author", placeholder="Your Name")
            yield Label("Description:")
            yield Input(id="story-desc", placeholder="A brief description...")
            with Horizontal(classes="dialog-buttons"):
                yield Button("Create", variant="success", id="btn-create")
                yield Button("Cancel", variant="error", id="btn-cancel")

    @on(Button.Pressed, "#btn-create")
    def on_create(self) -> None:
        story_id = self.query_one("#story-id", Input).value.strip()
        title = self.query_one("#story-title", Input).value.strip()
        author = self.query_one("#story-author", Input).value.strip()
        desc = self.query_one("#story-desc", Input).value.strip()

        if not story_id or not title:
            return

        self.dismiss({
            "id": story_id,
            "title": title,
            "author": author,
            "description": desc,
        })

    @on(Button.Pressed, "#btn-cancel")
    def on_cancel(self) -> None:
        self.dismiss(None)


class NewSceneScreen(ModalScreen[dict | None]):
    """Modal for creating a new scene."""

    def compose(self) -> ComposeResult:
        with Vertical(id="new-scene-dialog"):
            yield Label("Add New Scene", classes="dialog-title")
            yield Label("Scene ID:")
            yield Input(id="scene-id", placeholder="scene_xxx")
            yield Label("Title:")
            yield Input(id="scene-title", placeholder="Scene Title")
            with Horizontal(classes="dialog-buttons"):
                yield Button("Add", variant="success", id="btn-add")
                yield Button("Cancel", variant="error", id="btn-cancel")

    @on(Button.Pressed, "#btn-add")
    def on_add(self) -> None:
        scene_id = self.query_one("#scene-id", Input).value.strip()
        title = self.query_one("#scene-title", Input).value.strip()
        if not scene_id:
            return
        self.dismiss({"id": scene_id, "title": title})

    @on(Button.Pressed, "#btn-cancel")
    def on_cancel(self) -> None:
        self.dismiss(None)


class EditorApp(App):
    """Delta Green Story Editor — Textual TUI."""

    CSS = """
    #main-container {
        layout: horizontal;
    }
    #scene-list-panel {
        width: 30;
        border: solid green;
    }
    #editor-panel {
        width: 1fr;
        border: solid green;
    }
    #preview-panel {
        width: 40;
        border: solid green;
    }
    .dialog-title {
        text-align: center;
        text-style: bold;
        padding: 1;
        color: $success;
    }
    .dialog-buttons {
        align: center middle;
        padding: 1;
    }
    #new-story-dialog, #new-scene-dialog {
        align: center middle;
        padding: 1 2;
        background: $surface;
        border: thick $primary;
        width: 60;
        height: auto;
        max-height: 30;
    }
    .panel-title {
        text-style: bold;
        color: $success;
        padding: 0 1;
    }
    #status-bar {
        dock: bottom;
        height: 1;
        background: $success-darken-3;
        color: $text;
        padding: 0 1;
    }
    #scene-text-area {
        height: 1fr;
    }
    #choice-list {
        height: auto;
        max-height: 10;
    }
    """

    BINDINGS = [
        Binding("ctrl+n", "new_story", "New Story"),
        Binding("ctrl+o", "open_story", "Open Story"),
        Binding("ctrl+s", "save_story", "Save"),
        Binding("ctrl+v", "validate", "Validate"),
        Binding("ctrl+g", "show_graph", "Graph"),
        Binding("ctrl+q", "quit_app", "Quit"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.current_story: Story | None = None
        self.current_story_path: Path | None = None
        self.current_scene_id: str | None = None
        self.dirty = False

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal(id="main-container"):
            with Vertical(id="scene-list-panel"):
                yield Label("Scenes", classes="panel-title")
                yield ListView(id="scene-list")
                with Horizontal():
                    yield Button("+", variant="success", id="btn-add-scene", classes="btn-sm")
                    yield Button("-", variant="error", id="btn-del-scene", classes="btn-sm")
            with Vertical(id="editor-panel"):
                yield Label("Scene Editor", classes="panel-title")
                yield Label("Title:", id="lbl-scene-title")
                yield Input(id="scene-title-input", placeholder="Scene title")
                yield Label("Text:")
                yield TextArea(id="scene-text-area", language="markdown")
                yield Label("Choices:", id="lbl-choices")
                yield ListView(id="choice-list")
                with Horizontal():
                    yield Button("+ Choice", variant="success", id="btn-add-choice")
                    yield Button("Ending", variant="warning", id="btn-toggle-ending")
            with Vertical(id="preview-panel"):
                yield Label("Preview / Log", classes="panel-title")
                yield RichLog(id="preview-log", highlight=True, markup=True)
        yield Label("No story loaded — Ctrl+N: New | Ctrl+O: Open", id="status-bar")
        yield Footer()

    def on_mount(self) -> None:
        # Try loading the last used story
        scenarios = list_scenarios()
        if scenarios:
            try:
                self._load_story_file(scenarios[0]["path"])
            except Exception:
                pass

    def _load_story_file(self, path: str) -> None:
        """Load a story from file."""
        self.current_story = load_story(path)
        self.current_story_path = Path(path)
        self.dirty = False
        self._refresh_scene_list()
        self._update_status(f"Loaded: {self.current_story.title}")

        # Select first scene
        if self.current_story.scenes:
            first_id = self.current_story.starting_scene
            if first_id in self.current_story.scenes:
                self._select_scene(first_id)
            else:
                first_id = next(iter(self.current_story.scenes))
                self._select_scene(first_id)

    def _refresh_scene_list(self) -> None:
        """Refresh the scene list widget."""
        lv = self.query_one("#scene-list", ListView)
        lv.clear()
        if not self.current_story:
            return
        for scene_id, scene in self.current_story.scenes.items():
            label = f"{scene_id}"
            if scene.title:
                label += f" — {scene.title}"
            if scene.is_ending:
                label += " [END]"
            if scene_id == self.current_story.starting_scene:
                label = "▶ " + label
            lv.append(ListItem(Label(label), name=scene_id))

    def _select_scene(self, scene_id: str) -> None:
        """Load a scene into the editor."""
        if not self.current_story:
            return
        scene = self.current_story.get_scene(scene_id)
        if not scene:
            return

        self.current_scene_id = scene_id

        # Update editor widgets
        self.query_one("#scene-title-input", Input).value = scene.title or ""
        self.query_one("#scene-text-area", TextArea).text = scene.text or ""

        # Update choice list
        self._refresh_choice_list(scene)

        # Update preview
        self._update_preview(scene)

    def _refresh_choice_list(self, scene: Scene) -> None:
        """Refresh the choices list for current scene."""
        lv = self.query_one("#choice-list", ListView)
        lv.clear()
        for i, choice in enumerate(scene.choices):
            label = f"[{i+1}] {choice.text}"
            if choice.skill_check:
                label += f" [{choice.skill_check.skill}]"
            if choice.next_scene:
                label += f" → {choice.next_scene}"
            lv.append(ListItem(Label(label)))

    def _update_preview(self, scene: Scene) -> None:
        """Update the preview panel."""
        log = self.query_one("#preview-log", RichLog)
        log.clear()

        log.write(f"[bold green]— {scene.title or scene.id} —[/]")
        log.write("")
        log.write(f"[green]{scene.text}[/]")

        if scene.text_variants:
            log.write("")
            log.write("[dim]Text variants:[/]")
            for cond, text in scene.text_variants.items():
                log.write(f"  [yellow]{cond}:[/] {text[:60]}...")

        if scene.choices:
            log.write("")
            for i, c in enumerate(scene.choices, 1):
                extra = ""
                if c.skill_check:
                    extra = f" [yellow][{c.skill_check.skill}][/]"
                if c.san_check:
                    extra += " [red][SAN][/]"
                log.write(f"  [cyan][{i}][/] {c.text}{extra}")
                if c.next_scene:
                    log.write(f"      → {c.next_scene}")
                if c.skill_check:
                    log.write(f"      ✓ {c.skill_check.on_success} | ✗ {c.skill_check.on_failure}")

        if scene.combat:
            log.write("")
            log.write(f"[bold red]COMBAT: {scene.combat.description}[/]")
            log.write(f"  Threat: {scene.combat.threat_level} | Enemy: {scene.combat.enemy_skill}%")

        if scene.is_ending:
            log.write("")
            log.write(f"[bold bright_yellow]ENDING: {scene.ending_type or 'other'}[/]")

        if scene.on_enter:
            if scene.on_enter.set_flags:
                log.write("")
                log.write(f"[dim]Sets flags: {scene.on_enter.set_flags}[/]")
            if scene.on_enter.san_loss:
                log.write(f"[red]SAN on enter: {scene.on_enter.san_loss.success_loss}/{scene.on_enter.san_loss.failure_loss} ({scene.on_enter.san_loss.type})[/]")

    def _update_status(self, text: str) -> None:
        status = self.query_one("#status-bar", Label)
        dirty_mark = " *" if self.dirty else ""
        status.update(f"{text}{dirty_mark}")

    # --- Event handlers ---

    @on(ListView.Selected, "#scene-list")
    def on_scene_selected(self, event: ListView.Selected) -> None:
        if event.item.name:
            # Save current scene first
            self._save_current_scene_to_model()
            self._select_scene(event.item.name)

    @on(Input.Changed, "#scene-title-input")
    def on_title_changed(self, event: Input.Changed) -> None:
        self.dirty = True
        self._update_status(f"Editing: {self.current_scene_id}")

    @on(TextArea.Changed, "#scene-text-area")
    def on_text_changed(self, event: TextArea.Changed) -> None:
        self.dirty = True
        self._update_status(f"Editing: {self.current_scene_id}")

    @on(Button.Pressed, "#btn-add-scene")
    def on_add_scene(self) -> None:
        if not self.current_story:
            return
        self.push_screen(NewSceneScreen(), self._on_new_scene_result)

    def _on_new_scene_result(self, result: dict | None) -> None:
        if not result or not self.current_story:
            return
        scene_id = result["id"]
        if scene_id in self.current_story.scenes:
            self._update_status(f"Scene ID '{scene_id}' already exists!")
            return

        new_scene = Scene(
            id=scene_id,
            title=result.get("title", ""),
            text="Enter scene text here...",
        )
        self.current_story.scenes[scene_id] = new_scene
        self.dirty = True
        self._refresh_scene_list()
        self._select_scene(scene_id)
        self._update_status(f"Added scene: {scene_id}")

    @on(Button.Pressed, "#btn-del-scene")
    def on_del_scene(self) -> None:
        if not self.current_story or not self.current_scene_id:
            return
        if len(self.current_story.scenes) <= 1:
            self._update_status("Cannot delete the last scene")
            return
        del self.current_story.scenes[self.current_scene_id]
        self.dirty = True
        self._refresh_scene_list()
        first_id = next(iter(self.current_story.scenes))
        self._select_scene(first_id)
        self._update_status("Scene deleted")

    @on(Button.Pressed, "#btn-add-choice")
    def on_add_choice(self) -> None:
        if not self.current_story or not self.current_scene_id:
            return
        scene = self.current_story.scenes.get(self.current_scene_id)
        if not scene:
            return

        # Add a basic choice
        new_choice = Choice(text="New choice...", next_scene="")
        scene.choices.append(new_choice)
        self.dirty = True
        self._refresh_choice_list(scene)
        self._update_preview(scene)
        self._update_status(f"Added choice to {self.current_scene_id}")

    @on(Button.Pressed, "#btn-toggle-ending")
    def on_toggle_ending(self) -> None:
        if not self.current_story or not self.current_scene_id:
            return
        scene = self.current_story.scenes.get(self.current_scene_id)
        if not scene:
            return
        scene.is_ending = not scene.is_ending
        if scene.is_ending:
            scene.ending_type = "other"
        self.dirty = True
        self._refresh_scene_list()
        self._update_preview(scene)
        self._update_status(f"{'Marked' if scene.is_ending else 'Unmarked'} as ending")

    def _save_current_scene_to_model(self) -> None:
        """Save editor widget values back to the story model."""
        if not self.current_story or not self.current_scene_id:
            return
        scene = self.current_story.scenes.get(self.current_scene_id)
        if not scene:
            return

        scene.title = self.query_one("#scene-title-input", Input).value
        scene.text = self.query_one("#scene-text-area", TextArea).text

    # --- Actions ---

    def action_new_story(self) -> None:
        self.push_screen(NewStoryScreen(), self._on_new_story_result)

    def _on_new_story_result(self, result: dict | None) -> None:
        if not result:
            return

        starting = "scene_001"
        story = Story(
            id=result["id"],
            title=result["title"],
            author=result.get("author", ""),
            description=result.get("description", ""),
            starting_scene=starting,
            scenes={
                starting: Scene(
                    id=starting,
                    title="Opening Scene",
                    text="The story begins...",
                )
            },
        )

        path = SCENARIOS_DIR / f"{result['id']}.json"
        save_story(story, path)
        self._load_story_file(str(path))
        self._update_status(f"Created new story: {story.title}")

    def action_open_story(self) -> None:
        scenarios = list_scenarios()
        if not scenarios:
            self._update_status("No scenarios found")
            return
        # Cycle through available scenarios
        if self.current_story_path:
            current_name = self.current_story_path.name
            paths = [s["path"] for s in scenarios]
            try:
                idx = next(i for i, s in enumerate(scenarios) if s["file"] == current_name)
                next_idx = (idx + 1) % len(paths)
            except StopIteration:
                next_idx = 0
            self._save_current_scene_to_model()
            self._load_story_file(paths[next_idx])
        elif scenarios:
            self._load_story_file(scenarios[0]["path"])

    def action_save_story(self) -> None:
        if not self.current_story or not self.current_story_path:
            self._update_status("No story to save")
            return

        self._save_current_scene_to_model()
        save_story(self.current_story, self.current_story_path)
        self.dirty = False
        self._update_status(f"Saved: {self.current_story.title}")

    def action_validate(self) -> None:
        if not self.current_story:
            self._update_status("No story to validate")
            return

        self._save_current_scene_to_model()
        issues = self.current_story.validate_graph()
        log = self.query_one("#preview-log", RichLog)
        log.clear()

        if not issues:
            log.write("[bold green]Validation passed! No issues found.[/]")
        else:
            log.write(f"[bold red]Found {len(issues)} issue(s):[/]")
            for issue in issues:
                log.write(f"  [red]• {issue}[/]")

        self._update_status(f"Validation: {len(issues)} issue(s)")

    def action_show_graph(self) -> None:
        """Show a simple ASCII scene graph in the preview panel."""
        if not self.current_story:
            return

        log = self.query_one("#preview-log", RichLog)
        log.clear()
        log.write("[bold green]STORY GRAPH[/]")
        log.write("")

        story = self.current_story
        for scene_id, scene in story.scenes.items():
            prefix = "▶ " if scene_id == story.starting_scene else "  "
            suffix = " [END]" if scene.is_ending else ""
            log.write(f"{prefix}[bold]{scene_id}[/]{suffix}")

            targets: list[str] = []
            for choice in scene.choices:
                if choice.next_scene:
                    targets.append(choice.next_scene)
                if choice.skill_check:
                    targets.append(f"{choice.skill_check.on_success} (success)")
                    targets.append(f"{choice.skill_check.on_failure} (failure)")
                    if choice.skill_check.on_critical:
                        targets.append(f"{choice.skill_check.on_critical} (crit)")
                    if choice.skill_check.on_fumble:
                        targets.append(f"{choice.skill_check.on_fumble} (fumble)")

            if scene.combat:
                if scene.combat.on_survive:
                    targets.append(f"{scene.combat.on_survive} (survive)")
                if scene.combat.on_death:
                    targets.append(f"{scene.combat.on_death} (death)")

            for t in targets:
                log.write(f"    └→ {t}")

    def action_quit_app(self) -> None:
        if self.dirty:
            self._save_current_scene_to_model()
            if self.current_story and self.current_story_path:
                save_story(self.current_story, self.current_story_path)
        self.exit()


def run_editor() -> None:
    """Launch the editor app."""
    app = EditorApp()
    app.run()
