from abc import ABC, abstractmethod

from assets.cache import get_image


class Upgrade(ABC):
    """Абстрактный базовый класс улучшения"""

    def __init__(
        self,
        name,
        description,
        image_path=None,
        weapon_name: str | None = None,
    ):
        self.name = name
        self.description = description
        self.image_path = image_path
        # Для апгрейдов оружия: имя оружия, к которому относится апгрейд
        self.weapon_name = weapon_name
        self.image = None
        self.load_image()

    def load_image(self):
        self.image = get_image(self.image_path, (32, 32))

    @abstractmethod
    def apply(self, player):
        """Применение улучшения к игроку"""
        pass
