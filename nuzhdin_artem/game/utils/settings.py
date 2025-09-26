from dataclasses import dataclass


@dataclass
class Settings:
    window_width: int = 1600
    window_height: int = 900
    target_fps: int = 60

    bg_color: tuple[int, int, int] = (20, 22, 26)
    fg_color: tuple[int, int, int] = (236, 240, 241)
    accent_color: tuple[int, int, int] = (46, 204, 113)

    # Gameplay toggles
    hardcore: bool = False


