from abc import ABC
import math
import random

import pygame

from entities.enemies import BatEnemy, SlimeEnemy
from entities.enemy_projectile import EnemyProjectile
from entities.enemy_rarity import ELITE_RARITIES
from settings import (
    AFFIX_FIRE_DAMAGE,
    AFFIX_FIRE_RADIUS,
    AFFIX_MORTAR_INTERVAL,
    AFFIX_MORTAR_SPEED_RATIO,
    AFFIX_REFLECT_RATIO,
    AFFIX_SUMMON_INTERVAL,
    AFFIX_SUMMON_SPREAD,
    AFFIX_SWIFT_MAX_SPEED_BONUS,
    AFFIX_TELEPORT_INTERVAL,
    AFFIX_TELEPORT_MAX_DISTANCE,
    AFFIX_TELEPORT_MIN_DISTANCE,
    ENEMY_PROJECTILE_LIFETIME,
    ENEMY_PROJECTILE_MAX_DISTANCE,
    ENEMY_PROJECTILE_SPEED,
    ORANGE,
)


class Affix(ABC):
    """Аффикс элитного врага (в стиле Diablo III).

    Навешивается списком на Enemy; хуки вызываются из жизненного
    цикла врага. Экземпляры создаются на каждого врага - в них можно
    хранить per-enemy состояние.
    """

    name: str = "базовый"

    def on_attach(self, enemy):
        """Вызывается при навешивании аффикса на врага"""

    def on_update(self, enemy, game):
        """Тик поведения (каждый кадр)"""

    def on_take_damage(self, enemy, game, amount):
        """Вызывается после получения врагом урона"""

    def on_death(self, enemy, game):
        """Вызывается при смерти врага до дропа лута"""


class FireAffix(Affix):
    """Огненный: взрыв при смерти - урон игроку, если он рядом"""

    name = "Огненный"

    def on_death(self, enemy, game):
        player = game.player
        if not (player and player.active):
            return
        if enemy.distance_to(player) <= AFFIX_FIRE_RADIUS:
            player.take_damage(AFFIX_FIRE_DAMAGE)
            game.particle_system.add_damage_text(
                player.rect.centerx,
                player.rect.top,
                AFFIX_FIRE_DAMAGE,
                ORANGE,
            )


class SummonerAffix(Affix):
    """Призыватель: периодически зовёт усиленную свиту рядом с собой.

    Свита - миньоны по редкости призывателя (как эскорт в D3),
    подкрашенные кольцом цвета редкости.
    """

    name = "Призыватель"

    def on_attach(self, enemy):
        self.last_summon = pygame.time.get_ticks()

    def on_update(self, enemy, game):
        current_time = pygame.time.get_ticks()
        if current_time - self.last_summon < AFFIX_SUMMON_INTERVAL:
            return

        self.last_summon = current_time
        offset_x = random.randint(-AFFIX_SUMMON_SPREAD, AFFIX_SUMMON_SPREAD)
        offset_y = random.randint(-AFFIX_SUMMON_SPREAD, AFFIX_SUMMON_SPREAD)
        minion = random.choice((SlimeEnemy, BatEnemy))(
            enemy.rect.centerx + offset_x,
            enemy.rect.centery + offset_y,
        )
        if enemy.rarity is not None:
            minion.apply_minion(enemy.rarity)
            minion.escort_color = ELITE_RARITIES[enemy.rarity].color
            minion.pack_leader = enemy
        game.enemy_manager.enemies.append(minion)


class SwiftAffix(Affix):
    """Быстрый: скорость растёт по мере потери здоровья"""

    name = "Быстрый"

    def on_attach(self, enemy):
        self.base_speed = enemy.speed

    def on_update(self, enemy, game):
        health_ratio = max(0.0, enemy.health / enemy.max_health)
        bonus = AFFIX_SWIFT_MAX_SPEED_BONUS * (1 - health_ratio)
        enemy.speed = self.base_speed * (1 + bonus)


class TeleporterAffix(Affix):
    """Телепортатор: рывком сокращает дистанцию до игрока.

    Работает только в бою (после агро) - иначе элита и так стоит
    за пределами экрана.
    """

    name = "Телепортатор"

    def on_attach(self, enemy):
        self.last_teleport = pygame.time.get_ticks()

    def on_update(self, enemy, game):
        player = game.player
        if not (player and player.active and enemy.aggressive):
            return

        current_time = pygame.time.get_ticks()
        if current_time - self.last_teleport < AFFIX_TELEPORT_INTERVAL:
            return

        self.last_teleport = current_time
        angle = random.uniform(0, 2 * math.pi)
        distance = random.uniform(
            AFFIX_TELEPORT_MIN_DISTANCE, AFFIX_TELEPORT_MAX_DISTANCE
        )
        # Entity.x/y - левый верхний угол: центрируем rect на точке кольца
        target_x = player.rect.centerx + math.cos(angle) * distance
        target_y = player.rect.centery + math.sin(angle) * distance
        enemy.x = target_x - enemy.rect.width / 2
        enemy.y = target_y - enemy.rect.height / 2
        enemy.rect.center = (int(target_x), int(target_y))


class MortarAffix(Affix):
    """Мортирщик: периодически выпускает медленный снаряд по игроку"""

    name = "Мортирщик"

    def on_attach(self, enemy):
        self.last_shot = pygame.time.get_ticks()

    def on_update(self, enemy, game):
        player = game.player
        if not (player and player.active and enemy.aggressive):
            return

        current_time = pygame.time.get_ticks()
        if current_time - self.last_shot < AFFIX_MORTAR_INTERVAL:
            return

        self.last_shot = current_time
        game.enemy_projectiles.append(
            EnemyProjectile(
                enemy.rect.centerx,
                enemy.rect.centery,
                player.rect.centerx,
                player.rect.centery,
                enemy.damage,
                speed=ENEMY_PROJECTILE_SPEED * AFFIX_MORTAR_SPEED_RATIO,
                max_distance=ENEMY_PROJECTILE_MAX_DISTANCE,
                lifetime=ENEMY_PROJECTILE_LIFETIME,
            )
        )


class ReflectAffix(Affix):
    """Отражающий: возвращает игроку часть полученного урона"""

    name = "Отражающий"

    def on_take_damage(self, enemy, game, amount):
        player = game.player
        if not (player and player.active) or amount <= 0:
            return

        reflected = int(amount * AFFIX_REFLECT_RATIO)
        if reflected <= 0:
            return

        player.take_damage(reflected)
        game.particle_system.add_damage_text(
            player.rect.centerx,
            player.rect.top,
            reflected,
            ORANGE,
        )


AFFIX_POOL = [
    FireAffix,
    SummonerAffix,
    SwiftAffix,
    TeleporterAffix,
    MortarAffix,
    ReflectAffix,
]


def pick_affixes(count: int) -> list[Affix]:
    """Случайные уникальные аффиксы для элиты"""
    return [affix_class() for affix_class in random.sample(AFFIX_POOL, k=count)]
