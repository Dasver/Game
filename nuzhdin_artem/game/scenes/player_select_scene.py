import pygame
from typing import Optional
from ..engine.scene_manager import Scene, SceneManager
from ..utils.database import GameDatabase, PlayerSave
from ..utils.settings import Settings


class PlayerSelectScene(Scene):
    """Сцена выбора игрока"""
    
    def __init__(self, manager: SceneManager):
        self.manager = manager
        self.settings: Settings = manager.game.settings
        self.database = GameDatabase()
        self.font: Optional[pygame.font.Font] = None
        self.big_font: Optional[pygame.font.Font] = None
        self.selected_slot = 0  # 0-2 для слотов 1-3
        self.players: list[PlayerSave] = []
        self.available_slots: list[int] = []
        self.refresh_data()
    
    def refresh_data(self):
        """Обновление данных о игроках"""
        self.players = self.database.get_all_players()
        self.available_slots = self.database.get_available_player_slots()
    
    def on_enter(self) -> None:
        """Инициализация при входе в сцену"""
        self.font = pygame.font.Font(None, 24)
        self.big_font = pygame.font.Font(None, 36)
        self.refresh_data()
    
    def handle_event(self, event: pygame.event.Event) -> None:
        """Обработка событий"""
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                # Возврат в главное меню
                from .menu_scene import MenuScene
                self.manager.switch_to(MenuScene(self.manager))
            elif event.key == pygame.K_UP:
                self.selected_slot = max(0, self.selected_slot - 1)
            elif event.key == pygame.K_DOWN:
                self.selected_slot = min(2, self.selected_slot + 1)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._select_player()
            elif event.key == pygame.K_DELETE:
                self._delete_player()
            elif event.key == pygame.K_n:
                self._create_new_player()
    
    def _select_player(self):
        """Выбор игрока для игры"""
        slot_id = self.selected_slot + 1
        
        # Ищем игрока в выбранном слоте
        player = None
        for p in self.players:
            if p.player_id == slot_id:
                player = p
                break
        
        if player:
            # Загружаем существующего игрока
            self._load_player_data(player)
        else:
            # Создаем нового игрока
            self._create_new_player()
    
    def _create_new_player(self):
        """Создание нового игрока"""
        slot_id = self.selected_slot + 1
        player_name = f"Игрок {slot_id}"
        
        # Создаем нового игрока с базовыми данными
        new_player = PlayerSave(
            player_id=slot_id,
            name=player_name,
            credits=0,
            current_wave=1,
            kills_total=0,
            damage_multiplier=1.0,
            grenade_count=0,
            shop_counts={
                "ammo": 0,
                "damage": 0,
                "heal": 0,
                "shotgun": 0,
                "ak": 0,
                "grenade": 0,
                "mg": 0,
            },
            weapons=[],  # Будет заполнено при загрузке игры
            weapon_index=0,
            last_save_time=pygame.time.get_ticks(),
            play_time_seconds=0
        )
        
        # Сохраняем в базу данных
        if self.database.save_player(new_player):
            self._load_player_data(new_player)
    
    def _delete_player(self):
        """Удаление игрока"""
        slot_id = self.selected_slot + 1
        
        # Ищем игрока в выбранном слоте
        player = None
        for p in self.players:
            if p.player_id == slot_id:
                player = p
                break
        
        if player:
            if self.database.delete_player(slot_id):
                self.refresh_data()
    
    def _load_player_data(self, player: PlayerSave):
        """Загрузка данных игрока в игру"""
        # Переходим к игровой сцене
        from .play_scene import PlayScene
        play_scene = PlayScene(self.manager)
        
        # Устанавливаем данные игрока
        play_scene.current_player_id = player.player_id
        play_scene.current_player_name = player.name
        play_scene.credits = player.credits
        play_scene.current_wave = player.current_wave
        play_scene.kills_total = player.kills_total
        play_scene.damage_multiplier = player.damage_multiplier
        play_scene.grenade_count = player.grenade_count
        play_scene.shop_counts = player.shop_counts
        play_scene.weapon_index = player.weapon_index
        play_scene.play_time_start = pygame.time.get_ticks()
        
        # Загружаем оружие
        play_scene._load_weapons_from_save(player.weapons)
        
        self.manager.switch_to(play_scene)
    
    def update(self, dt: float) -> None:
        """Обновление сцены"""
        pass
    
    def render(self, surface: pygame.Surface) -> None:
        """Отрисовка сцены"""
        # Фон
        surface.fill((20, 25, 30))
        
        # Заголовок
        title = self.big_font.render("Выбор игрока", True, self.settings.fg_color)
        title_rect = title.get_rect(center=(self.settings.window_width // 2, 80))
        surface.blit(title, title_rect)
        
        # Информация о слотах
        slot_y = 150
        for i in range(3):
            slot_id = i + 1
            slot_rect = pygame.Rect(100, slot_y + i * 80, self.settings.window_width - 200, 60)
            
            # Цвет фона слота
            if i == self.selected_slot:
                bg_color = (60, 70, 80)
                border_color = self.settings.accent_color
            else:
                bg_color = (40, 45, 50)
                border_color = (80, 90, 100)
            
            pygame.draw.rect(surface, bg_color, slot_rect)
            pygame.draw.rect(surface, border_color, slot_rect, width=2)
            
            # Поиск игрока в этом слоте
            player = None
            for p in self.players:
                if p.player_id == slot_id:
                    player = p
                    break
            
            if player:
                # Существующий игрок
                name_text = self.font.render(f"Слот {slot_id}: {player.name}", True, self.settings.fg_color)
                wave_text = self.font.render(f"Волна: {player.current_wave}", True, (200, 200, 200))
                credits_text = self.font.render(f"Деньги: ${player.credits}", True, (200, 200, 200))
                kills_text = self.font.render(f"Убийств: {player.kills_total}", True, (200, 200, 200))
                
                surface.blit(name_text, (slot_rect.x + 20, slot_rect.y + 10))
                surface.blit(wave_text, (slot_rect.x + 20, slot_rect.y + 35))
                surface.blit(credits_text, (slot_rect.x + 200, slot_rect.y + 10))
                surface.blit(kills_text, (slot_rect.x + 200, slot_rect.y + 35))
            else:
                # Пустой слот
                empty_text = self.font.render(f"Слот {slot_id}: Пусто", True, (150, 150, 150))
                surface.blit(empty_text, (slot_rect.x + 20, slot_rect.y + 20))
        
        # Управление
        controls_y = self.settings.window_height - 120
        controls = [
            "Стрелки: Выбор слота",
            "Enter/Space: Выбрать игрока",
            "N: Создать нового игрока",
            "Delete: Удалить игрока",
            "Escape: Назад в меню"
        ]
        
        for i, control in enumerate(controls):
            control_text = self.font.render(control, True, (180, 180, 180))
            surface.blit(control_text, (50, controls_y + i * 25))
