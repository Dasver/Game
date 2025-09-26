from __future__ import annotations

import pygame
import os
import io
import wave

from game.engine.scene_manager import Scene, SceneManager
from game.utils.settings import Settings


class MenuScene(Scene):
    def __init__(self, manager: SceneManager) -> None:
        self.manager = manager
        self.settings: Settings = manager.game.settings
        self.font_large: pygame.font.Font | None = None
        self.font_small: pygame.font.Font | None = None
        self.sfx_menu: pygame.mixer.Sound | None = None

    def on_enter(self) -> None:
        self.font_large = pygame.font.SysFont("consolas", 48)
        self.font_small = pygame.font.SysFont("consolas", 24)
        self._load_menu_sound()
        self._play_menu_sound()

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                # Переход к выбору игрока
                from game.scenes.player_select_scene import PlayerSelectScene
                self.manager.change_scene(PlayerSelectScene(self.manager))
            # hardcore toggle by password 1234 in menu (press keys 1-2-3-4 sequentially)
            if event.key == pygame.K_1:
                self._typed = "1"
            elif getattr(self, "_typed", "") == "1" and event.key == pygame.K_2:
                self._typed = "12"
            elif getattr(self, "_typed", "") == "12" and event.key == pygame.K_3:
                self._typed = "123"
            elif getattr(self, "_typed", "") == "123" and event.key == pygame.K_4:
                # toggle hardcore
                self.manager.game.settings.hardcore = True
                self._typed = ""

    def render(self, surface: pygame.Surface) -> None:
        surface.fill(self.settings.bg_color)
        title = self.font_large.render("Platformer", True, self.settings.fg_color)
        mode = "HARDCORE" if self.manager.game.settings.hardcore else "NORMAL"
        hint = self.font_small.render(f"Press Enter to Select Player  |  Mode: {mode}", True, self.settings.fg_color)
        rect_t = title.get_rect(center=(self.settings.window_width // 2, self.settings.window_height // 2 - 20))
        rect_h = hint.get_rect(center=(self.settings.window_width // 2, self.settings.window_height // 2 + 30))
        surface.blit(title, rect_t)
        surface.blit(hint, rect_h)

    # -----------------------------
    # Audio helpers
    # -----------------------------
    def _load_menu_sound(self) -> None:
        try:
            base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            candidate = os.path.join(base, "assets", "sfx", "menu.wav")
            if os.path.isfile(candidate):
                self.sfx_menu = pygame.mixer.Sound(candidate)
                return
        except Exception:
            pass
        # fallback: short soft tone
        try:
            freq = 44100
            duration = 0.18
            volume = 0.2
            buf = bytearray()
            for i in range(int(freq * duration)):
                v = int(9000 * volume) if (i % 40) < 20 else int(-9000 * volume)
                buf += int(v).to_bytes(2, 'little', signed=True)
            wbuf = io.BytesIO()
            with wave.open(wbuf, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(freq)
                wf.writeframes(bytes(buf))
            wbuf.seek(0)
            self.sfx_menu = pygame.mixer.Sound(file=wbuf)
        except Exception:
            self.sfx_menu = None

    def _play_menu_sound(self) -> None:
        if self.sfx_menu is not None:
            try:
                self.sfx_menu.play()
            except Exception:
                pass


