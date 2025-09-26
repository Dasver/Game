from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple, List
import os
import io
import wave
import math
import random
import pygame

from game.engine.scene_manager import Scene, SceneManager
from game.utils.settings import Settings
from game.utils.database import GameDatabase, PlayerSave


@dataclass
class Player:
    x: float
    y: float
    width: int = 28
    height: int = 40
    velocity_x: float = 0.0
    velocity_y: float = 0.0
    on_ground: bool = False
    health: int = 100
    facing_right: bool = True
    flash_timer: float = 0.0
    # Realistic physics
    mass: float = 70.0  # kg (player mass)
    stamina: float = 100.0  # Stamina for running/jumping
    max_stamina: float = 100.0
    is_sprinting: bool = False
    is_crouching: bool = False
    is_breathing: bool = True  # Affects weapon accuracy
    breathing_cycle: float = 0.0  # Breathing cycle for weapon sway
    weapon_sway_x: float = 0.0  # Weapon sway from movement
    weapon_sway_y: float = 0.0
    recoil_x: float = 0.0  # Recoil accumulation
    recoil_y: float = 0.0
    armor: float = 0.0  # Armor protection (0-1)

    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x), int(self.y), self.width, self.height)


@dataclass
class Enemy:
    x: float
    y: float
    width: int = 28
    height: int = 36
    speed: float = 80.0
    shoot_cooldown: float = 1.5
    time_since_shot: float = 0.0
    max_health: int = 60
    health: int = 60
    flash_timer: float = 0.0
    # AI
    state: str = "patrol"  # patrol | chase | evade
    patrol_min_x: float = 0.0
    patrol_max_x: float = 0.0
    move_dir: int = 1
    vision_range: float = 420.0
    evade_timer: float = 0.0
    got_hit_timer: float = 0.0

    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x), int(self.y), self.width, self.height)


@dataclass
class Bullet:
    x: float
    y: float
    vx: float
    vy: float
    radius: int = 4
    is_enemy: bool = False
    damage: int = 1
    # Realistic ballistics
    mass: float = 0.01  # kg (bullet mass)
    drag_coefficient: float = 0.3  # Air resistance
    penetration_power: float = 1.0  # How well it penetrates cover
    max_range: float = 1000.0  # Maximum effective range
    distance_traveled: float = 0.0  # Track distance for ballistics
    is_armor_piercing: bool = False  # Can penetrate armor

    def rect(self) -> pygame.Rect:
        r = self.radius
        return pygame.Rect(int(self.x - r), int(self.y - r), r * 2, r * 2)


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    color: Tuple[int, int, int]
    radius: int
    gravity: float = 0.0



@dataclass
class AmmoDrop:
    x: float
    y: float
    amount: int
    life: float = 12.0
    radius: int = 6
    vy: float = -60.0
    gravity: float = 500.0

    def rect(self) -> pygame.Rect:
        r = self.radius
        return pygame.Rect(int(self.x - r), int(self.y - r), r * 2, r * 2)


@dataclass
class Boss:
    x: float
    y: float
    width: int = 44
    height: int = 56
    speed: float = 70.0
    throw_cooldown: float = 2.4
    time_since_throw: float = 0.0
    max_health: int = 400
    health: int = 400
    flash_timer: float = 0.0
    is_miniboss: bool = False
    # Weapon system for minibosses
    weapon: Weapon | None = None
    shoot_cooldown: float = 0.15  # Time between shots for MG
    time_since_shot: float = 0.0

    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x), int(self.y), self.width, self.height)


@dataclass
class Grenade:
    x: float
    y: float
    vx: float
    vy: float
    radius: int = 6
    fuse: float = 1.2
    exploded: bool = False
    is_friendly: bool = False

    def rect(self) -> pygame.Rect:
        r = self.radius
        return pygame.Rect(int(self.x - r), int(self.y - r), r * 2, r * 2)

@dataclass
class ExplosionFX:
    x: float
    y: float
    radius: float
    max_radius: float
    life: float
    start_delay: float = 0.0

@dataclass
class Weapon:
    name: str
    image: pygame.Surface | None
    magazine_size: int = 12
    ammo_in_mag: int = 12
    ammo_reserve: int = 72
    reload_time: float = 1.2
    is_reloading: bool = False
    reload_timer: float = 0.0
    bullet_speed: float = 520.0
    offset: Tuple[int, int] = (18, 10)
    # Fire mode
    fire_mode: str = "single"  # single | burst | auto
    fire_rate: float = 6.0      # shots per second (auto)
    burst_size: int = 3
    burst_gap: float = 0.07     # seconds between burst shots
    time_since_last_shot: float = 0.0
    is_firing: bool = False
    burst_remaining: int = 0
    # Shotgun specifics
    pellets_count: int = 1
    pellet_spread_deg: float = 0.0
    pellet_damage: int = 34
    shell_reload_time: float = 0.0  # >0 means per-shell reload
    # Weapon spread (for all weapons)
    spread_deg: float = 0.0  # Base spread in degrees
    spread_increase_per_shot: float = 0.0  # How much spread increases per shot
    spread_recovery_rate: float = 0.0  # How fast spread recovers
    current_spread: float = 0.0  # Current spread value
    # Overheat (for MG)
    heat: float = 0.0
    heat_per_shot: float = 0.0
    heat_cool_rate: float = 0.0
    heat_max: float = 0.0
    overheated: bool = False
    # Realistic weapon mechanics
    recoil_force: float = 0.0  # Recoil force per shot
    recoil_recovery_rate: float = 0.0  # How fast recoil recovers
    weight: float = 1.0  # Weapon weight (affects movement)
    barrel_length: float = 0.3  # Barrel length (affects accuracy)
    bullet_penetration: float = 1.0  # Bullet penetration power
    armor_piercing: bool = False  # Can penetrate armor
    muzzle_velocity: float = 520.0  # Bullet velocity at muzzle


class PlayScene(Scene):
    def __init__(self, manager: SceneManager) -> None:
        self.manager = manager
        self.settings: Settings = manager.game.settings
        self.player = Player(100, 100)
        self.gravity = 2000.0
        self.move_speed = 300.0
        self.jump_speed = 820.0
        self.ground_y = self.settings.window_height - 100
        self.font: pygame.font.Font | None = None
        self.big_font: pygame.font.Font | None = None

        # Combat systems
        self.player_bullets: List[Bullet] = []
        self.enemy_bullets: List[Bullet] = []
        self.enemies: List[Enemy] = []
        self.enemy_spawn_timer: float = 0.0
        self.enemy_spawn_interval: float = 2.25
        self.is_game_over: bool = False
        # Waves / missions
        self.current_wave: int = 1
        self.kills_in_wave: int = 0
        self.wave_target: int = 0
        self.wave_banner_timer: float = 0.0
        # Weapons
        self.weapons: List[Weapon] = []
        self.weapon_index: int = 0
        # Economy / shop
        self.credits: int = 0
        self.shop_open: bool = False
        self.damage_multiplier: float = 1.0
        self.grenade_count: int = 0
        # Money scaling per wave
        self.money_multiplier: float = 1.0
        # Shop meta
        self.shop_counts: dict[str, int] = {
            "ammo": 0,
            "damage": 0,
            "heal": 0,
            "shotgun": 0,
            "ak": 0,
            "grenade": 0,
            "mg": 0,
        }
        self.shop_base_prices: dict[str, int] = {
            "ammo": 30,
            "damage": 50,
            "heal": 40,
            "shotgun": 200,
            "ak": 300,
            "grenade": 60,
            "mg": 550,
        }
        self.shop_price_growth: float = 1.21
        # Admin
        self.admin_unlocked: bool = False
        self.admin_open: bool = False
        self.admin_code_mode: bool = False
        self._admin_code_buf: str = ""
        self.god_mode: bool = False
        self.debug_mode: bool = False
        # Menu selections
        self.shop_selected_index: int = 0
        self.admin_selected_index: int = 0
        # Shop tabs: 0 = upgrades, 1 = armory
        self.shop_tab: int = 0
        # Weapon tabs (index into self.weapons when shop_tab==2)
        self.weapon_tab_index: int = 0
        # Locations
        self.location_index: int = 0
        self.locations = [
            {"name": "Forest",      "bg": (25, 30, 34),  "ground": 100, "spawn": 2.25},
            {"name": "Desert",      "bg": (35, 28, 20),  "ground": 140, "spawn": 1.90},
            {"name": "Arctic",      "bg": (18, 26, 34),  "ground": 120, "spawn": 2.60},
            {"name": "City",        "bg": (22, 27, 33),  "ground": 110, "spawn": 2.10},
            {"name": "Factory",     "bg": (28, 28, 28),  "ground": 130, "spawn": 1.85},
            {"name": "Ruins",       "bg": (30, 24, 26),  "ground": 115, "spawn": 2.40},
            {"name": "Canyon",      "bg": (44, 29, 18),  "ground": 150, "spawn": 1.80},
            {"name": "Volcano",     "bg": (48, 18, 18),  "ground": 135, "spawn": 1.70},
            {"name": "Marsh",       "bg": (18, 34, 26),  "ground": 110, "spawn": 2.30},
            {"name": "Mountains",   "bg": (18, 22, 30),  "ground": 160, "spawn": 2.00},
            {"name": "Harbor",      "bg": (16, 28, 36),  "ground": 105, "spawn": 2.15},
            {"name": "Temple",      "bg": (26, 22, 30),  "ground": 125, "spawn": 2.05},
            {"name": "Fields",      "bg": (20, 30, 22),  "ground": 100, "spawn": 2.35},
            {"name": "Graveyard",   "bg": (18, 18, 24),  "ground": 120, "spawn": 2.45},
            {"name": "Labs",        "bg": (18, 26, 26),  "ground": 130, "spawn": 1.95},
            {"name": "Bazaar",      "bg": (34, 24, 16),  "ground": 115, "spawn": 2.20},
            {"name": "Oasis",       "bg": (20, 32, 28),  "ground": 110, "spawn": 2.50},
            {"name": "Glacier",     "bg": (16, 28, 36),  "ground": 145, "spawn": 2.65},
            {"name": "Outpost",     "bg": (24, 26, 28),  "ground": 120, "spawn": 2.10},
            {"name": "Night City",  "bg": (16, 18, 26),  "ground": 110, "spawn": 1.90},
        ]
        # VFX and camera
        self.particles: List[Particle] = []
        self.explosions: List[ExplosionFX] = []
        self.shake_timer: float = 0.0
        self.shake_intensity: float = 0.0
        # Animation helpers
        self.player_anim_time: float = 0.0
        self.run_dust_timer: float = 0.0
        self._was_on_ground: bool = False
        # Drops
        self.ammo_drops: List[AmmoDrop] = []
        # Boss and grenades
        self.bosses: List[Boss] = []
        self.grenades: List[Grenade] = []
        # Sprites
        self.player_image: pygame.Surface | None = None
        self.enemy_image: pygame.Surface | None = None
        # Audio
        self.sfx_switch: pygame.mixer.Sound | None = None
        self.sfx_shoot: pygame.mixer.Sound | None = None
        self.sfx_reload: pygame.mixer.Sound | None = None
        self.sfx_spawn: pygame.mixer.Sound | None = None
        self.sfx_death: pygame.mixer.Sound | None = None
        
        # Initialize save system
        self._init_save_system()

    # -----------------------------
    # Save system variables
    # -----------------------------
    def _init_save_system(self):
        """Инициализация системы сохранений"""
        self.database = GameDatabase()
        self.current_player_id: Optional[int] = None
        self.current_player_name: str = "Игрок"
        self.kills_total: int = 0
        self.play_time_start: int = 0
        self.auto_save_timer: float = 0.0
        self.auto_save_interval: float = 30.0  # Auto-save every 30 seconds
    
    def save_game(self) -> bool:
        """Сохранение игры"""
        if self.current_player_id is None:
            return False
        
        # Подготовка данных оружия для сохранения
        weapons_data = []
        for weapon in self.weapons:
            weapon_dict = {
                'name': weapon.name,
                'magazine_size': weapon.magazine_size,
                'ammo_in_mag': weapon.ammo_in_mag,
                'ammo_reserve': weapon.ammo_reserve,
                'reload_time': weapon.reload_time,
                'bullet_speed': weapon.bullet_speed,
                'fire_mode': weapon.fire_mode,
                'fire_rate': weapon.fire_rate,
                'pellets_count': weapon.pellets_count,
                'pellet_spread_deg': weapon.pellet_spread_deg,
                'pellet_damage': weapon.pellet_damage,
                'spread_deg': weapon.spread_deg,
                'spread_increase_per_shot': weapon.spread_increase_per_shot,
                'spread_recovery_rate': weapon.spread_recovery_rate,
                'recoil_force': weapon.recoil_force,
                'recoil_recovery_rate': weapon.recoil_recovery_rate,
                'weight': weapon.weight,
                'barrel_length': weapon.barrel_length,
                'bullet_penetration': weapon.bullet_penetration,
                'armor_piercing': weapon.armor_piercing,
                'muzzle_velocity': weapon.muzzle_velocity,
                'heat_per_shot': weapon.heat_per_shot,
                'heat_cool_rate': weapon.heat_cool_rate,
                'heat_max': weapon.heat_max,
            }
            weapons_data.append(weapon_dict)
        
        # Создание объекта сохранения
        player_save = PlayerSave(
            player_id=self.current_player_id,
            name=self.current_player_name,
            credits=self.credits,
            current_wave=self.current_wave,
            kills_total=self.kills_total,
            damage_multiplier=self.damage_multiplier,
            grenade_count=self.grenade_count,
            shop_counts=self.shop_counts.copy(),
            weapons=weapons_data,
            weapon_index=self.weapon_index,
            last_save_time=pygame.time.get_ticks(),
            play_time_seconds=self._get_play_time()
        )
        
        return self.database.save_player(player_save)
    
    def _get_play_time(self) -> int:
        """Получение времени игры в секундах"""
        if self.play_time_start > 0:
            return (pygame.time.get_ticks() - self.play_time_start) // 1000
        return 0
    
    def _load_weapons_from_save(self, weapons_data: List[dict]):
        """Загрузка оружия из сохранения"""
        self.weapons = []
        for weapon_dict in weapons_data:
            weapon = Weapon(
                name=weapon_dict['name'],
                image=None,  # Изображение будет загружено отдельно
                magazine_size=weapon_dict['magazine_size'],
                ammo_in_mag=weapon_dict['ammo_in_mag'],
                ammo_reserve=weapon_dict['ammo_reserve'],
                reload_time=weapon_dict['reload_time'],
                bullet_speed=weapon_dict['bullet_speed'],
                fire_mode=weapon_dict['fire_mode'],
                fire_rate=weapon_dict['fire_rate'],
                pellets_count=weapon_dict['pellets_count'],
                pellet_spread_deg=weapon_dict['pellet_spread_deg'],
                pellet_damage=weapon_dict['pellet_damage'],
                spread_deg=weapon_dict['spread_deg'],
                spread_increase_per_shot=weapon_dict['spread_increase_per_shot'],
                spread_recovery_rate=weapon_dict['spread_recovery_rate'],
                recoil_force=weapon_dict['recoil_force'],
                recoil_recovery_rate=weapon_dict['recoil_recovery_rate'],
                weight=weapon_dict['weight'],
                barrel_length=weapon_dict['barrel_length'],
                bullet_penetration=weapon_dict['bullet_penetration'],
                armor_piercing=weapon_dict['armor_piercing'],
                muzzle_velocity=weapon_dict['muzzle_velocity'],
                heat_per_shot=weapon_dict['heat_per_shot'],
                heat_cool_rate=weapon_dict['heat_cool_rate'],
                heat_max=weapon_dict['heat_max'],
            )
            self.weapons.append(weapon)
        
        # Загружаем изображения для оружия
        for weapon in self.weapons:
            weapon.image = self._load_weapon_image(weapon.name)
    
    def _load_weapon_image(self, weapon_name: str) -> Optional[pygame.Surface]:
        """Загрузка изображения оружия по имени"""
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        assets_dir = os.path.join(base, "assets", "weapons")
        
        if not os.path.isdir(assets_dir):
            return None
        
        # Поиск файла изображения
        for f in os.listdir(assets_dir):
            fname = f.lower()
            weapon_lower = weapon_name.lower()
            
            # Специальная обработка для разных типов оружия
            if weapon_lower == "glock" and "glock" in fname:
                return self._load_and_scale_image(os.path.join(assets_dir, f))
            elif weapon_lower == "shotgun" and "shotgun" in fname:
                return self._load_and_scale_image(os.path.join(assets_dir, f))
            elif ("ak" in weapon_lower or "rifle" in weapon_lower) and ("ak" in fname or "rifle" in fname):
                return self._load_and_scale_image(os.path.join(assets_dir, f))
            elif ("mg" in weapon_lower or "minigun" in weapon_lower) and ("mg" in fname or "minigun" in fname):
                return self._load_and_scale_image(os.path.join(assets_dir, f))
        
        return None
    
    def _load_and_scale_image(self, image_path: str) -> Optional[pygame.Surface]:
        """Загрузка и масштабирование изображения"""
        try:
            im = pygame.image.load(image_path).convert_alpha()
            scale_w = int(self.player.width * 1.5)
            scale_h = int(self.player.height * 0.5)
            return pygame.transform.smoothscale(im, (max(8, scale_w), max(6, scale_h)))
        except Exception:
            return None

    # -----------------------------
    # Helpers
    # -----------------------------
    def _price_of(self, key: str) -> int:
        if key == 'grenade':
            return int(self.shop_base_prices[key])
        return int(self.shop_base_prices[key] * (self.shop_price_growth ** self.shop_counts[key]))

    def on_enter(self) -> None:
        self.font = pygame.font.SysFont("consolas", 20)
        self.big_font = pygame.font.SysFont("consolas", 44)
        self._load_weapons_from_assets()
        self._load_sprite_images()
        # Ensure location-dependent parameters (ground, spawn rate) are applied
        self._set_location(self.location_index)
        # Initialize first wave
        self._start_wave(1)
        # Load sfx
        self._load_switch_sound()
        self._load_shoot_sound()
        self._load_reload_sound()
        self._load_spawn_sound()
        self._load_death_sound()

    def handle_event(self, event: pygame.event.Event) -> None:
        # Admin immediate actions take priority (handle only on KEYDOWN)
        if self.admin_open and not self.shop_open and event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
            self._activate_admin_option(self.admin_selected_index)
            return
        if self.is_game_over:
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                # Restart scene
                from game.scenes.play_scene import PlayScene
                self.manager.change_scene(PlayScene(self.manager))
            return

        # Shop/Admin controls intercept
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_TAB,):
            self.shop_open = not self.shop_open
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_m:
            if not self.admin_unlocked and not self.admin_code_mode:
                # Enter code mode
                self.admin_code_mode = True
                self._admin_code_buf = ""
                return
            if self.admin_unlocked:
                self.admin_open = not self.admin_open
                if self.admin_open:
                    self.shop_open = False
                return
        # Capture code digits when in code mode
        if self.admin_code_mode and event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6, pygame.K_7, pygame.K_8, pygame.K_9, pygame.K_0):
                self._admin_code_buf += chr(event.key)
                if len(self._admin_code_buf) >= 4:
                    if self._admin_code_buf.endswith("1234"):
                        self.admin_unlocked = True
                        self.admin_code_mode = False
                        self.admin_open = True
                        self.shop_open = False
                    else:
                        self.admin_code_mode = False
                        self._admin_code_buf = ""
                return
            if event.key == pygame.K_ESCAPE:
                self.admin_code_mode = False
                self._admin_code_buf = ""
                return
        if self.shop_open or self.admin_open:
            if event.type == pygame.KEYDOWN:
                # navigation for both shop/admin
                if event.key in (pygame.K_UP, pygame.K_w):
                    if self.shop_open:
                        self.shop_selected_index = max(0, self.shop_selected_index - 1)
                    elif self.admin_open:
                        self.admin_selected_index = max(0, self.admin_selected_index - 1)
                    return
                if event.key in (pygame.K_DOWN, pygame.K_s):
                    if self.shop_open:
                        # clamp by tab: shop has 4 entries (0..3), armory has 5 entries (0..4; Glock non-purchasable)
                        max_idx = 3 if self.shop_tab == 0 else 4
                        self.shop_selected_index = min(max_idx, self.shop_selected_index + 1)
                    elif self.admin_open:
                        self.admin_selected_index = min(4, self.admin_selected_index + 1)
                    return
                if event.key in (pygame.K_TAB, pygame.K_a, pygame.K_d):
                    if self.shop_open:
                        # toggle shop tab
                        self.shop_tab = 1 - self.shop_tab
                        self.shop_selected_index = 0
                        self.admin_open = False
                        return
            # Mouse click on shop tabs and items
            if self.shop_open and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = event.pos
                # Tabs bar geometry (must match render)
                panel_w = min(560, self.settings.window_width - 80)
                panel_x = (self.settings.window_width - panel_w) // 2
                panel_y = 60
                tabs_h = 34
                tab_w = panel_w // 2
                if panel_y - tabs_h - 10 <= my <= panel_y - 10:
                    if panel_x <= mx < panel_x + tab_w:
                        self.shop_tab = 0
                        self.shop_selected_index = 0
                        return
                    if panel_x + tab_w <= mx <= panel_x + panel_w:
                        self.shop_tab = 1
                        self.shop_selected_index = 0
                        return
                # Weapon tabs row above
                wt_y = panel_y - tabs_h - 10 - (tabs_h + 6)
                if wt_y <= my <= wt_y + tabs_h:
                    if len(self.weapons) > 0:
                        num_tabs = len(self.weapons)
                        per_w = max(80, panel_w // max(1, num_tabs))
                        idx = (mx - panel_x) // per_w
                        if 0 <= idx < num_tabs:
                            self.shop_tab = 2
                            self.weapon_tab_index = int(idx)
                            self.shop_selected_index = 0
                            return
                # Click-to-select/buy inside panel list
                list_top_y = panel_y + 8
                panel_h = 280  # Match the shop panel height
                if panel_x <= mx <= panel_x + panel_w and panel_y <= my <= panel_y + panel_h:
                    # compute index in rendered lines (0: title, 1: money, 2.. selectable)
                    rel = my - list_top_y
                    line = int(rel // 36)
                    if line >= 2:
                        # Check if click is within the actual line bounds
                        line_start_y = list_top_y + line * 36
                        line_end_y = line_start_y + 36
                        if line_start_y <= my <= line_end_y:
                            self.shop_selected_index = line - 2
                            # attempt buy on click
                            if self.shop_tab == 0:
                                m = {0:1, 1:2, 2:3, 3:6}
                                if self.shop_selected_index in m:
                                    self._buy_item(m[self.shop_selected_index])
                                    return
                            elif self.shop_tab == 1:
                                idx = self.shop_selected_index
                                if idx == 1:
                                    self._buy_item(4); return
                                elif idx == 2:
                                    self._buy_item(5); return
                                elif idx == 3:
                                    self._buy_item(7); return
                                elif idx == 4:
                                    self._buy_item(6); return
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    if self.admin_open and not self.shop_open:
                        self._activate_admin_option(self.admin_selected_index)
                        return
                    if self.shop_open:
                        if self.shop_tab == 0:
                            # Shop mapping: 0->slot1, 1->slot2, 2->slot3, 3->slot6 (grenade)
                            m = {0:1, 1:2, 2:3, 3:6}
                            if self.shop_selected_index in m:
                                self._buy_item(m[self.shop_selected_index])
                                return
                        elif self.shop_tab == 1:
                            # Armory mapping: idx 0=Glock (ignore), 1=Shotgun(slot4), 2=AK(slot5), 3=MG(slot7), 4=Grenade(slot6)
                            idx = self.shop_selected_index
                            if idx == 1:
                                self._buy_item(4); return
                            elif idx == 2:
                                self._buy_item(5); return
                            elif idx == 3:
                                self._buy_item(7); return
                            elif idx == 4:
                                self._buy_item(6); return
                    return
                # direct hotkeys in shop (only for upgrades and grenades)
                if event.type == pygame.KEYDOWN and self.shop_open and self.shop_tab == 0:
                    if event.key == pygame.K_1:
                        self._buy_item(1)
                    if event.key == pygame.K_2:
                        self._buy_item(2)
                    if event.key == pygame.K_3:
                        self._buy_item(3)
                    if event.key == pygame.K_4:
                        self._buy_item(6)
                # Admin toggles
                if event.type == pygame.KEYDOWN and self.admin_open:
                    if event.key == pygame.K_g:
                        self.god_mode = not self.god_mode
                    if event.key == pygame.K_h:
                        self.manager.game.settings.hardcore = not self.manager.game.settings.hardcore
                    if event.key == pygame.K_k:
                        self.kills_in_wave = self.wave_target
                        self._on_wave_complete()
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_TAB, pygame.K_m):
                    self.shop_open = False
                    self.admin_open = False
            return
        
        # Save game with F5
        if event.type == pygame.KEYDOWN and event.key == pygame.K_F5:
            if self.save_game():
                print(f"Игра сохранена для игрока {self.current_player_name}")
            else:
                print("Ошибка сохранения игры")

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            wpn = self._current_weapon()
            if wpn is not None:
                wpn.is_firing = True
                if wpn.fire_mode == "single":
                    self._try_fire()
                elif wpn.fire_mode == "burst":
                    wpn.burst_remaining = wpn.burst_size
                    self._try_fire()
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            wpn = self._current_weapon()
            if wpn is not None:
                wpn.is_firing = False
                wpn.burst_remaining = 0
        if event.type == pygame.MOUSEWHEEL:
            if event.y > 0:
                self._next_weapon()
            elif event.y < 0:
                self._prev_weapon()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_f:
                self._try_fire()
            if event.key == pygame.K_g:
                self._throw_player_grenade()
            if event.key == pygame.K_r:
                self._start_reload()
            if pygame.K_1 <= event.key <= pygame.K_9:
                idx = event.key - pygame.K_1
                self._select_weapon_index(idx)
            if event.key in (pygame.K_q,):
                self._prev_weapon()
            if event.key in (pygame.K_e,):
                self._next_weapon()
            if event.key == pygame.K_v:
                self._cycle_fire_mode()
            if event.key == pygame.K_b:
                self._play_switch_sound()
            # location controls
            if event.key == pygame.K_LEFTBRACKET:
                self._set_location((self.location_index - 1) % len(self.locations))
            if event.key == pygame.K_RIGHTBRACKET:
                self._set_location((self.location_index + 1) % len(self.locations))
            # F1..F12 direct mapping to first 12 locations
            if event.key == pygame.K_F1:
                self._set_location(0)
            if event.key == pygame.K_F2:
                self._set_location(1)
            if event.key == pygame.K_F3:
                self._set_location(2)
            if event.key == pygame.K_F4:
                self._set_location(3)
            if event.key == pygame.K_F5:
                self._set_location(4)
            if event.key == pygame.K_F6:
                self._set_location(5)
            if event.key == pygame.K_F7:
                self._set_location(6)
            if event.key == pygame.K_F8:
                self._set_location(7)
            if event.key == pygame.K_F9:
                self._set_location(8)
            if event.key == pygame.K_F10:
                self._set_location(9)
            if event.key == pygame.K_F11:
                self._set_location(10)
            if event.key == pygame.K_F12:
                self._set_location(11)

    def handle_escape(self) -> bool:
        # Let ESC return to menu
        from game.scenes.menu_scene import MenuScene
        self.manager.change_scene(MenuScene(self.manager))
        return True

    def update(self, dt: float) -> None:
        if self.is_game_over:
            return

        # Auto-save functionality
        if self.current_player_id is not None:
            self.auto_save_timer += dt
            if self.auto_save_timer >= self.auto_save_interval:
                self.save_game()
                self.auto_save_timer = 0.0

        # Cache previous ground state for landing effects
        self._was_on_ground = self.player.on_ground

        # Pause gameplay when shop is open (but keep particles/shake)
        if self.shop_open or self.admin_open:
            self._update_particles(dt)
            self._update_shake(dt)
            return

        keys = pygame.key.get_pressed()
        self.player.velocity_x = 0.0
        
        # Check for sprinting (Shift key)
        is_sprinting = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
        self.player.is_sprinting = is_sprinting and self.player.stamina > 0
        
        # Calculate movement speed based on stamina and weapon weight
        wpn = self._current_weapon()
        weapon_weight_factor = 1.0
        if wpn is not None:
            weapon_weight_factor = max(0.5, 1.0 - (wpn.weight * 0.1))  # Heavier weapons slow movement
        
        base_speed = self.move_speed * weapon_weight_factor
        sprint_speed = base_speed * 1.5 if self.player.is_sprinting else base_speed
        
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            self.player.velocity_x -= sprint_speed
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            self.player.velocity_x += sprint_speed
        
        # Update stamina
        if self.player.is_sprinting:
            self.player.stamina = max(0, self.player.stamina - 30.0 * dt)  # Drain stamina while sprinting
        else:
            self.player.stamina = min(self.player.max_stamina, self.player.stamina + 20.0 * dt)  # Recover stamina

        # Crouching (Ctrl key)
        self.player.is_crouching = keys[pygame.K_LCTRL] or keys[pygame.K_RCTRL]
        
        # Jump (only if not crouching)
        if (keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP]) and self.player.on_ground and not self.player.is_crouching:
            self.player.velocity_y = -self.jump_speed
            self.player.on_ground = False

        # Reloading
        wpn = self._current_weapon()
        if wpn is not None and wpn.is_reloading:
            wpn.reload_timer += dt
            if "shotgun" in wpn.name.lower() and wpn.shell_reload_time > 0.0:
                # per-shell reload
                if wpn.reload_timer >= wpn.shell_reload_time and wpn.ammo_in_mag < wpn.magazine_size and wpn.ammo_reserve > 0:
                    wpn.reload_timer = 0.0
                    wpn.ammo_in_mag += 1
                    wpn.ammo_reserve -= 1
                    # stop reload when full or no reserve
                    if wpn.ammo_in_mag >= wpn.magazine_size or wpn.ammo_reserve <= 0:
                        wpn.is_reloading = False
            else:
                if wpn.reload_timer >= wpn.reload_time:
                    self._finish_reload()
        # Fire mode continuous handling
        if wpn is not None and not wpn.is_reloading:
            wpn.time_since_last_shot += dt
            if wpn.fire_mode == "auto" and wpn.is_firing:
                interval = 1.0 / max(0.1, wpn.fire_rate)
                if wpn.time_since_last_shot >= interval:
                    self._try_fire()
            elif wpn.fire_mode == "burst" and wpn.burst_remaining > 0:
                if wpn.time_since_last_shot >= max(0.02, wpn.burst_gap):
                    self._try_fire()
            # Overheat cooling
            if wpn.heat_max > 0.0:
                wpn.heat = max(0.0, wpn.heat - wpn.heat_cool_rate * dt)
                if wpn.heat <= wpn.heat_max * 0.25:
                    wpn.overheated = False
            
            # Spread recovery
            if wpn.spread_recovery_rate > 0.0:
                wpn.current_spread = max(0.0, wpn.current_spread - wpn.spread_recovery_rate * dt)
            
            # Recoil recovery
            if wpn.recoil_recovery_rate > 0.0:
                self.player.recoil_x = max(0.0, self.player.recoil_x - wpn.recoil_recovery_rate * dt)
                self.player.recoil_y = max(0.0, self.player.recoil_y - wpn.recoil_recovery_rate * dt)

        # Gravity
        self.player.velocity_y += self.gravity * dt

        # Integrate
        self.player.x += self.player.velocity_x * dt
        self.player.y += self.player.velocity_y * dt

        # Ground collision
        if self.player.y + self.player.height >= self.ground_y:
            self.player.y = self.ground_y - self.player.height
            self.player.velocity_y = 0.0
            self.player.on_ground = True
            if not self._was_on_ground:
                # Landing burst
                self._spawn_land_dust(self.player.x + self.player.width / 2, self.ground_y)
                self._bump_shake(0.06, 2.0)

        # Screen bounds
        self.player.x = max(0, min(self.player.x, self.settings.window_width - self.player.width))

        # Player animation tick
        speed_factor = min(1.5, abs(self.player.velocity_x) / max(1.0, self.move_speed))
        self.player_anim_time += dt * (6.0 * (1.0 if self.player.on_ground else 0.5) * (0.3 + 0.7 * speed_factor))
        
        # Breathing and weapon sway
        if self.player.is_breathing:
            self.player.breathing_cycle += dt * 2.0  # Breathing cycle
            breathing_sway = math.sin(self.player.breathing_cycle) * 0.2  # Reduced breathing sway
            
            # Movement sway (more sway when moving)
            movement_sway = abs(self.player.velocity_x) * 0.05  # Reduced movement sway
            
            # Crouching reduces sway
            crouch_factor = 0.3 if self.player.is_crouching else 1.0
            
            # Combine breathing and movement sway
            self.player.weapon_sway_x = (breathing_sway + movement_sway * (1 if random.random() > 0.5 else -1)) * crouch_factor
            self.player.weapon_sway_y = (breathing_sway * 0.3 + movement_sway * 0.2) * crouch_factor

        # Footstep dust while running
        if self.player.on_ground and abs(self.player.velocity_x) > 1.0:
            self.run_dust_timer += dt
            if self.run_dust_timer >= 0.08:
                self.run_dust_timer = 0.0
                foot_y = self.player.y + self.player.height
                foot_x = self.player.x + (6 if self.player.velocity_x >= 0 else self.player.width - 6)
                self._spawn_run_dust(foot_x, foot_y)

        # Update systems
        self._update_player_bullets(dt)
        self._spawn_enemies(dt)
        self._update_enemies(dt)
        self._update_enemy_bullets(dt)
        self._update_particles(dt)
        self._update_shake(dt)
        self._update_drops(dt)
        self._update_bosses(dt)
        self._update_grenades(dt)

    def render(self, surface: pygame.Surface) -> None:
        # Background gradient
        self._draw_gradient_background(surface)
        # Camera shake offset
        ox, oy = self._camera_offset()

        # Draw ground
        ground_rect = pygame.Rect(0 + ox, self.ground_y + oy, self.settings.window_width, self.settings.window_height - self.ground_y)
        pygame.draw.rect(surface, (60, 66, 74), ground_rect)

        # Draw player (simple bobbing animation + damage flash)
        prect = self.player.rect().move(ox, oy)
        bob = int(2 * (0.5 + 0.5 * pygame.math.Vector2(1, 0).rotate(self.player_anim_time * 360).x))
        prect.y -= bob
        if self.player_image is not None:
            img = self.player_image
            if not self.player.facing_right:
                img = pygame.transform.flip(img, True, False)
            surface.blit(img, (prect.x, prect.y))
        else:
            # Adjust player height when crouching
            if self.player.is_crouching:
                crouch_height = int(prect.height * 0.7)
                prect.y += prect.height - crouch_height
                prect.height = crouch_height
            pygame.draw.rect(surface, self.settings.accent_color, prect)
        if self.player.flash_timer > 0.0:
            alpha = int(180 * min(1.0, self.player.flash_timer / 0.12))
            flash = pygame.Surface((prect.width, prect.height), pygame.SRCALPHA)
            flash.fill((255, 255, 255, alpha))
            surface.blit(flash, (prect.x, prect.y))
        # Draw weapon sprite if available
        wpn = self._current_weapon()
        if wpn is not None and wpn.image is not None:
            px, py = int(self.player.x), int(self.player.y)
            wox, woy = wpn.offset
            img = wpn.image
            if not self.player.facing_right:
                img = pygame.transform.flip(img, True, False)
                weapon_x = int(self.player.x + self.player.width / 2) - wox - img.get_width()
            else:
                weapon_x = int(self.player.x + self.player.width / 2) + wox
            weapon_y = py + woy
            
            # Apply weapon sway and recoil (with limits)
            sway_x = int(max(-10, min(10, self.player.weapon_sway_x + self.player.recoil_x)))
            sway_y = int(max(-8, min(8, self.player.weapon_sway_y + self.player.recoil_y)))
            
            # Apply camera shake offset (ox, oy) only once when blitting
            surface.blit(img, (weapon_x + ox + sway_x, weapon_y + oy + sway_y))

        # Draw enemies
        for e in self.enemies:
            er = e.rect().move(ox, oy)
            # Always render enemies as black rectangles
            pygame.draw.rect(surface, (0, 0, 0), er)
            # Health bar
            bar_w = e.width
            bar_h = 5
            bx = int(e.x)
            by = int(e.y) - 8
            pygame.draw.rect(surface, (44, 62, 80), (bx + ox, by + oy, bar_w, bar_h))
            hp_w = int(bar_w * max(0, e.health) / e.max_health)
            pygame.draw.rect(surface, (46, 204, 113), (bx + ox, by + oy, hp_w, bar_h))
            if e.flash_timer > 0.0:
                alpha = int(160 * min(1.0, e.flash_timer / 0.12))
                flash = pygame.Surface((er.width, er.height), pygame.SRCALPHA)
                flash.fill((255, 255, 255, alpha))
                surface.blit(flash, (er.x, er.y))

        # Draw bullets
        for b in self.player_bullets:
            # Make bullets more visible with bright color and larger size
            bullet_x = int(b.x + ox)
            bullet_y = int(b.y + oy)
            # Keep shotgun pellets small, make other bullets larger
            bullet_radius = b.radius if b.radius <= 2 else max(5, b.radius)
            pygame.draw.circle(surface, (255, 255, 0), (bullet_x, bullet_y), bullet_radius)
            # Add a white outline for better visibility (only for larger bullets)
            if bullet_radius > 2:
                pygame.draw.circle(surface, (255, 255, 255), (bullet_x, bullet_y), bullet_radius, width=2)
        for b in self.enemy_bullets:
            pygame.draw.circle(surface, (255, 0, 0), (int(b.x + ox), int(b.y + oy)), max(3, b.radius))

        # Bosses
        for boss in self.bosses:
            br = boss.rect().move(ox, oy)
            pygame.draw.rect(surface, (0, 0, 0), br)
            
            # Draw weapon for miniboss
            if boss.is_miniboss and boss.weapon is not None and boss.weapon.image is not None:
                weapon_x = int(boss.x + boss.width / 2) + 15
                weapon_y = int(boss.y + boss.height / 2) - 5
                surface.blit(boss.weapon.image, (weapon_x + ox, weapon_y + oy))
            
            # Boss HP bar
            bar_w = boss.width
            bar_h = 6
            bx = int(boss.x)
            by = int(boss.y) - 10
            pygame.draw.rect(surface, (44, 62, 80), (bx + ox, by + oy, bar_w, bar_h))
            hp_w = int(bar_w * max(0, boss.health) / max(1, boss.max_health))
            pygame.draw.rect(surface, (231, 76, 60), (bx + ox, by + oy, hp_w, bar_h))
            
            # Heat bar for miniboss MG
            if boss.is_miniboss and boss.weapon is not None:
                heat_bar_w = boss.width
                heat_bar_h = 3
                heat_bar_x = int(boss.x)
                heat_bar_y = int(boss.y) - 16
                pygame.draw.rect(surface, (44, 62, 80), (heat_bar_x + ox, heat_bar_y + oy, heat_bar_w, heat_bar_h))
                heat_w = int(heat_bar_w * max(0, boss.weapon.heat) / max(1, boss.weapon.heat_max))
                heat_color = (255, 165, 0) if boss.weapon.overheated else (255, 255, 0)
                pygame.draw.rect(surface, heat_color, (heat_bar_x + ox, heat_bar_y + oy, heat_w, heat_bar_h))
            
            if boss.flash_timer > 0.0:
                alpha = int(160 * min(1.0, boss.flash_timer / 0.12))
                flash = pygame.Surface((br.width, br.height), pygame.SRCALPHA)
                flash.fill((255, 255, 255, alpha))
                surface.blit(flash, (br.x, br.y))

        # Grenades
        for g in self.grenades:
            pygame.draw.circle(surface, (149, 165, 166), (int(g.x + ox), int(g.y + oy)), g.radius)
            # visible collision radius
            pygame.draw.circle(surface, (255, 140, 0), (int(g.x + ox), int(g.y + oy)), 80, width=1)

        # Particles
        for p in self.particles:
            pygame.draw.circle(surface, p.color, (int(p.x + ox), int(p.y + oy)), max(1, p.radius))
        # Explosions
        for ex in self.explosions:
            alpha = int(180 * (ex.life / max(0.001, ex.max_radius)))
            ring = pygame.Surface((int(ex.radius * 2), int(ex.radius * 2)), pygame.SRCALPHA)
            pygame.draw.circle(ring, (255, 200, 60, min(255, max(0, alpha))), (int(ex.radius), int(ex.radius)), int(ex.radius), width=4)
            surface.blit(ring, (int(ex.x - ex.radius + ox), int(ex.y - ex.radius + oy)))

        # Drops
        for d in self.ammo_drops:
            pygame.draw.circle(surface, (52, 73, 94), (int(d.x + ox), int(d.y + oy)), d.radius)

        # HUD
        if wpn is not None:
            ammo_text = f"{wpn.ammo_in_mag}/{wpn.magazine_size} | {wpn.ammo_reserve}"
            reload_info = " (reloading...)" if wpn.is_reloading else ""
            weapon_name = f"{wpn.name} [{wpn.fire_mode}]"
        else:
            ammo_text = "-/- | -"
            reload_info = ""
            weapon_name = "NoWeapon"
        hud_text = self.font.render(
            f"[{self._current_location_name()} {self.location_index+1}/{len(self.locations)}] HP: {self.player.health} | {weapon_name} | Ammo: {ammo_text}{reload_info} | $ {self.credits} | Move: WASD/Arrows | Jump: Space | Shoot: Mouse1/F | Reload: R | Switch Weapon: Q/E or 1-9 | Shop: Tab | Admin: M | Locations: [ / ] or F1-F12 | ESC: Menu",
            True,
            self.settings.fg_color,
        )
        surface.blit(hud_text, (10, 8))
        # Debug overlay
        if getattr(self, 'debug_mode', False):
            dbg = [
                f"FPS: {int(pygame.time.Clock().get_fps()) if hasattr(self, 'clock') else self.settings.target_fps}",
                f"Enemies: {len(self.enemies)} | Bosses: {len(self.bosses)} | Bullets: {len(self.player_bullets)}/{len(self.enemy_bullets)}",
                f"Player: ({int(self.player.x)},{int(self.player.y)}) HP:{self.player.health}",
            ]
            for i, line in enumerate(dbg):
                s = self.font.render(line, True, (180, 180, 180))
                surface.blit(s, (10, 8 + hud_text.get_height() + 10 + i * 18))
        # Overheat bar for weapons that support it
        if wpn is not None and wpn.heat_max > 0.0:
            hx = 10
            hy = 8 + hud_text.get_height() + 6
            hw = 220
            hh = 8
            pygame.draw.rect(surface, (44, 62, 80), (hx, hy, hw, hh))
            ratio = min(1.0, max(0.0, wpn.heat / max(0.001, wpn.heat_max)))
            color = (231, 76, 60) if wpn.overheated else (241, 196, 15)
            pygame.draw.rect(surface, color, (hx, hy, int(hw * ratio), hh))
        
        # Spread bar for weapons that have spread
        if wpn is not None and wpn.spread_deg > 0.0:
            sx = 10
            sy = 8 + hud_text.get_height() + 6 + (10 if wpn.heat_max > 0.0 else 0)  # Below heat bar if it exists
            sw = 220
            sh = 6
            pygame.draw.rect(surface, (44, 62, 80), (sx, sy, sw, sh))
            # Show current spread as percentage of max spread (45 degrees)
            max_spread = 45.0
            spread_ratio = min(1.0, max(0.0, wpn.current_spread / max_spread))
            spread_color = (255, 100, 100) if spread_ratio > 0.7 else (100, 255, 100) if spread_ratio < 0.3 else (255, 255, 100)
            pygame.draw.rect(surface, spread_color, (sx, sy, int(sw * spread_ratio), sh))
        
        # Stamina bar
        if self.player.stamina < self.player.max_stamina:
            stx = 10
            sty = 8 + hud_text.get_height() + 6 + (10 if wpn and wpn.heat_max > 0.0 else 0) + (10 if wpn and wpn.spread_deg > 0.0 else 0)
            stw = 220
            sth = 6
            pygame.draw.rect(surface, (44, 62, 80), (stx, sty, stw, sth))
            stamina_ratio = self.player.stamina / self.player.max_stamina
            stamina_color = (100, 255, 100) if stamina_ratio > 0.5 else (255, 255, 100) if stamina_ratio > 0.2 else (255, 100, 100)
            pygame.draw.rect(surface, stamina_color, (stx, sty, int(stw * stamina_ratio), sth))

        if self.is_game_over:
            over = self.big_font.render("GAME OVER", True, (231, 76, 60))
            tip = self.font.render("Enter/Space: Restart | ESC: Menu", True, self.settings.fg_color)
            rect_o = over.get_rect(center=(self.settings.window_width // 2, self.settings.window_height // 2 - 20))
            rect_t = tip.get_rect(center=(self.settings.window_width // 2, self.settings.window_height // 2 + 24))
            surface.blit(over, rect_o)
            surface.blit(tip, rect_t)
        else:
            # Wave HUD
            wave_text = self.font.render(
                f"Wave {self.current_wave} | Kills {self.kills_in_wave}/{self.wave_target}", True, self.settings.fg_color
            )
            surface.blit(wave_text, (10, 8 + hud_text.get_height() + 12))
            # Wave banner
            if self.wave_banner_timer > 0.0:
                self.wave_banner_timer -= 1.0 / max(1, self.settings.target_fps)
                banner = self.big_font.render(f"Wave {self.current_wave}", True, (236, 240, 241))
                brect = banner.get_rect(center=(self.settings.window_width // 2, 60))
                surface.blit(banner, brect)

            # Ensure pricing helper is always defined in this scope
            price_of = self._price_of

            # Shop overlay
            if self.shop_open:
                overlay = pygame.Surface((self.settings.window_width, self.settings.window_height), pygame.SRCALPHA)
                overlay.fill((0, 0, 0, 160))
                surface.blit(overlay, (0, 0))
                # Draw tabs above panel
                panel_w = min(560, self.settings.window_width - 80)
                panel_h = 280
                panel_x = (self.settings.window_width - panel_w) // 2
                panel_y = 60
                tabs_h = 34
                tab_w = panel_w // 2
                # Tabs background
                pygame.draw.rect(surface, (24, 28, 32), (panel_x, panel_y - tabs_h - 10, panel_w, tabs_h))
                # Left tab (Upgrades), Right tab (Armory)
                left_active = (self.shop_tab == 0)
                right_active = (self.shop_tab == 1)
                pygame.draw.rect(surface, (40, 46, 54) if left_active else (30, 34, 40), (panel_x, panel_y - tabs_h - 10, tab_w, tabs_h))
                pygame.draw.rect(surface, (40, 46, 54) if right_active else (30, 34, 40), (panel_x + tab_w, panel_y - tabs_h - 10, tab_w, tabs_h))
                # Weapon tabs row (appears only if player has more than 1 weapon)
                has_weapon_tabs = len(self.weapons) > 1
                if has_weapon_tabs:
                    wt_y = panel_y - tabs_h - 10 - (tabs_h + 6)
                    pygame.draw.rect(surface, (24, 28, 32), (panel_x, wt_y, panel_w, tabs_h))
                    # Show a tab per weapon owned
                    num_tabs = len(self.weapons)
                    per_w = max(80, panel_w // max(1, num_tabs))
                    for idx, w in enumerate(self.weapons):
                        tx = panel_x + idx * per_w
                        active = (self.shop_tab == 2 and self.weapon_tab_index == idx)
                        pygame.draw.rect(surface, (40, 46, 54) if active else (30, 34, 40), (tx, wt_y, per_w, tabs_h))
                        label = self.font.render(w.name, True, self.settings.fg_color)
                        lx = tx + per_w // 2 - label.get_width() // 2
                        ly = wt_y + (tabs_h - label.get_height()) // 2
                        surface.blit(label, (lx, ly))

                # Local alias for legacy usages in strings, prevents NameError/UnboundLocalError
                price_of = self._price_of

                if self.shop_tab == 0:
                    title = ""
                    pygame.draw.rect(surface, (30, 36, 42), (panel_x, panel_y, panel_w, panel_h))
                    pygame.draw.rect(surface, self.settings.accent_color, (panel_x-2, panel_y-2, panel_w+4, panel_h+4), width=2)
                    # Content
                    shop_lines = [
                        title,
                        f"$ {self.credits}",
                        f"+60 Reserve Ammo  - ${self._price_of('ammo')}  (bought: {self.shop_counts['ammo']})",
                        f"+5% Damage        - ${self._price_of('damage')}  (bought: {self.shop_counts['damage']})",
                        f"Heal +35 HP       - ${self._price_of('heal')}  (bought: {self.shop_counts['heal']})",
                        f"Buy Grenade x3    - ${self._price_of('grenade')}  (bought: {self.shop_counts['grenade']})",
                    ]
                elif self.shop_tab == 1:
                    title = ""
                    pygame.draw.rect(surface, (30, 36, 42), (panel_x, panel_y, panel_w, panel_h))
                    pygame.draw.rect(surface, self.settings.accent_color, (panel_x-2, panel_y-2, panel_w+4, panel_h+4), width=2)
                    # Show all weapons and grenades with buy status
                    def owned(label: str) -> bool:
                        l = label.lower()
                        return any((l in w.name.lower()) for w in self.weapons)
                    entries = [
                        ("Glock", 0, True),
                        ("Shotgun", self._price_of('shotgun'), owned('shotgun')),
                        ("AK-47", self._price_of('ak'), owned('ak-47') or owned('ak') or owned('rifle')),
                        ("MG (overheat)", self._price_of('mg'), owned('mg') or owned('minigun') or owned('lmg')),
                        ("Grenade x3", self._price_of('grenade'), False),
                    ]
                    shop_lines = [title, f"$ {self.credits}"]
                    for label, price, is_owned in entries:
                        if label == "Glock":
                            shop_lines.append(f"{label} - КУПЛЕНО")
                        else:
                            shop_lines.append(f"{label} - {'КУПЛЕНО' if is_owned else f'$'+str(price)}")
                elif self.shop_tab == 2 and len(self.weapons) > 0:
                    # Per-weapon info panel (read-only)
                    w = self.weapons[max(0, min(self.weapon_tab_index, len(self.weapons)-1))]
                    pygame.draw.rect(surface, (30, 36, 42), (panel_x, panel_y, panel_w, panel_h))
                    pygame.draw.rect(surface, self.settings.accent_color, (panel_x-2, panel_y-2, panel_w+4, panel_h+4), width=2)
                    info_lines = [
                        w.name,
                        f"Ammo: {w.ammo_in_mag}/{w.magazine_size}  |  Reserve: {w.ammo_reserve}",
                        f"Fire: {w.fire_mode} @ {w.fire_rate} rps",
                        f"Reload: {w.reload_time:.2f}s  |  Bullet: {int(w.muzzle_velocity)} px/s",
                    ]
                    y = panel_y + 14
                    for i, txt in enumerate(info_lines):
                        surf = (self.big_font if i == 0 else self.font).render(txt, True, self.settings.fg_color)
                        rect = surf.get_rect(center=(self.settings.window_width // 2, y))
                        surface.blit(surf, rect)
                        y += 36 if i == 0 else 28
                    shop_lines = []

                for i, txt in enumerate(shop_lines):
                    is_title = (i == 0)
                    is_money = (i == 1)
                    # tighter top spacing and line height
                    y = panel_y + 8 + i * 36
                    # Skip drawing empty title to remove header at the top
                    if is_title and not txt:
                        continue
                    surf = (self.big_font if is_title else self.font).render(txt, True, self.settings.fg_color)
                    rect = surf.get_rect(center=(self.settings.window_width // 2, y))
                    surface.blit(surf, rect)
                    # draw selection arrow for selectable items
                    if not is_title and not is_money:
                        idx = i - 2
                        if idx == self.shop_selected_index:
                            arrow = self.font.render(">", True, self.settings.accent_color)
                            surface.blit(arrow, (rect.left - 28, rect.top))
                # Bottom screen hint: show only how to switch tabs
                hint = self.font.render("Switch tabs: Tab/A/D or click tabs", True, self.settings.fg_color)
                hint_rect = hint.get_rect(center=(self.settings.window_width // 2, self.settings.window_height - 24))
                surface.blit(hint, hint_rect)
        # Admin overlay (independent) — styled like shop panel
        if self.admin_open or self.admin_code_mode:
            overlay = pygame.Surface((self.settings.window_width, self.settings.window_height), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 160))
            surface.blit(overlay, (0, 0))
            panel_w = min(560, self.settings.window_width - 80)
            panel_h = 260
            panel_x = (self.settings.window_width - panel_w) // 2
            panel_y = 60
            pygame.draw.rect(surface, (30, 36, 42), (panel_x, panel_y, panel_w, panel_h))
            pygame.draw.rect(surface, self.settings.accent_color, (panel_x-2, panel_y-2, panel_w+4, panel_h+4), width=2)
            if self.admin_code_mode and not self.admin_unlocked:
                code_text = self.big_font.render("Enter Admin Code (M to cancel)", True, self.settings.fg_color)
                code_rect = code_text.get_rect(center=(self.settings.window_width // 2, panel_y + 40))
                surface.blit(code_text, code_rect)
                dots = self.font.render("*" * len(self._admin_code_buf), True, self.settings.fg_color)
                dots_rect = dots.get_rect(center=(self.settings.window_width // 2, panel_y + 90))
                surface.blit(dots, dots_rect)
            elif self.admin_unlocked and self.admin_open:
                admin_lines = [
                    "ADMIN (M to close)",
                    f"God mode: {'ON' if self.god_mode else 'OFF'}",
                    f"Hardcore: {'ON' if self.settings.hardcore else 'OFF'}",
                    f"Debug: {'ON' if self.debug_mode else 'OFF'}",
                    "Skip wave",
                    "+$1000",
                ]
                for i, txt in enumerate(admin_lines):
                    is_title = (i == 0)
                    # add more top padding and a bit larger line height
                    y = panel_y + 32 + i * 40
                    surf = (self.big_font if is_title else self.font).render(txt, True, self.settings.fg_color)
                    rect = surf.get_rect(center=(self.settings.window_width // 2, y))
                    surface.blit(surf, rect)
                    if not is_title:
                        idx = i - 1
                        if idx == self.admin_selected_index:
                            arrow = self.font.render(">", True, self.settings.accent_color)
                            surface.blit(arrow, (rect.left - 28, rect.top))

    # -----------------------------
    # Systems
    # -----------------------------
    def _try_fire(self) -> None:
        # Cannot shoot while reloading or no ammo
        wpn = self._current_weapon()
        if wpn is None:
            return
        if wpn.is_reloading:
            return
        if wpn.overheated:
            return
        if wpn.ammo_in_mag <= 0:
            # Auto-start reload if possible
            self._start_reload()
            return
        wpn.ammo_in_mag -= 1
        wpn.time_since_last_shot = 0.0
        # Overheat accumulation
        if wpn.heat_max > 0.0:
            wpn.heat = min(wpn.heat_max, wpn.heat + wpn.heat_per_shot)
            if wpn.heat >= wpn.heat_max:
                wpn.overheated = True
        if wpn.fire_mode == "burst" and wpn.burst_remaining > 0:
            wpn.burst_remaining -= 1

        # Shoot towards mouse position
        mx, my = pygame.mouse.get_pos()
        # Get camera offset for proper world space calculation
        cox, coy = self._camera_offset()
        mx_world = mx - cox
        my_world = my - coy
        
        # Calculate bullet spawn position from weapon offset
        px = self.player.x + self.player.width / 2
        py = self.player.y + self.player.height / 2
        
        # Apply weapon offset for more realistic bullet spawn
        wox, woy = wpn.offset
        if not self.player.facing_right:
            wox = -wox
        bullet_spawn_x = px + wox
        bullet_spawn_y = py + woy
        
        # Calculate direction from bullet spawn point to mouse
        dx = mx_world - bullet_spawn_x
        dy = my_world - bullet_spawn_y
        length = max(1.0, (dx * dx + dy * dy) ** 0.5)
        speed = wpn.muzzle_velocity
        vx = dx / length * speed
        vy = dy / length * speed
        # Shot creation supports shotgun pellets and weapon spread
        dmg_per_bullet = 50  # Increased damage for better gameplay
        pellets = 1
        pellet_radius = 4
        if "shotgun" in wpn.name.lower():
            pellets = wpn.pellets_count if wpn.pellets_count > 1 else random.randint(8, 14)
            dmg_per_bullet = max(1, wpn.pellet_damage or 10)
            pellet_radius = 1  # smaller pellets
        angle_base = math.atan2(vy, vx)
        
        # Build pellet angle offsets (shotgun spread uses weapon's configured cone)
        angle_offsets: List[float] = []
        if pellets > 1:
            # One pellet goes straight; others distributed within +/- spread_deg (Gaussian, clamped)
            angle_offsets.append(0.0)
            base_spread_deg = max(0.0, (wpn.pellet_spread_deg or 0.0) + (wpn.current_spread or 0.0) * 0.2)
            for _ in range(pellets - 1):
                # Gaussian gives denser center, rare wide outliers; clamp to cone
                deg = random.gauss(0.0, base_spread_deg / 2.0)
                deg = max(-base_spread_deg, min(base_spread_deg, deg))
                angle_offsets.append(math.radians(deg))
        else:
            # Single bullet: apply weapon spread
            spread_rad = math.radians(wpn.current_spread)
            if spread_rad > 0:
                # Add random spread within the current spread value
                spread_offset = random.uniform(-spread_rad, spread_rad)
                angle_offsets.append(spread_offset)
            else:
                angle_offsets.append(0.0)
        
        # Update spread (increase on shot, will recover over time)
        if wpn.spread_increase_per_shot > 0:
            wpn.current_spread = min(wpn.current_spread + wpn.spread_increase_per_shot, 45.0)  # Max 45 degrees
        
        # Apply recoil
        if wpn.recoil_force > 0:
            # Vertical recoil (always upward) - reduced
            self.player.recoil_y += wpn.recoil_force * 0.5
            # Horizontal recoil (random left/right) - reduced
            horizontal_recoil = wpn.recoil_force * 0.15 * (1 if random.random() > 0.5 else -1)
            self.player.recoil_x += horizontal_recoil

        for offset in angle_offsets:
            angle = angle_base + offset
            # Vary pellet speeds slightly (±12%) for more natural spread and falloff
            speed_jitter = 1.0 + random.uniform(-0.12, 0.08)
            svx = math.cos(angle) * wpn.muzzle_velocity * speed_jitter
            svy = math.sin(angle) * wpn.muzzle_velocity * speed_jitter
            
            # Create bullet with realistic ballistics at weapon spawn point
            bullet = Bullet(
                x=bullet_spawn_x, y=bullet_spawn_y, vx=svx, vy=svy, 
                radius=pellet_radius, 
                is_enemy=False, 
                damage=int(dmg_per_bullet * self.damage_multiplier),
                mass=0.01,  # 10g bullet
                drag_coefficient=0.25,  # a bit more drag for pellets
                penetration_power=wpn.bullet_penetration,
                max_range=wpn.muzzle_velocity * 3.0,  # Increased range for gravity
                is_armor_piercing=wpn.armor_piercing
            )
            self.player_bullets.append(bullet)
        # Update facing by aim
        self.player.facing_right = mx_world >= px
        # Muzzle flash at weapon position
        self._spawn_muzzle_flash(bullet_spawn_x, bullet_spawn_y, vx, vy)
        # Sound
        self._play_shoot_sound()

    def _update_player_bullets(self, dt: float) -> None:
        alive: List[Bullet] = []
        for b in self.player_bullets:
            # Realistic ballistics: air resistance and gravity
            speed = math.sqrt(b.vx * b.vx + b.vy * b.vy)
            if speed > 0:
                # Greatly reduced air resistance (near-zero slowdown)
                drag_force = b.drag_coefficient * speed * speed * 0.002
                drag_x = -(b.vx / speed) * drag_force * dt
                drag_y = -(b.vy / speed) * drag_force * dt
                
                # Apply air resistance
                b.vx += drag_x
                b.vy += drag_y
                
                # Greatly reduced gravity influence on bullets
                b.vy += self.gravity * 0.02 * dt
                
                # Track distance traveled
                distance = speed * dt
                b.distance_traveled += distance
                
                # Remove bullet if it traveled too far or lost too much velocity
                if b.distance_traveled > b.max_range or speed < 30.0:  # Lower minimum speed for gravity
                    continue
            
            b.x += b.vx * dt
            b.y += b.vy * dt
            self._spawn_bullet_trail(b.x, b.y, is_enemy=False)
            if b.x < -20 or b.x > self.settings.window_width + 20 or b.y < -20 or b.y > self.settings.window_height + 20:
                continue

            hit_something = False

            # Enemy hit detection
            hit_index = -1
            for i, e in enumerate(self.enemies):
                if b.rect().colliderect(e.rect()):
                    hit_index = i
                    break
            if hit_index >= 0:
                # Realistic damage calculation with armor penetration
                base_damage = b.damage
                enemy = self.enemies[hit_index]

                if hasattr(enemy, 'armor') and enemy.armor > 0:
                    if b.is_armor_piercing:
                        effective_armor = enemy.armor * 0.3
                    else:
                        effective_armor = enemy.armor
                    damage_reduction = effective_armor * 0.5
                    final_damage = max(1, int(base_damage * (1.0 - damage_reduction)))
                else:
                    final_damage = base_damage

                enemy.health -= final_damage
                enemy.flash_timer = 0.12
                # Trigger brief evade on hit
                try:
                    enemy.evade_timer = 0.6
                    enemy.got_hit_timer = 2.0
                except Exception:
                    pass
                self._spawn_impact(b.x, b.y)
                self._bump_shake(0.08, 3.0)
                if self.enemies[hit_index].health <= 0:
                    e = self.enemies.pop(hit_index)
                    self._spawn_death_burst(e.x + e.width / 2, e.y + e.height / 2)
                    self._play_death_sound()
                    self._maybe_drop_ammo(e.x + e.width / 2, e.y + e.height / 2)
                    self.kills_in_wave += 1
                    self.credits += int(5 * self.money_multiplier)
                    if self.kills_in_wave >= self.wave_target:
                        self._on_wave_complete()
                hit_something = True

            # Boss hit detection (only if not already hit an enemy)
            if not hit_something:
                boss_hit_index = -1
                for i, boss in enumerate(self.bosses):
                    if b.rect().colliderect(boss.rect()):
                        boss_hit_index = i
                        break
                if boss_hit_index >= 0:
                    boss = self.bosses[boss_hit_index]
                    boss.flash_timer = 0.12
                    boss.health -= max(1, b.damage)
                    self._spawn_impact(b.x, b.y, color=(255, 180, 100))
                    self._bump_shake(0.08, 3.2)
                    if boss.health <= 0:
                        bx = boss.x + boss.width / 2
                        by = boss.y + boss.height / 2
                        self._spawn_death_burst(bx, by)
                        self._play_death_sound()
                        self.bosses.pop(boss_hit_index)
                        self.credits += 50
                    hit_something = True

            if not hit_something:
                alive.append(b)
        self.player_bullets = alive

    def _spawn_enemies(self, dt: float) -> None:
        self.enemy_spawn_timer += dt
        if self.enemy_spawn_timer >= self._current_spawn_interval():
            self.enemy_spawn_timer = 0.0
            # Spawn at random side with ground alignment
            side_right = True if (pygame.time.get_ticks() // 1000) % 2 == 0 else False
            x = self.settings.window_width - 60 if side_right else 60
            y = self.ground_y - 36
            # Scale enemy HP slightly with wave
            base = Enemy(float(x), float(y))
            # Per-wave multiplicative HP growth: gentler curve
            waves_completed = max(0, self.current_wave - 1)
            per_wave = 1.28 if self.settings.hardcore else 1.10
            hp_mul = per_wave ** waves_completed
            base.max_health = max(1, int(base.max_health * hp_mul))
            base.health = base.max_health
            # Slight speed increase with wave
            spd_mul = 1.0 + 0.03 * (self.current_wave - 1)
            if self.settings.hardcore:
                spd_mul *= 1.05
            base.speed = base.speed * spd_mul
            # assign simple patrol range around spawn
            # patrol entire map
            base.patrol_min_x = 10.0
            base.patrol_max_x = float(self.settings.window_width - 38)
            base.move_dir = 1 if random.random() > 0.5 else -1
            self.enemies.append(base)
            self._play_spawn_sound()
            # Minievent: chance to spawn a shotgun miniboss with 4 adds
            chance = 0.15 if self.settings.hardcore else 0.05
            import random as _r
            if _r.random() < chance:
                self._spawn_miniboss_event()

    # Locations helpers
    def _set_location(self, idx: int) -> None:
        idx = max(0, min(idx, len(self.locations) - 1))
        self.location_index = idx
        loc = self.locations[self.location_index]
        self.ground_y = self.settings.window_height - int(loc["ground"])
        # clear current enemies and bullets on switch for simplicity
        self.enemies.clear()
        self.enemy_bullets.clear()
        self.player_bullets.clear()
        # place player on new ground level
        self.player.y = self.ground_y - self.player.height
        self.player.velocity_y = 0.0
        self.player.on_ground = True
        # reset spawn timer to feel immediate change
        self.enemy_spawn_timer = 0.0

    def _current_location_name(self) -> str:
        return self.locations[self.location_index]["name"]

    def _current_bg_color(self) -> Tuple[int, int, int]:
        return self.locations[self.location_index]["bg"]  # type: ignore[return-value]

    def _current_spawn_interval(self) -> float:
        base = float(self.locations[self.location_index]["spawn"])
        # Faster spawns with wave; tuned to be beatable without overwhelming the player
        factor = max(0.45 if self.settings.hardcore else 0.55, 1.0 - 0.08 * (self.current_wave - 1))
        hardcore_mul = 0.9 if self.settings.hardcore else 1.0
        return base * factor * hardcore_mul

    def _load_sprite_images(self) -> None:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # game/scenes -> game
        assets_char = os.path.join(base, "assets", "characters")
        # Player
        p_candidates = [
            os.path.join(assets_char, "player.png"),
            os.path.join(assets_char, "hero.png"),
        ]
        self.player_image = None
        for p in p_candidates:
            if os.path.isfile(p):
                try:
                    img = pygame.image.load(p).convert_alpha()
                    img = pygame.transform.smoothscale(img, (self.player.width, self.player.height))
                    self.player_image = img
                    break
                except Exception:
                    pass
        # Enemy
        e_candidates = [
            os.path.join(assets_char, "enemy.png"),
            os.path.join(assets_char, "soldier.png"),
        ]
        self.enemy_image = None
        for p in e_candidates:
            if os.path.isfile(p):
                try:
                    img = pygame.image.load(p).convert_alpha()
                    img = pygame.transform.smoothscale(img, (28, 36))
                    self.enemy_image = img
                    break
                except Exception:
                    pass

    def _draw_gradient_background(self, surface: pygame.Surface) -> None:
        top = self._current_bg_color()
        # Even brighter background
        bottom = (
            min(255, int(top[0] + 36)),
            min(255, int(top[1] + 36)),
            min(255, int(top[2] + 36)),
        )
        h = self.settings.window_height
        for y in range(h):
            t = y / max(1, h - 1)
            c = (
                int(top[0] * (1 - t) + bottom[0] * t),
                int(top[1] * (1 - t) + bottom[1] * t),
                int(top[2] * (1 - t) + bottom[2] * t),
            )
            pygame.draw.line(surface, c, (0, y), (self.settings.window_width, y))

    def _start_wave(self, wave: int) -> None:
        self.current_wave = wave
        # Smoother progression: start at 10, +6 enemies per wave
        self.wave_target = 10 + 6 * (wave - 1)
        self.kills_in_wave = 0
        self.wave_banner_timer = 2.0
        # Increase money multiplier per new wave
        if wave <= 1:
            self.money_multiplier = 1.0
        else:
            if self.settings.hardcore:
                growth = random.uniform(0.50, 0.75)
            else:
                growth = random.uniform(0.10, 0.25)
            self.money_multiplier *= (1.0 + growth)

    def _on_wave_complete(self) -> None:
        # Advance location and wave
        next_loc = (self.location_index + 1) % len(self.locations)
        self._set_location(next_loc)
        self._start_wave(self.current_wave + 1)
        # Spawn boss: every wave on hardcore; otherwise every 5-й
        if self.settings.hardcore or (self.current_wave % 6) == 0:
            self._spawn_boss()

    def _update_enemies(self, dt: float) -> None:
        px_center = self.player.x + self.player.width / 2
        py_center = self.player.y + self.player.height / 2
        for e in self.enemies:
            if e.flash_timer > 0.0:
                e.flash_timer -= dt
            # Decide state based on distance and timers
            dxp = px_center - (e.x + e.width / 2)
            dyp = py_center - (e.y + e.height / 2)
            dist = max(1.0, (dxp * dxp + dyp * dyp) ** 0.5)
            if e.evade_timer > 0.0:
                e.evade_timer -= dt
                e.state = "evade"
            elif dist <= e.vision_range or e.got_hit_timer > 0.0:
                e.state = "chase"
            else:
                e.state = "patrol"

            # Movement per state
            if e.state == "patrol":
                e.x += e.move_dir * e.speed * 0.6 * dt
                if e.x < e.patrol_min_x:
                    e.x = e.patrol_min_x
                    e.move_dir = 1
                if e.x + e.width > e.patrol_max_x:
                    e.x = e.patrol_max_x - e.width
                    e.move_dir = -1
            elif e.state == "chase":
                if e.x + e.width / 2 < px_center:
                    e.x += e.speed * dt
                elif e.x + e.width / 2 > px_center:
                    e.x -= e.speed * dt
            elif e.state == "evade":
                # move away from player briefly
                if e.x + e.width / 2 < px_center:
                    e.x -= e.speed * 1.2 * dt
                else:
                    e.x += e.speed * 1.2 * dt

            # Predictive shooting
            e.time_since_shot += dt
            if e.state == "chase" and e.time_since_shot >= e.shoot_cooldown:
                e.time_since_shot = 0.0
                # aim with simple prediction
                target_x = px_center
                target_y = py_center
                # Estimate player velocity from sway/recoil as proxy (fallback 0)
                pvx = 0.0
                pvy = 0.0
                # lead time based on bullet speed and distance
                bullet_speed = 380.0
                lead_t = min(0.8, dist / max(1.0, bullet_speed))
                tx = target_x + pvx * lead_t
                ty = target_y + pvy * lead_t
                dx = tx - (e.x + e.width / 2)
                dy = ty - (e.y + e.height / 2)
                length = max(1.0, (dx * dx + dy * dy) ** 0.5)
                vx = dx / length * bullet_speed
                vy = dy / length * bullet_speed
                # Slightly reduced damage to be survivable
                self.enemy_bullets.append(Bullet(x=e.x + e.width / 2, y=e.y + e.height / 2, vx=vx, vy=vy, radius=5, is_enemy=True, damage=8))

    def _spawn_boss(self) -> None:
        x = self.settings.window_width // 2 - 22
        y = self.ground_y - 56
        boss = Boss(float(x), float(y))
        # scale with wave and hardcore
        boss.max_health = int(boss.max_health * (1.0 + 0.15 * (self.current_wave // 5)))
        if self.settings.hardcore:
            boss.max_health = int(boss.max_health * 1.25)
        boss.health = boss.max_health
        self.bosses.append(boss)

    def _spawn_miniboss_event(self) -> None:
        # spawn 1 miniboss with MG and 4 enemies around
        x = self.settings.window_width // 2 - 22
        y = self.ground_y - 56
        miniboss = Boss(float(x), float(y))
        miniboss.is_miniboss = True
        miniboss.max_health = 220 if not self.settings.hardcore else 350
        miniboss.health = miniboss.max_health
        miniboss.speed *= 1.05
        
        # Give miniboss an MG weapon
        miniboss.weapon = self._create_boss_mg_weapon()
        
        self.bosses.append(miniboss)
        # 4 adds
        offsets = [-140, -60, 60, 140]
        for off in offsets:
            ex = max(20, min(self.settings.window_width - 20, int(x + off)))
            ey = self.ground_y - 36
            add = Enemy(float(ex), float(ey))
            self.enemies.append(add)

    def _update_bosses(self, dt: float) -> None:
        px_center = self.player.x + self.player.width / 2
        py_center = self.player.y + self.player.height / 2
        alive: List[Boss] = []
        for b in self.bosses:
            if b.flash_timer > 0.0:
                b.flash_timer -= dt
            # Chase slowly horizontally
            if b.x + b.width / 2 < px_center:
                b.x += b.speed * dt
            elif b.x + b.width / 2 > px_center:
                b.x -= b.speed * dt
            
            # Minibosses use MG, regular bosses use grenades
            if b.is_miniboss and b.weapon is not None:
                # Cool down weapon heat
                if b.weapon.heat > 0:
                    b.weapon.heat -= b.weapon.heat_cool_rate * dt
                    if b.weapon.heat <= 0:
                        b.weapon.heat = 0
                        b.weapon.overheated = False
                
                # Recover weapon spread
                if b.weapon.spread_recovery_rate > 0.0:
                    b.weapon.current_spread = max(0.0, b.weapon.current_spread - b.weapon.spread_recovery_rate * dt)
                
                # Miniboss shooting with MG (only if not overheated)
                if not b.weapon.overheated:
                    b.time_since_shot += dt
                    if b.time_since_shot >= b.shoot_cooldown:
                        b.time_since_shot = 0.0
                        self._boss_shoot_mg(b, px_center, py_center)
            else:
                # Regular boss throwing grenades
                b.time_since_throw += dt
                if b.time_since_throw >= b.throw_cooldown:
                    b.time_since_throw = 0.0
                    self._boss_throw_grenade(b, px_center, py_center)
            alive.append(b)
        self.bosses = alive

    def _boss_shoot_mg(self, boss: Boss, tx: float, ty: float) -> None:
        """Miniboss shoots MG bullets at player"""
        if boss.weapon is None:
            return
            
        # Calculate direction to player
        dx = tx - (boss.x + boss.width / 2)
        dy = ty - (boss.y + boss.height / 2)
        length = max(1.0, (dx * dx + dy * dy) ** 0.5)
        
        # Normalize direction
        vx = dx / length * boss.weapon.bullet_speed
        vy = dy / length * boss.weapon.bullet_speed
        
        # Add weapon spread for more interesting gameplay
        import random
        import math
        spread_rad = math.radians(boss.weapon.current_spread)
        if spread_rad > 0:
            spread_offset = random.uniform(-spread_rad, spread_rad)
            angle = math.atan2(vy, vx) + spread_offset
        else:
            angle = math.atan2(vy, vx)
        vx = math.cos(angle) * boss.weapon.bullet_speed
        vy = math.sin(angle) * boss.weapon.bullet_speed
        
        # Update boss weapon spread
        if boss.weapon.spread_increase_per_shot > 0:
            boss.weapon.current_spread = min(boss.weapon.current_spread + boss.weapon.spread_increase_per_shot, 45.0)
        
        # Create bullet from boss center
        bullet_x = boss.x + boss.width / 2
        bullet_y = boss.y + boss.height / 2
        self.enemy_bullets.append(Bullet(
            x=bullet_x, y=bullet_y, vx=vx, vy=vy, 
            radius=3, is_enemy=True, damage=15,
            mass=0.01, drag_coefficient=0.2, 
            max_range=boss.weapon.muzzle_velocity * 3.0
        ))
        
        # Update weapon heat
        boss.weapon.heat += boss.weapon.heat_per_shot
        if boss.weapon.heat >= boss.weapon.heat_max:
            boss.weapon.overheated = True
            boss.weapon.heat = boss.weapon.heat_max

    def _boss_throw_grenade(self, boss: Boss, tx: float, ty: float) -> None:
        dx = tx - (boss.x + boss.width / 2)
        dy = ty - (boss.y + boss.height / 2)
        length = max(1.0, (dx * dx + dy * dy) ** 0.5)
        speed = 260.0
        vx = dx / length * speed
        vy = dy / length * speed - 120.0
        self.grenades.append(Grenade(boss.x + boss.width / 2, boss.y + boss.height / 2, vx, vy))

    def _update_grenades(self, dt: float) -> None:
        alive: List[Grenade] = []
        for g in self.grenades:
            if g.exploded:
                continue
            g.fuse -= dt
            g.vy += self.gravity * 0.6 * dt
            g.x += g.vx * dt
            g.y += g.vy * dt
            # Bounce on ground
            if g.y + g.radius > self.ground_y:
                g.y = self.ground_y - g.radius
                g.vy *= -0.35
                g.vx *= 0.7
            if g.fuse <= 0.0:
                g.exploded = True
                self._explode_grenade(g)
                continue
            alive.append(g)
        self.grenades = alive

    def _explode_grenade(self, g: Grenade) -> None:
        # Explosion particles (primary damaging wave)
        for i in range(28):
            self.particles.append(Particle(
                x=g.x,
                y=g.y,
                vx=(i - 14) * 36.0,
                vy=(14 - i) * 32.0,
                life=0.45,
                color=(241, 196, 15),
                radius=3,
                gravity=520.0,
            ))
        # Primary ring (aligns with damage)
        self.explosions.append(ExplosionFX(x=g.x, y=g.y, radius=12.0, max_radius=160.0, life=160.0, start_delay=0.0))
        # Secondary visual-only ring after short delay
        self.explosions.append(ExplosionFX(x=g.x, y=g.y, radius=6.0, max_radius=220.0, life=220.0, start_delay=200.0))
        self._bump_shake(0.14, 7.0)
        # Damage check: only hurt player for enemy grenades, and enemies for friendly grenades
        if g.is_friendly:
            # damage nearby enemies and bosses
            for e in self.enemies:
                if abs((e.x + e.width / 2) - g.x) <= 80 and abs((e.y + e.height / 2) - g.y) <= 80:
                    e.health -= 60
            for b in self.bosses:
                if abs((b.x + b.width / 2) - g.x) <= 80 and abs((b.y + b.height / 2) - g.y) <= 80:
                    b.health -= 60
        else:
            # enemy grenade hurts player
            prect = self.player.rect()
            dist_x = abs((prect.centerx) - g.x)
            dist_y = abs((prect.centery) - g.y)
            if dist_x <= 80 and dist_y <= 80 and not self.god_mode:
                if self.settings.hardcore:
                    self.player.health = 0
                    self.is_game_over = True
                else:
                    self.player.health -= 40
                    if self.player.health <= 0:
                        self.player.health = 0
                        self.is_game_over = True

    def _update_enemy_bullets(self, dt: float) -> None:
        alive: List[Bullet] = []
        prect = self.player.rect()
        for b in self.enemy_bullets:
            # Apply realistic ballistics to enemy bullets too
            speed = math.sqrt(b.vx * b.vx + b.vy * b.vy)
            if speed > 0:
                # Greatly reduced air resistance (near-zero slowdown)
                drag_force = b.drag_coefficient * speed * speed * 0.002
                drag_x = -(b.vx / speed) * drag_force * dt
                drag_y = -(b.vy / speed) * drag_force * dt
                
                # Apply air resistance
                b.vx += drag_x
                b.vy += drag_y
                
                # Greatly reduced gravity influence
                b.vy += self.gravity * 0.02 * dt
                
                # Remove if too slow
                if speed < 30.0:
                    continue
            
            b.x += b.vx * dt
            b.y += b.vy * dt
            self._spawn_bullet_trail(b.x, b.y, is_enemy=True)
            if b.rect().colliderect(prect) and not self.god_mode:
                dmg = 10
                if self.settings.hardcore:
                    dmg = int(dmg * 1.6)
                self.player.health -= dmg
                self._spawn_impact(b.x, b.y, color=(231, 76, 60))
                self._bump_shake(0.1, 5.0)
                if self.player.health <= 0:
                    self.player.health = 0
                    self.is_game_over = True
                else:
                    self.player.flash_timer = 0.12
                continue
            if b.x < -30 or b.x > self.settings.window_width + 30 or b.y < -30 or b.y > self.settings.window_height + 30:
                continue
            alive.append(b)
        self.enemy_bullets = alive

    def _start_reload(self) -> None:
        wpn = self._current_weapon()
        if wpn is None:
            return
        if wpn.is_reloading:
            return
        if wpn.ammo_in_mag >= wpn.magazine_size:
            return
        if wpn.ammo_reserve <= 0:
            return
        wpn.is_reloading = True
        wpn.reload_timer = 0.0
        self._play_reload_sound()

    def _finish_reload(self) -> None:
        wpn = self._current_weapon()
        if wpn is None:
            return
        wpn.is_reloading = False
        need = wpn.magazine_size - wpn.ammo_in_mag
        take = min(need, wpn.ammo_reserve)
        wpn.ammo_in_mag += take
        wpn.ammo_reserve -= take

    def _load_weapons_from_assets(self) -> None:
        # Start only with basic Glock pistol; other guns must be purchased
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # game/scenes -> game
        assets_dir = os.path.join(base, "assets", "weapons")
        img = None
        if os.path.isdir(assets_dir):
            # Look for glock image
            for f in os.listdir(assets_dir):
                fname = f.lower()
                if "glock" in fname and fname.endswith((".png", ".jpg", ".jpeg")):
                    try:
                        im = pygame.image.load(os.path.join(assets_dir, f)).convert_alpha()
                        scale_w = int(self.player.width * 1.5)
                        scale_h = int(self.player.height * 0.5)
                        img = pygame.transform.smoothscale(im, (max(8, scale_w), max(6, scale_h)))
                        break
                    except Exception:
                        img = None
        pistol = Weapon(name="Glock", image=img, fire_mode="single", fire_rate=8.0)  # Faster fire rate
        # Initialize all parameters
        pistol.spread_deg = 1.0  # Base spread
        pistol.spread_increase_per_shot = 0.5  # Small increase per shot
        pistol.spread_recovery_rate = 8.0  # Fast recovery
        pistol.current_spread = 0.0  # Start with no spread
        pistol.recoil_force = 1.0  # Light recoil
        pistol.recoil_recovery_rate = 20.0  # Fast recovery
        pistol.weight = 0.6  # Light weapon
        pistol.barrel_length = 0.1  # Short barrel
        pistol.bullet_penetration = 0.8  # Moderate penetration
        pistol.armor_piercing = False
        pistol.muzzle_velocity = 380.0  # ~9x19mm typical
        pistol.bullet_speed = 380.0
        self.weapons = [pistol]
        self.weapon_index = 0
        self._reset_firing_state()

    def _current_weapon(self) -> Weapon | None:
        if not self.weapons:
            return None
        return self.weapons[self.weapon_index]

    def _select_weapon_index(self, idx: int) -> None:
        if not self.weapons:
            return
        self.weapon_index = max(0, min(idx, len(self.weapons) - 1))

    def _next_weapon(self) -> None:
        if not self.weapons:
            return
        self.weapon_index = (self.weapon_index + 1) % len(self.weapons)
        self._reset_firing_state()

    def _prev_weapon(self) -> None:
        if not self.weapons:
            return
        self.weapon_index = (self.weapon_index - 1) % len(self.weapons)
        self._reset_firing_state()

    def _cycle_fire_mode(self) -> None:
        wpn = self._current_weapon()
        if wpn is None:
            return
        order = ["single", "burst", "auto"]
        try:
            i = order.index(wpn.fire_mode)
        except ValueError:
            i = 0
        wpn.fire_mode = order[(i + 1) % len(order)]
        self._reset_firing_state()

    def _reset_firing_state(self) -> None:
        wpn = self._current_weapon()
        if wpn is None:
            return
        wpn.is_firing = False
        wpn.burst_remaining = 0
        wpn.time_since_last_shot = 0.0

    # -----------------------------
    # VFX helpers
    # -----------------------------
    def _spawn_muzzle_flash(self, px: float, py: float, vx: float, vy: float) -> None:
        # small bright particles near muzzle
        for i in range(6):
            self.particles.append(Particle(
                x=px,
                y=py,
                vx=vx * 0.02 + (i - 3) * 20.0,
                vy=vy * 0.02 + (i - 3) * 10.0,
                life=0.12,
                color=(255, 244, 214),
                radius=2,
                gravity=0.0,
            ))

    def _spawn_run_dust(self, x: float, y: float) -> None:
        base = (120, 110, 100)
        for i in range(4):
            self.particles.append(Particle(
                x=x + (i - 1.5) * 2.0,
                y=y,
                vx=(i - 1.5) * 20.0,
                vy=-40.0 - i * 10.0,
                life=0.25,
                color=base,
                radius=2,
                gravity=350.0,
            ))

    def _spawn_land_dust(self, x: float, y: float) -> None:
        base = (140, 130, 120)
        for i in range(10):
            self.particles.append(Particle(
                x=x,
                y=y,
                vx=(i - 5) * 30.0,
                vy=-120.0 + (i - 5) * 5.0,
                life=0.35,
                color=base,
                radius=3,
                gravity=500.0,
            ))

    def _spawn_bullet_trail(self, x: float, y: float, is_enemy: bool) -> None:
        color = (241, 196, 15) if is_enemy else (52, 152, 219)
        self.particles.append(Particle(
            x=x,
            y=y,
            vx=0.0,
            vy=0.0,
            life=0.12,
            color=color,
            radius=1,
            gravity=0.0,
        ))

    def _spawn_impact(self, x: float, y: float, color: Tuple[int, int, int] = (200, 220, 255)) -> None:
        for i in range(10):
            self.particles.append(Particle(
                x=x,
                y=y,
                vx=(i - 5) * 40.0,
                vy=(5 - i) * 30.0,
                life=0.25,
                color=color,
                radius=2,
                gravity=300.0,
            ))

    def _spawn_death_burst(self, x: float, y: float) -> None:
        # Enhanced death effect: multi-color burst + fading smoke
        for i in range(24):
            self.particles.append(Particle(
                x=x,
                y=y,
                vx=(i - 12) * 32.0,
                vy=(12 - i) * 26.0,
                life=0.5,
                color=(231, 76, 60),
                radius=3,
                gravity=480.0,
            ))
        # smoke ring
        for i in range(18):
            self.particles.append(Particle(
                x=x,
                y=y,
                vx=(i - 9) * 18.0,
                vy=(9 - i) * 16.0,
                life=0.6,
                color=(90, 90, 90),
                radius=2,
                gravity=200.0,
            ))

    def _update_particles(self, dt: float) -> None:
        alive: List[Particle] = []
        for p in self.particles:
            p.life -= dt
            if p.life <= 0:
                continue
            p.vy += p.gravity * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.radius = max(1, int(p.radius * (0.98)))
            alive.append(p)
        self.particles = alive
        if self.player.flash_timer > 0.0:
            self.player.flash_timer -= dt
        # Explosions rings expand and fade (support start delay for secondary visual wave)
        ex_alive: List[ExplosionFX] = []
        for ex in self.explosions:
            if ex.start_delay > 0.0:
                ex.start_delay -= 1000.0 * dt
            else:
                ex.radius += 220.0 * dt
                ex.life -= 220.0 * dt
            if ex.life > 0:
                ex_alive.append(ex)
        self.explosions = ex_alive

    def _update_drops(self, dt: float) -> None:
        alive: List[AmmoDrop] = []
        prect = self.player.rect()
        for d in self.ammo_drops:
            d.life -= dt
            if d.life <= 0:
                continue
            d.vy += d.gravity * dt
            d.y += d.vy * dt
            # clamp to ground
            if d.y + d.radius > self.ground_y:
                d.y = self.ground_y - d.radius
                d.vy = 0.0
            # pickup
            if d.rect().colliderect(prect):
                self._pickup_ammo(d.amount)
                continue
            alive.append(d)
        self.ammo_drops = alive

    def _maybe_drop_ammo(self, x: float, y: float) -> None:
        # higher drop chance in hardcore
        import random
        chance = 0.28 if self.settings.hardcore else 0.24
        if random.random() <= chance:
            amt = 14 if not self.settings.hardcore else 20
            self.ammo_drops.append(AmmoDrop(x=x, y=y, amount=amt))

    def _pickup_ammo(self, amount: int) -> None:
        wpn = self._current_weapon()
        if wpn is None:
            return
        wpn.ammo_reserve += amount
        # small reward credits from pickup
        self.credits += 2

    def _buy_item(self, slot: int) -> None:
        # 1) +50 reserve ammo (price grows)
        # 2) +10% damage      (price grows)
        # 3) Heal +25 HP      (price grows)
        # 4) Shotgun          (price grows)
        # 5) AK-47            (price grows)
        # 6) Grenade x3       (price grows)
        if slot == 1:
            price = int(self.shop_base_prices["ammo"] * (self.shop_price_growth ** self.shop_counts["ammo"]))
            if self.credits < price:
                self._play_switch_sound()
                return
            self.credits -= price
            self.shop_counts["ammo"] += 1
            wpn = self._current_weapon()
            if wpn is not None:
                wpn.ammo_reserve += 60
        elif slot == 2:
            price = int(self.shop_base_prices["damage"] * (self.shop_price_growth ** self.shop_counts["damage"]))
            if self.credits < price:
                self._play_switch_sound()
                return
            self.credits -= price
            self.shop_counts["damage"] += 1
            # Increase damage by +5% per upgrade
            self.damage_multiplier = min(3.0, self.damage_multiplier + 0.05)
        elif slot == 3:
            price = int(self.shop_base_prices["heal"] * (self.shop_price_growth ** self.shop_counts["heal"]))
            if self.credits < price:
                self._play_switch_sound()
                return
            self.credits -= price
            self.shop_counts["heal"] += 1
            self.player.health = min(100, self.player.health + 35)
        elif slot == 4:
            price = int(self.shop_base_prices["shotgun"] * (self.shop_price_growth ** self.shop_counts["shotgun"]))
            if self.credits < price:
                self._play_switch_sound()
                return
            # Add shotgun if not owned
            name = "shotgun"
            if not any(w.name.lower().find("shotgun") >= 0 for w in self.weapons):
                self.credits -= price
                self.shop_counts["shotgun"] += 1
                self._add_weapon_by_name(name)
            else:
                self._play_switch_sound()
        elif slot == 5:
            price = int(self.shop_base_prices["ak"] * (self.shop_price_growth ** self.shop_counts["ak"]))
            if self.credits < price:
                self._play_switch_sound()
                return
            # Add AK (rifle) if not owned
            name = "ak"
            if not any(("ak-47" in w.name.lower()) or ("ak" in w.name.lower()) or ("rifle" in w.name.lower()) for w in self.weapons):
                self.credits -= price
                self.shop_counts["ak"] += 1
                self._add_weapon_by_name(name)
            else:
                self._play_switch_sound()
        elif slot == 6:
            price = int(self.shop_base_prices["grenade"] * (self.shop_price_growth ** self.shop_counts["grenade"]))
            if self.credits < price:
                self._play_switch_sound()
                return
            self.credits -= price
            self.shop_counts["grenade"] += 1
            self.grenade_count += 3
        elif slot == 7:
            # Buy MG (overheat) if not owned
            if any(("mg" in w.name.lower()) or ("minigun" in w.name.lower()) or ("lmg" in w.name.lower()) for w in self.weapons):
                self._play_switch_sound()
                return
            price = int(self.shop_base_prices["mg"] * (self.shop_price_growth ** self.shop_counts["mg"]))
            if self.credits < price:
                self._play_switch_sound()
                return
            self.credits -= price
            self.shop_counts["mg"] += 1
            self._add_weapon_by_name("mg")

    def _activate_admin_option(self, idx: int) -> None:
        # 0..3 mapped to: God, Hardcore, Skip wave, +$1000
        if idx == 0:
            self.god_mode = not self.god_mode
        elif idx == 1:
            self.manager.game.settings.hardcore = not self.manager.game.settings.hardcore
        elif idx == 2:
            # Toggle debug overlay
            self.debug_mode = not self.debug_mode
        elif idx == 3:
            self.kills_in_wave = self.wave_target
            self._on_wave_complete()
        elif idx == 4:
            self.credits += 1000

    def _add_weapon_by_name(self, key: str) -> None:
        # Try to find an asset image matching key; fallback to None
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        assets_dir = os.path.join(base, "assets", "weapons")
        img = None
        if os.path.isdir(assets_dir):
            for f in os.listdir(assets_dir):
                fname = f.lower()
                # Handle special cases for weapon names
                if key == "ak" and ("ak" in fname or "rifle" in fname) and fname.endswith((".png", ".jpg", ".jpeg")):
                    try:
                        im = pygame.image.load(os.path.join(assets_dir, f)).convert_alpha()
                        scale_w = int(self.player.width * 1.5)
                        scale_h = int(self.player.height * 0.5)
                        img = pygame.transform.smoothscale(im, (max(8, scale_w), max(6, scale_h)))
                        break
                    except Exception:
                        img = None
                elif key in fname and fname.endswith((".png", ".jpg", ".jpeg")):
                    try:
                        im = pygame.image.load(os.path.join(assets_dir, f)).convert_alpha()
                        scale_w = int(self.player.width * 1.5)
                        scale_h = int(self.player.height * 0.5)
                        img = pygame.transform.smoothscale(im, (max(8, scale_w), max(6, scale_h)))
                        break
                    except Exception:
                        img = None
        name = "Shotgun" if key == "shotgun" else ("AK-47" if key == "ak" else key.capitalize())
        w = Weapon(name=name, image=img)
        lname = name.lower()
        
        # Initialize all weapon parameters with defaults
        w.spread_deg = 0.0
        w.spread_increase_per_shot = 0.0
        w.spread_recovery_rate = 0.0
        w.current_spread = 0.0
        w.recoil_force = 0.0
        w.recoil_recovery_rate = 0.0
        w.weight = 1.0
        w.barrel_length = 0.3
        w.bullet_penetration = 1.0
        w.armor_piercing = False
        w.muzzle_velocity = 500.0
        if "shotgun" in lname:
            w.magazine_size = 6
            w.ammo_in_mag = 6
            w.ammo_reserve = 36
            w.reload_time = 1.6
            w.bullet_speed = 400.0
            w.fire_mode = "single"
            w.fire_rate = 3.0  # Faster shotgun fire rate
            # shotgun config
            w.pellets_count = 9
            w.pellet_spread_deg = 6.0
            w.pellet_damage = 13  # slightly lower per pellet; more pellets
            w.shell_reload_time = 0.45
            # Shotgun spread (already has pellet spread, but add weapon spread too)
            w.spread_deg = 1.2  # Base weapon sway spread
            w.spread_increase_per_shot = 0.6  # Slower bloom
            w.spread_recovery_rate = 6.0  # Faster recovery
            # Realistic shotgun parameters
            w.recoil_force = 4.0  # High recoil (reduced)
            w.recoil_recovery_rate = 12.0  # Moderate recovery
            w.weight = 3.2  # Heavy weapon
            w.barrel_length = 0.5  # Long barrel
            w.bullet_penetration = 0.3  # Low penetration (pellets)
            w.armor_piercing = False
            w.muzzle_velocity = 400.0  # Shotgun velocity
        elif ("rifle" in lname) or ("ak" in lname):
            w.magazine_size = 30
            w.ammo_in_mag = 30
            w.ammo_reserve = 150
            w.reload_time = 1.3
            w.bullet_speed = 715.0
            w.fire_mode = "auto"
            w.fire_rate = 12.0  # Faster AK-47 fire rate
            # AK-47 spread
            w.spread_deg = 1.5  # Base spread
            w.spread_increase_per_shot = 0.8  # Moderate increase per shot
            w.spread_recovery_rate = 6.0  # Good recovery
            # Realistic AK-47 parameters
            w.recoil_force = 2.0  # Moderate recoil (reduced)
            w.recoil_recovery_rate = 15.0  # Good recovery
            w.weight = 3.5  # Heavy weapon
            w.barrel_length = 0.4  # Long barrel
            w.bullet_penetration = 1.2  # High penetration
            w.armor_piercing = True  # Can penetrate armor
            w.muzzle_velocity = 715.0  # High velocity
        elif ("mg" in lname) or ("minigun" in lname) or ("lmg" in lname):
            # Machine gun with overheat
            w.magazine_size = 100
            w.ammo_in_mag = 100
            w.ammo_reserve = 400
            w.reload_time = 2.5
            w.bullet_speed = 900.0
            w.fire_mode = "auto"
            w.fire_rate = 20.0  # Faster MG fire rate
            w.heat = 0.0
            # Make overheating slower: less heat per shot and bigger heat capacity
            w.heat_per_shot = 2.2
            w.heat_cool_rate = 14.0
            w.heat_max = 140.0
            w.overheated = False
            # MG spread (high spread due to high fire rate)
            w.spread_deg = 2.5  # Higher base spread
            w.spread_increase_per_shot = 1.2  # High increase per shot
            w.spread_recovery_rate = 4.0  # Slower recovery
            # Realistic MG parameters
            w.recoil_force = 1.5  # Lower recoil per shot (but many shots) (reduced)
            w.recoil_recovery_rate = 12.0  # Moderate recovery
            w.weight = 7.0  # Very heavy weapon
            w.barrel_length = 0.6  # Very long barrel
            w.bullet_penetration = 1.5  # Very high penetration
            w.armor_piercing = True  # Can penetrate armor
            w.muzzle_velocity = 900.0  # Very high velocity
        self.weapons.append(w)
        self.weapon_index = len(self.weapons) - 1
        self._reset_firing_state()

    def _create_boss_mg_weapon(self) -> Weapon:
        """Create an MG weapon for boss enemies"""
        # Try to find MG weapon image
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        assets_dir = os.path.join(base, "assets", "weapons")
        img = None
        if os.path.isdir(assets_dir):
            for f in os.listdir(assets_dir):
                fname = f.lower()
                if (("mg" in fname) or ("minigun" in fname) or ("lmg" in fname)) and fname.endswith((".png", ".jpg", ".jpeg")):
                    try:
                        im = pygame.image.load(os.path.join(assets_dir, f)).convert_alpha()
                        scale_w = int(self.player.width * 1.5)
                        scale_h = int(self.player.height * 0.5)
                        img = pygame.transform.smoothscale(im, (max(8, scale_w), max(6, scale_h)))
                        break
                    except Exception:
                        img = None
        
        # Create MG weapon with boss-specific stats
        w = Weapon(name="Boss MG", image=img)
        w.magazine_size = 200  # More ammo for boss
        w.ammo_in_mag = 200
        w.ammo_reserve = 1000  # Unlimited ammo for boss
        w.reload_time = 3.0  # Slower reload for boss
        w.bullet_speed = 5000.0  # Slightly slower than player MG
        w.fire_mode = "auto"
        w.fire_rate = 15.0  # Slightly slower than player MG
        w.heat = 0.0
        w.heat_per_shot = 3.0  # Less heat per shot
        w.heat_cool_rate = 15.0  # Faster cooling
        w.heat_max = 100.0
        w.overheated = False
        # Boss MG spread (moderate spread for challenge)
        w.spread_deg = 3.0  # Higher base spread than player
        w.spread_increase_per_shot = 1.0  # Moderate increase
        w.spread_recovery_rate = 5.0  # Moderate recovery
        return w

    def _bump_shake(self, time: float, intensity: float) -> None:
        self.shake_timer = max(self.shake_timer, time)
        self.shake_intensity = max(self.shake_intensity, intensity)

    def _update_shake(self, dt: float) -> None:
        if self.shake_timer > 0:
            self.shake_timer -= dt
            if self.shake_timer <= 0:
                self.shake_timer = 0.0
                self.shake_intensity = 0.0

    def _camera_offset(self) -> Tuple[int, int]:
        if self.shake_timer <= 0 or self.shake_intensity <= 0:
            return (0, 0)
        # simple pseudo-random offset
        t = pygame.time.get_ticks() * 0.01
        ox = int((pygame.math.Vector2(1, 0).rotate(t).x) * self.shake_intensity)
        oy = int((pygame.math.Vector2(0, 1).rotate(-t).y) * self.shake_intensity)
        return (ox, oy)

    # -----------------------------
    # Audio helpers
    # -----------------------------
    def _load_switch_sound(self) -> None:
        # Try to load external sfx; if not present, generate a tiny click wav in memory
        try:
            base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # game/scenes -> game
            candidate = os.path.join(base, "assets", "sfx", "switch.wav")
            if os.path.isfile(candidate):
                self.sfx_switch = pygame.mixer.Sound(candidate)
                return
        except Exception:
            pass
        # Fallback: programmatic short beep/click
        try:
            freq = 44100
            duration = 0.06
            volume = 0.25
            num_samples = int(freq * duration)
            # 16-bit signed mono square wave
            buf = bytearray()
            for i in range(num_samples):
                v = 16000 if (i // 12) % 2 == 0 else -16000
                buf += int(max(-32768, min(32767, int(v * volume)))).to_bytes(2, 'little', signed=True)
            wbuf = io.BytesIO()
            with wave.open(wbuf, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(freq)
                wf.writeframes(bytes(buf))
            wbuf.seek(0)
            self.sfx_switch = pygame.mixer.Sound(file=wbuf)
        except Exception:
            self.sfx_switch = None

    def _play_switch_sound(self) -> None:
        if self.sfx_switch is not None:
            try:
                self.sfx_switch.play()
            except Exception:
                pass

    def _load_shoot_sound(self) -> None:
        try:
            base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            candidate = os.path.join(base, "assets", "sfx", "shoot.wav")
            if os.path.isfile(candidate):
                self.sfx_shoot = pygame.mixer.Sound(candidate)
                return
        except Exception:
            pass
        try:
            freq = 44100
            duration = 0.09
            volume = 0.35
            num_samples = int(freq * duration)
            buf = bytearray()
            # 16-bit signed mono: short decaying noise burst
            seed = 12345
            for i in range(num_samples):
                seed = (1103515245 * seed + 12345) & 0x7fffffff
                noise = ((seed >> 16) & 0x7fff) - 16384
                decay = 1.0 - (i / num_samples)
                v = int(noise * volume * decay)
                buf += int(max(-32768, min(32767, v))).to_bytes(2, 'little', signed=True)
            wbuf = io.BytesIO()
            with wave.open(wbuf, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(freq)
                wf.writeframes(bytes(buf))
            wbuf.seek(0)
            self.sfx_shoot = pygame.mixer.Sound(file=wbuf)
        except Exception:
            self.sfx_shoot = None

    def _play_shoot_sound(self) -> None:
        if self.sfx_shoot is not None:
            try:
                self.sfx_shoot.play()
            except Exception:
                pass

    def _load_reload_sound(self) -> None:
        try:
            base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            candidate = os.path.join(base, "assets", "sfx", "reload.wav")
            if os.path.isfile(candidate):
                self.sfx_reload = pygame.mixer.Sound(candidate)
                return
        except Exception:
            pass
        # fallback: short click sequence
        try:
            freq = 44100
            duration = 0.20
            volume = 0.25
            num = int(freq * duration)
            buf = bytearray()
            for i in range(num):
                v = 12000 if ((i // 220) % 2 == 0) else -12000
                buf += int(int(v * volume)).to_bytes(2, 'little', signed=True)
            wbuf = io.BytesIO()
            with wave.open(wbuf, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(freq)
                wf.writeframes(bytes(buf))
            wbuf.seek(0)
            self.sfx_reload = pygame.mixer.Sound(file=wbuf)
        except Exception:
            self.sfx_reload = None

    def _play_reload_sound(self) -> None:
        if self.sfx_reload is not None:
            try:
                self.sfx_reload.play()
            except Exception:
                pass

    def _load_spawn_sound(self) -> None:
        try:
            base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            candidate = os.path.join(base, "assets", "sfx", "spawn.wav")
            if os.path.isfile(candidate):
                self.sfx_spawn = pygame.mixer.Sound(candidate)
                try:
                    self.sfx_spawn.set_volume(0.25)
                except Exception:
                    pass
                return
        except Exception:
            pass
        # fallback: short low beep
        try:
            freq = 44100
            duration = 0.10
            volume = 0.2
            buf = bytearray()
            for i in range(int(freq * duration)):
                v = int(8000 * volume) if (i % 24) < 12 else int(-8000 * volume)
                buf += int(v).to_bytes(2, 'little', signed=True)
            wbuf = io.BytesIO()
            with wave.open(wbuf, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(freq)
                wf.writeframes(bytes(buf))
            wbuf.seek(0)
            self.sfx_spawn = pygame.mixer.Sound(file=wbuf)
            try:
                self.sfx_spawn.set_volume(0.2)
            except Exception:
                pass
        except Exception:
            self.sfx_spawn = None

    def _play_spawn_sound(self) -> None:
        if self.sfx_spawn is not None:
            try:
                self.sfx_spawn.play()
            except Exception:
                pass

    def _load_death_sound(self) -> None:
        try:
            base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            candidate = os.path.join(base, "assets", "sfx", "death.wav")
            if os.path.isfile(candidate):
                self.sfx_death = pygame.mixer.Sound(candidate)
                return
        except Exception:
            pass
        # fallback: short thud-like noise
        try:
            freq = 44100
            duration = 0.12
            volume = 0.25
            buf = bytearray()
            for i in range(int(freq * duration)):
                v = int(((i % 80) - 40) * volume * 40)
                buf += int(max(-32768, min(32767, v))).to_bytes(2, 'little', signed=True)
            wbuf = io.BytesIO()
            with wave.open(wbuf, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(freq)
                wf.writeframes(bytes(buf))
            wbuf.seek(0)
            self.sfx_death = pygame.mixer.Sound(file=wbuf)
        except Exception:
            self.sfx_death = None

    def _play_death_sound(self) -> None:
        if self.sfx_death is not None:
            try:
                self.sfx_death.play()
            except Exception:
                pass

    def _throw_player_grenade(self) -> None:
        if self.grenade_count <= 0:
            return
        self.grenade_count -= 1
        mx, my = pygame.mouse.get_pos()
        cox, coy = self._camera_offset()
        mx_world = mx - cox
        my_world = my - coy
        px = self.player.x + self.player.width / 2
        py = self.player.y + self.player.height / 2
        dx = mx_world - px
        dy = my_world - py
        length = max(1.0, (dx * dx + dy * dy) ** 0.5)
        speed = 300.0
        vx = dx / length * speed
        vy = dy / length * speed - 150.0
        g = Grenade(px, py, vx, vy, radius=6, fuse=1.2, exploded=False, is_friendly=True)
        self.grenades.append(g)


