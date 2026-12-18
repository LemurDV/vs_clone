from elements.base_element import BaseElement
from settings import water_splash_chance


class WaterElement(BaseElement):
    """Вода: попадание оружием с шансом создаёт всплеск - урон
    всем врагам вокруг цели. Эффект читается CollisionSystem'ом
    по элементам игрока."""

    def __init__(self, level: int = 1):
        super().__init__(
            name="water",
            name_ui="Вода",
            description="Всплеск бьёт по площади",
            image_path="assets/elements/water.png",
        )
        self.level = level
        self.splash_chance = water_splash_chance(level)

    def apply(self, player):
        # Эффект элемента применяется через player.elements
        # (см. CollisionSystem.apply_element_effects)
        pass
