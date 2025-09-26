import sqlite3
import json
import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime


@dataclass
class PlayerSave:
    """Структура данных для сохранения игрока"""
    player_id: int
    name: str
    credits: int
    current_wave: int
    kills_total: int
    damage_multiplier: float
    grenade_count: int
    shop_counts: Dict[str, int]
    weapons: List[Dict[str, Any]]
    weapon_index: int
    last_save_time: str
    play_time_seconds: int


class GameDatabase:
    """Класс для работы с базой данных сохранений игры"""
    
    def __init__(self, db_path: str = "game_saves.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Инициализация базы данных и создание таблиц"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Создание таблицы игроков
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS players (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    credits INTEGER DEFAULT 0,
                    current_wave INTEGER DEFAULT 1,
                    kills_total INTEGER DEFAULT 0,
                    damage_multiplier REAL DEFAULT 1.0,
                    grenade_count INTEGER DEFAULT 0,
                    shop_counts TEXT DEFAULT '{}',
                    weapons TEXT DEFAULT '[]',
                    weapon_index INTEGER DEFAULT 0,
                    last_save_time TEXT DEFAULT '',
                    play_time_seconds INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
    
    def save_player(self, player_data: PlayerSave) -> bool:
        """Сохранение данных игрока"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Проверяем, существует ли игрок
                cursor.execute("SELECT id FROM players WHERE id = ?", (player_data.player_id,))
                exists = cursor.fetchone() is not None
                
                if exists:
                    # Обновляем существующего игрока
                    cursor.execute("""
                        UPDATE players SET
                            name = ?, credits = ?, current_wave = ?, kills_total = ?,
                            damage_multiplier = ?, grenade_count = ?, shop_counts = ?,
                            weapons = ?, weapon_index = ?, last_save_time = ?,
                            play_time_seconds = ?
                        WHERE id = ?
                    """, (
                        player_data.name, player_data.credits, player_data.current_wave,
                        player_data.kills_total, player_data.damage_multiplier,
                        player_data.grenade_count, json.dumps(player_data.shop_counts),
                        json.dumps(player_data.weapons), player_data.weapon_index,
                        player_data.last_save_time, player_data.play_time_seconds,
                        player_data.player_id
                    ))
                else:
                    # Создаем нового игрока
                    cursor.execute("""
                        INSERT INTO players (
                            id, name, credits, current_wave, kills_total,
                            damage_multiplier, grenade_count, shop_counts,
                            weapons, weapon_index, last_save_time, play_time_seconds
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        player_data.player_id, player_data.name, player_data.credits,
                        player_data.current_wave, player_data.kills_total,
                        player_data.damage_multiplier, player_data.grenade_count,
                        json.dumps(player_data.shop_counts), json.dumps(player_data.weapons),
                        player_data.weapon_index, player_data.last_save_time,
                        player_data.play_time_seconds
                    ))
                
                conn.commit()
                return True
        except Exception as e:
            print(f"Ошибка сохранения игрока: {e}")
            return False
    
    def load_player(self, player_id: int) -> Optional[PlayerSave]:
        """Загрузка данных игрока"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, name, credits, current_wave, kills_total,
                           damage_multiplier, grenade_count, shop_counts,
                           weapons, weapon_index, last_save_time, play_time_seconds
                    FROM players WHERE id = ?
                """, (player_id,))
                
                row = cursor.fetchone()
                if row:
                    return PlayerSave(
                        player_id=row[0],
                        name=row[1],
                        credits=row[2],
                        current_wave=row[3],
                        kills_total=row[4],
                        damage_multiplier=row[5],
                        grenade_count=row[6],
                        shop_counts=json.loads(row[7]),
                        weapons=json.loads(row[8]),
                        weapon_index=row[9],
                        last_save_time=row[10],
                        play_time_seconds=row[11]
                    )
                return None
        except Exception as e:
            print(f"Ошибка загрузки игрока: {e}")
            return None
    
    def get_all_players(self) -> List[PlayerSave]:
        """Получение списка всех игроков"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, name, credits, current_wave, kills_total,
                           damage_multiplier, grenade_count, shop_counts,
                           weapons, weapon_index, last_save_time, play_time_seconds
                    FROM players ORDER BY last_save_time DESC
                """)
                
                players = []
                for row in cursor.fetchall():
                    players.append(PlayerSave(
                        player_id=row[0],
                        name=row[1],
                        credits=row[2],
                        current_wave=row[3],
                        kills_total=row[4],
                        damage_multiplier=row[5],
                        grenade_count=row[6],
                        shop_counts=json.loads(row[7]),
                        weapons=json.loads(row[8]),
                        weapon_index=row[9],
                        last_save_time=row[10],
                        play_time_seconds=row[11]
                    ))
                return players
        except Exception as e:
            print(f"Ошибка получения списка игроков: {e}")
            return []
    
    def delete_player(self, player_id: int) -> bool:
        """Удаление игрока"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM players WHERE id = ?", (player_id,))
                conn.commit()
                return cursor.rowcount > 0
        except Exception as e:
            print(f"Ошибка удаления игрока: {e}")
            return False
    
    def get_available_player_slots(self) -> List[int]:
        """Получение доступных слотов для игроков (1-3)"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id FROM players WHERE id IN (1, 2, 3)")
                used_slots = [row[0] for row in cursor.fetchall()]
                return [i for i in [1, 2, 3] if i not in used_slots]
        except Exception as e:
            print(f"Ошибка получения слотов: {e}")
            return [1, 2, 3]
