import random

import pygame

from entities.enemies import BatEnemy, TreasureGoblin
from settings import (
    EVENT_BANNER_MS,
    EVENT_FIRST_MS,
    EVENT_INTERVAL_MAX_MS,
    EVENT_INTERVAL_MIN_MS,
    RING_COUNT,
    RUN_DYNAMICS_ENABLED,
    SWARM_COUNT_MAX,
    SWARM_COUNT_MIN,
    SWARM_HP_RATIO,
    WAVE_BASE_COUNT,
    WAVE_FIRST_MS,
    WAVE_INTERVAL_MS,
    WAVE_PER_MINUTE,
    WAVE_WARNING_MS,
)


# Имена событий: выбор равновероятный, баннер и спавн по имени
EVENT_NAMES = ("swarm", "ring", "goblin")


class RunEventManager:
    """Динамика рана: волны и случайные события.

    Расписание от абсолютных тиков pygame (пауза меню улучшений не
    тратит его, но после длинной паузы волна может прийти сразу —
    так же ведут себя элитки). Волны и события не проверяют кап
    мобов: это короткие бёрсты, деспавн и убийства разруливают.
    """

    def __init__(self):
        now = pygame.time.get_ticks()
        self.next_wave_time = now + WAVE_FIRST_MS
        self.next_event_time = now + EVENT_FIRST_MS
        # Баннер для HUD: текст и до какого времени показывать
        self.warning_text = None
        self.warning_until = 0
        self.last_event = None

    def set_warning(self, text, duration_ms, current_time):
        self.warning_text = text
        self.warning_until = current_time + duration_ms

    def active_warning(self, current_time):
        """Текст баннера или None, если время вышло"""
        if self.warning_text and current_time < self.warning_until:
            return self.warning_text
        return None

    def update(self, game, current_time):
        if not RUN_DYNAMICS_ENABLED:
            return

        # Предупреждение о волне: за WAVE_WARNING_MS до запуска
        if (
            self.warning_text != "ВОЛНА!"
            and self.next_wave_time - current_time <= WAVE_WARNING_MS
        ):
            self.set_warning("ВОЛНА!", WAVE_WARNING_MS, current_time)

        if current_time >= self.next_wave_time:
            self.trigger_wave(game, current_time)

        if current_time >= self.next_event_time:
            self.trigger_event(game, current_time)

    def trigger_wave(self, game, current_time):
        """Волна: плотная дуга мобов, размер растёт с минутами"""
        count = WAVE_BASE_COUNT + game.enemy_manager.elapsed_minutes * WAVE_PER_MINUTE
        game.enemy_manager.spawn_arc(game.player, count)
        self.next_wave_time = current_time + WAVE_INTERVAL_MS

    def trigger_event(self, game, current_time):
        """Случайное событие: рой, кольцо окружения или жадина"""
        event = random.choice(EVENT_NAMES)
        self.last_event = event

        if event == "swarm":
            count = random.randint(SWARM_COUNT_MIN, SWARM_COUNT_MAX)
            game.enemy_manager.spawn_cluster(
                game.player,
                count,
                hp_ratio=SWARM_HP_RATIO,
                enemy_class=BatEnemy,
            )
            self.set_warning("РОЙ!", EVENT_BANNER_MS, current_time)
        elif event == "ring":
            game.enemy_manager.spawn_ring(game.player, RING_COUNT)
            self.set_warning("ОКРУЖЕНИЕ!", EVENT_BANNER_MS, current_time)
        else:
            self.spawn_goblin(game)
            self.set_warning("ЖАДИНА!", EVENT_BANNER_MS, current_time)

        self.next_event_time = current_time + random.randint(
            EVENT_INTERVAL_MIN_MS, EVENT_INTERVAL_MAX_MS
        )

    def spawn_goblin(self, game):
        """Жадина-гоблин: убегает с добычей, убей, пока не сбежал"""
        enemy_manager = game.enemy_manager
        x, y = enemy_manager.randomize_x_y(game.player)
        goblin = TreasureGoblin(x, y)
        enemy_manager.apply_difficulty_modifiers(goblin)
        enemy_manager.enemies.append(goblin)
        return goblin
