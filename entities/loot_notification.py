import pygame

from settings import LOOT_NOTIFICATION_LIFETIME


class LootNotification:
    """Строка лут-фида в HUD: иконка и название поднятого предмета.

    Живёт вдвое дольше всплывающего текста над головой, чтобы игрок
    успел рассмотреть, что выбил.
    """

    FADE_MS = 1000  # затухание в последнюю секунду жизни

    def __init__(self, icon, text, color, born_time=None):
        self.icon = icon
        self.text = text
        self.color = color
        self.born_time = (
            born_time if born_time is not None else pygame.time.get_ticks()
        )

    def is_alive(self, current_time):
        return current_time - self.born_time < LOOT_NOTIFICATION_LIFETIME

    def alpha(self, current_time):
        """Прозрачность строки: 255 до последней секунды, затем затухание"""
        remaining = LOOT_NOTIFICATION_LIFETIME - (
            current_time - self.born_time
        )
        return int(255 * min(1.0, remaining / self.FADE_MS))
