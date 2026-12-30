import random

import pygame

from settings import JUICE_ENABLED, SCREEN_HEIGHT, SCREEN_WIDTH


class Camera:
    """Камера: левый верхний угол видимой области мира.

    Мир бесконечный, все сущности хранят мировые координаты,
    отрисовка применяется через apply().

    Тряска (джус): затухающий случайный оффсет поверх базовой
    позиции. Повторный shake не стакается - берётся максимум
    интенсивности и обновляется таймер.
    """

    def __init__(self):
        self.base_x = 0
        self.base_y = 0
        # Тряска: интенсивность (пиксели), конец и длительность (мс)
        self.shake_intensity = 0.0
        self.shake_end_time = 0
        self.shake_duration_ms = 1
        self._offset = (0, 0)

    @property
    def x(self):
        return self.base_x + self._offset[0]

    @x.setter
    def x(self, value):
        # Прямая установка (старые тесты/отладка) сдвигает базу целиком
        self.base_x = value - self._offset[0]

    @property
    def y(self):
        return self.base_y + self._offset[1]

    @y.setter
    def y(self, value):
        self.base_y = value - self._offset[1]

    def follow(self, target_rect):
        """Центрировать камеру на цели (игроке)"""
        self.base_x = target_rect.centerx - SCREEN_WIDTH // 2
        self.base_y = target_rect.centery - SCREEN_HEIGHT // 2

    def shake(self, intensity, duration_ms):
        """Запустить тряску: максимум интенсивности, таймер обновляется"""
        if not JUICE_ENABLED:
            return
        now = pygame.time.get_ticks()
        self.shake_intensity = max(self.shake_intensity, intensity)
        self.shake_end_time = max(self.shake_end_time, now + duration_ms)
        self.shake_duration_ms = max(self.shake_duration_ms, duration_ms)

    def update(self):
        """Пересчитать оффсет тряски; вызывается раз за кадр из Game"""
        now = pygame.time.get_ticks()
        if now >= self.shake_end_time:
            self.shake_intensity = 0.0
            self._offset = (0, 0)
            return

        # Затухание амплитуды к концу тряски
        remaining = (self.shake_end_time - now) / self.shake_duration_ms
        amplitude = self.shake_intensity * min(1.0, remaining)
        self._offset = (
            random.uniform(-amplitude, amplitude),
            random.uniform(-amplitude, amplitude),
        )

    def apply(self, rect):
        """Перевести мировую позицию в экранные координаты"""
        return rect.move(-self.x, -self.y)

    def apply_point(self, x, y):
        """Перевести мировую точку в экранные координаты"""
        return (x - self.x, y - self.y)
