import math
import random

from entities.damage_text import DamageText
from entities.heal_text import HealText
from entities.particle import Particle, random_direction
from entities.popup_text import PopupText
from entities.pulse_wave import PulseWave
from settings import (
    DEATH_BURST_COUNT,
    DEATH_BURST_LIFETIME_MS,
    DEATH_BURST_SIZE,
    DEATH_BURST_SPEED_MAX,
    DEATH_BURST_SPEED_MIN,
    GREEN,
    HIT_SPARK_COUNT,
    HIT_SPARK_LIFETIME_MS,
    HIT_SPARK_SIZE,
    HIT_SPARK_SPEED_MAX,
    HIT_SPARK_SPEED_MIN,
    JUICE_ENABLED,
    KILL_STREAK_COLORS,
    LEVEL_UP_RING_COUNT,
    LEVEL_UP_RING_LIFETIME_MS,
    LEVEL_UP_RING_SIZE,
    LEVEL_UP_RING_SPEED,
    PARTICLE_MAX_COUNT,
    PICKUP_SPARK_COUNT,
    PICKUP_SPARK_LIFETIME_MS,
    PICKUP_SPARK_SIZE,
    PICKUP_SPARK_SPEED_MAX,
    PICKUP_SPARK_SPEED_MIN,
    RED,
    WAVE_MAX_COUNT,
    YELLOW,
)


class ParticleSystem:
    """Система управления частицами и эффектами"""

    def __init__(self):
        self.damage_texts = []
        self.particles = []
        self.waves = []
        self.heal_texts = []
        # Стакающееся золото над головой игрока: одна строка на подборы
        self.gold_text = None
        self.gold_text_value = 0

        # Разный разброс для разных типов
        self.text_spread = 25
        self.heal_spread = 30
        # Криты летят кучно у точки попадания, чтобы не терялись
        self.critical_spread = 15

    def add_damage_text(self, x, y, damage, color=RED, is_critical=False):
        """Добавить текст урона со случайным смещением"""
        spread = self.critical_spread if is_critical else self.text_spread

        offset_x = random.randint(-spread, spread)
        offset_y = random.randint(-spread, spread)

        text = DamageText(
            x=x + offset_x,
            y=y + offset_y,
            damage=damage,
            color=color,
            is_critical=is_critical,
        )
        self.damage_texts.append(text)

    def add_particle(self, particle):
        """Добавить частицу (с капом: при переполнении новые пропускаются)"""
        if not JUICE_ENABLED:
            return
        if len(self.particles) >= PARTICLE_MAX_COUNT:
            return
        self.particles.append(particle)

    # --- Джус-хелперы (все гасятся мастер-выключателем) ---

    def spawn_burst(
        self,
        x,
        y,
        color,
        count=DEATH_BURST_COUNT,
        speed_min=DEATH_BURST_SPEED_MIN,
        speed_max=DEATH_BURST_SPEED_MAX,
        lifetime_ms=DEATH_BURST_LIFETIME_MS,
        size=DEATH_BURST_SIZE,
    ):
        """Взрыв частиц из точки: случайные направления и скорости"""
        for _ in range(count):
            direction_x, direction_y = random_direction()
            speed = random.uniform(speed_min, speed_max)
            self.add_particle(
                Particle(
                    x=x,
                    y=y,
                    color=color,
                    vx=direction_x * speed,
                    vy=direction_y * speed,
                    lifetime_ms=lifetime_ms,
                    size=size,
                )
            )

    def spawn_hit_sparks(self, x, y, color):
        """Короткая искра в точке попадания"""
        self.spawn_burst(
            x,
            y,
            color,
            count=HIT_SPARK_COUNT,
            speed_min=HIT_SPARK_SPEED_MIN,
            speed_max=HIT_SPARK_SPEED_MAX,
            lifetime_ms=HIT_SPARK_LIFETIME_MS,
            size=HIT_SPARK_SIZE,
        )

    def spawn_pickup_sparks(self, x, y, color):
        """Мини-вспышка при подборе лута"""
        self.spawn_burst(
            x,
            y,
            color,
            count=PICKUP_SPARK_COUNT,
            speed_min=PICKUP_SPARK_SPEED_MIN,
            speed_max=PICKUP_SPARK_SPEED_MAX,
            lifetime_ms=PICKUP_SPARK_LIFETIME_MS,
            size=PICKUP_SPARK_SIZE,
        )

    def spawn_wave(self, x, y, color, max_radius, duration_ms):
        """Кольцо-волна от точки: читаемая визуализация AoE-пульсов"""
        if not JUICE_ENABLED:
            return
        if len(self.waves) >= WAVE_MAX_COUNT:
            return
        self.waves.append(PulseWave(x, y, color, max_radius, duration_ms))

    def spawn_ring(self, x, y, color):
        """Кольцо частиц, разлетающееся от центра (левелап)"""
        for index in range(LEVEL_UP_RING_COUNT):
            angle = 2 * math.pi * index / LEVEL_UP_RING_COUNT
            self.add_particle(
                Particle(
                    x=x,
                    y=y,
                    color=color,
                    vx=math.cos(angle) * LEVEL_UP_RING_SPEED,
                    vy=math.sin(angle) * LEVEL_UP_RING_SPEED,
                    lifetime_ms=LEVEL_UP_RING_LIFETIME_MS,
                    size=LEVEL_UP_RING_SIZE,
                )
            )

    def add_heal_text(self, x, y, heal):
        """Добавить текст хила со случайным смещением"""
        self.spawn_pickup_sparks(x, y, GREEN)
        offset_x = random.randint(-self.text_spread, self.text_spread)
        offset_y = (
            random.randint(-self.text_spread, self.text_spread) - 10
        )  # Чуть выше

        text = HealText(x=x + offset_x, y=y + offset_y, heal=heal)
        self.heal_texts.append(text)

    def add_material_text(self, x, y, text, color):
        """Текст о поднятом материале над головой игрока (цвет редкости)"""
        self.spawn_pickup_sparks(x, y, color)
        self.damage_texts.append(
            PopupText(
                x=x,
                y=y,
                text=text,
                color=color,
                lifetime=2500,
                speed=1.2,
                font=30,
            )
        )

    def add_streak_text(self, x, y, count):
        """Плашка серии убийств: растёт цвет и размер с числом"""
        if not JUICE_ENABLED:
            return
        if count < 15:
            tier = 0
        elif count < 30:
            tier = 1
        else:
            tier = 2
        self.damage_texts.append(
            PopupText(
                x=x,
                y=y,
                text=f"СЕРИЯ ×{count}",
                color=KILL_STREAK_COLORS[tier],
                lifetime=900,
                speed=1.5,
                font=28 + tier * 8,
            )
        )

    def add_gold_text(self, x, y, value):
        """Золото над головой игрока: подборы стакаются в одну строку.

        Пока строчка не погасла, новые монеты прибавляются к сумме,
        строка пересоздаётся над игроком и всплывает заново.
        """
        self.spawn_pickup_sparks(x, y, YELLOW)
        if self.gold_text and self.gold_text.active:
            total = self.gold_text_value + value
        else:
            total = value
        self.gold_text_value = total
        if self.gold_text:
            self.gold_text.active = False
        self.gold_text = PopupText(
            x=x,
            y=y,
            text=f"+{total}",
            color=YELLOW,
            lifetime=2000,
            speed=1.2,
            font=30,
        )

    def update(self):
        """Обновить все эффекты"""
        # Обновляем тексты урона
        for text in self.damage_texts[:]:
            text.update()
            if not text.active:
                self.damage_texts.remove(text)

        for heal_text in self.heal_texts[:]:
            heal_text.update()
            if not heal_text.active:
                self.heal_texts.remove(heal_text)

        if self.gold_text:
            self.gold_text.update()
            if not self.gold_text.active:
                self.gold_text = None
                self.gold_text_value = 0

        # Обновляем кольца-волны
        for wave in self.waves[:]:
            wave.update()
            if not wave.active:
                self.waves.remove(wave)

        # Обновляем частицы
        for particle in self.particles[:]:
            particle.update()
            if not particle.active:
                self.particles.remove(particle)

    def draw(self, screen, camera):
        """Отрисовать все эффекты"""
        for wave in self.waves:
            wave.draw(screen, camera)

        for particle in self.particles:
            particle.draw(screen, camera)

        for text in self.damage_texts:
            text.draw(screen, camera)

        for heal_text in self.heal_texts:
            heal_text.draw(screen, camera)

        if self.gold_text:
            self.gold_text.draw(screen, camera)
