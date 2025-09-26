import sys
from typing import Tuple
import pygame

from game.engine.scene_manager import SceneManager
from game.utils.settings import Settings


class Game:
    def __init__(self) -> None:
        # Initialize mixer with low latency settings before pygame.init()
        try:
            pygame.mixer.pre_init(44100, -16, 2, 512)
        except Exception:
            pass
        pygame.init()
        pygame.display.set_caption("Platformer - Pygame")
        self.settings = Settings()
        self.screen = pygame.display.set_mode((self.settings.window_width, self.settings.window_height))
        self.clock = pygame.time.Clock()
        self.scene_manager = SceneManager(self)
        # Set initial scene lazily to avoid circular imports
        from game.scenes.menu_scene import MenuScene
        self.scene_manager.change_scene(MenuScene(self.scene_manager))

    def run(self) -> None:
        while True:
            delta_time_seconds = self.clock.tick(self.settings.target_fps) / 1000.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit(0)
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    # Forward to current scene first; allow it to handle pause/menus
                    if not self.scene_manager.handle_escape():
                        pygame.quit()
                        sys.exit(0)
                self.scene_manager.handle_event(event)

            self.scene_manager.update(delta_time_seconds)
            self.scene_manager.render(self.screen)
            # Apply hardcore tweaks dynamically
            if self.settings.hardcore:
                try:
                    # Slight global tint to indicate hardcore
                    overlay = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
                    overlay.fill((30, 0, 0, 40))
                    self.screen.blit(overlay, (0, 0))
                except Exception:
                    pass
            pygame.display.flip()


