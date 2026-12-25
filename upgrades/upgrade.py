from abc import ABC, abstractmethod
from typing import Type

from assets.cache import get_image
from settings import PASSIVE_MAX_LEVEL
from weapons.weapon import WeaponTypes


class Upgrade(ABC):
    """Абстрактный базовый класс улучшения"""

    def __init__(
        self,
        name,
        description,
        image_path=None,
        weapon_name: str | None = None,
        weapon_class: Type | None = None,
        max_level: int = PASSIVE_MAX_LEVEL,
    ):
        self.name = name
        self.description = description
        self.image_path = image_path
        # Для апгрейдов оружия: имя оружия, к которому относится апгрейд
        self.weapon_name = weapon_name
        self.weapon_class = weapon_class
        # Категория оружия для микро-иконки в меню прокачки
        self.weapon_type = (
            weapon_class.WEAPON_TYPE if weapon_class else None
        )
        # Максимум уровней пассивки (у оружия свой max_level)
        self.max_level = max_level
        self.image = None
        self.load_image()

    def load_image(self):
        self.image = get_image(self.image_path, (32, 32))

    def get_description_for(self, player) -> str:
        """Описание карточки в меню: что получит игрок этим выбором.

        Для нового оружия - его базовые характеристики, для имеющегося -
        что даст следующий уровень.
        """
        if not self.weapon_name:
            return self.description

        weapon = player.weapons.get(self.weapon_name)
        if weapon is None:
            return self.weapon_class().get_base_description()
        return weapon.get_level_up_description()

    @abstractmethod
    def apply(self, player):
        """Применение улучшения к игроку"""
        pass
