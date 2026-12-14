from abc import ABC
import random

import pygame

from entities.enemies import BatEnemy, SlimeEnemy
from settings import ORANGE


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

    def on_death(self, enemy, game):
        """Вызывается при смерти врага до дропа лута"""


class FireAffix(Affix):
    """Огненный: взрыв при смерти - урон игроку, если он рядом"""

    name = "Огненный"
    radius = 120
    damage = 20

    def on_death(self, enemy, game):
        player = game.player
        if not (player and player.active):
            return
        if enemy.distance_to(player) <= self.radius:
            player.take_damage(self.damage)
            game.particle_system.add_damage_text(
                player.rect.centerx,
                player.rect.top,
                self.damage,
                ORANGE,
            )


class SummonerAffix(Affix):
    """Призыватель: периодически плодит обычных врагов рядом с собой"""

    name = "Призыватель"
    interval = 4000  # ms

    def on_attach(self, enemy):
        self.last_summon = pygame.time.get_ticks()

    def on_update(self, enemy, game):
        current_time = pygame.time.get_ticks()
        if current_time - self.last_summon < self.interval:
            return

        self.last_summon = current_time
        minion = random.choice((SlimeEnemy, BatEnemy))(
            enemy.rect.centerx, enemy.rect.centery
        )
        game.enemy_manager.enemies.append(minion)


class SwiftAffix(Affix):
    """Быстрый: скорость растёт по мере потери здоровья"""

    name = "Быстрый"
    max_speed_bonus = 0.8

    def on_attach(self, enemy):
        self.base_speed = enemy.speed

    def on_update(self, enemy, game):
        health_ratio = max(0.0, enemy.health / enemy.max_health)
        bonus = self.max_speed_bonus * (1 - health_ratio)
        enemy.speed = self.base_speed * (1 + bonus)


AFFIX_POOL = [FireAffix, SummonerAffix, SwiftAffix]


def pick_affixes(count: int) -> list[Affix]:
    """Случайные уникальные аффиксы для элиты"""
    return [affix_class() for affix_class in random.sample(AFFIX_POOL, k=count)]
