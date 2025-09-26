from __future__ import annotations

from typing import Optional
import pygame


class Scene:
    def on_enter(self) -> None:
        pass

    def on_exit(self) -> None:
        pass

    def handle_event(self, event: pygame.event.Event) -> None:
        pass

    def handle_escape(self) -> bool:
        return False

    def update(self, dt: float) -> None:
        pass

    def render(self, surface: pygame.Surface) -> None:
        pass


class SceneManager:
    def __init__(self, game: "Game") -> None:
        self.game = game
        self.current_scene: Optional[Scene] = None

    def change_scene(self, scene: Scene) -> None:
        if self.current_scene is not None:
            self.current_scene.on_exit()
        self.current_scene = scene
        self.current_scene.on_enter()

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.current_scene is not None:
            self.current_scene.handle_event(event)

    def handle_escape(self) -> bool:
        if self.current_scene is None:
            return False
        return self.current_scene.handle_escape()

    def update(self, dt: float) -> None:
        if self.current_scene is not None:
            self.current_scene.update(dt)

    def render(self, surface: pygame.Surface) -> None:
        if self.current_scene is not None:
            self.current_scene.render(surface)


