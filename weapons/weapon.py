from abc import ABC, abstractmethod
from enum import Enum

import pygame

from entities import Enemy


class WeaponTypes(Enum):
    # Снаряды: пули, ножи, шары
    PROJECTILE = "projectile"
    # Непрерывные эффекты вокруг игрока: кольцо пламени, шипастое кольцо,
    # позёмка
    AURA = "aura"
    # Ближний бой: топор, косы
    MELEE = "melee"
    # Лучи: лазер, рельсотрон
    BEAM = "beam"


class Weapon(ABC):
    # Категория оружия (WeaponTypes) - задаётся в подклассах
    WEAPON_TYPE: WeaponTypes = WeaponTypes.PROJECTILE

    def __init__(
        self,
        name: str,
        name_ui: str,
        damage: int,
        cooldown: int,
        weapon_type: WeaponTypes | None = None,
        causes_bleeding_chance: float = 0.0,
        causes_burn_chance: float = 0.0,
        causes_poison_chance: float = 0.0,
        max_level: int = 5,
    ):
        self.name = name
        self.name_ui = name_ui
        self.damage = damage
        self.cooldown = cooldown
        self.causes_bleeding_chance: float = causes_bleeding_chance
        self.bleed_damage: int = 1
        self.causes_burn_chance: float = causes_burn_chance
        self.burn_damage: int = 1
        self.causes_poison_chance: float = causes_poison_chance
        self.poison_damage: int = 1
        self.last_attack_time = 0
        self.owner = None
        self.level = 1
        self.max_level = max_level
        self.weapon_type: WeaponTypes = (
            weapon_type
            if weapon_type is not None
            else type(self).WEAPON_TYPE
        )
        self.hit_enemies = []
        self._hit_set = set()
        # Множитель размера коллизионной модели (пассивка размера)
        self.size_multiplier = 1.0

    @abstractmethod
    def update(self, game):
        """Обновление оружия"""
        pass

    def add_enemy_to_hit(self, enemy: Enemy) -> None:
        if enemy in self._hit_set:
            return
        self._hit_set.add(enemy)
        self.hit_enemies.append(enemy)

    def is_collision(self, enemy) -> bool:
        pass

    def detect_enemies_in_range(self, enemies: list[Enemy], direction):
        pass

    def action_after_deal_damage(self):
        self.last_attack_time = pygame.time.get_ticks()

    def reset_hit_enemies(self):
        self.hit_enemies = []
        self._hit_set = set()

    def get_damage(self):
        return self.damage + self.owner.get_damage() // 2

    def get_base_description(self) -> str:
        """Описание нового оружия для меню выбора (уровень 1)"""
        return f"Урон {self.damage}, откат {self.cooldown} мс"

    def get_level_up_description(self) -> str:
        """Что даст следующий уровень оружия для меню выбора"""
        return f"Урон {self.damage + 1}, откат {self.cooldown} мс"

    @abstractmethod
    def draw(self, screen, camera):
        """Отрисовка оружия (координаты переводятся камерой)"""
        pass

    def apply_size_multiplier(self, multiplier: float):
        """Увеличить размер оружия (пассивка размера).

        База хранит только множитель - снарядные оружия применяют
        его к новым снарядам сами; оверрайды масштабируют свои габариты.
        """
        self.size_multiplier *= multiplier

    def projectile_bonus(self) -> int:
        """Бонусные снаряды от экипировки владельца (поножи)"""
        return self.owner.bonus_projectiles if self.owner else 0

    def can_attack(self):
        """Проверка возможности атаки.

        Кулдаун умножается на cooldown_multiplier владельца (шлем
        снижает откат) и на множитель баффов сфер силы (ярость) -
        единая точка для всех оружий.
        """
        current_time = pygame.time.get_ticks()
        multiplier = (
            self.owner.cooldown_multiplier if self.owner else 1.0
        )
        if self.owner is not None:
            multiplier *= self.owner.buffs.cooldown_multiplier()
        return current_time - self.last_attack_time > (
            self.cooldown * multiplier
        )

    def level_up(self):
        """Улучшение оружия"""
        pass
