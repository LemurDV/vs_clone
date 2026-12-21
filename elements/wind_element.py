from elements.base_element import BaseElement
from settings import WIND_CRIT_STEP


class WindElement(BaseElement):
    """Ветер: пассивный стат - +3% к шансу и урону крита за уровень
    самоцвета (5 уровень - 15%). Статы применяются при надевании
    элемента, per-hit эффектов у ветра больше нет."""

    def __init__(self, level: int = 1):
        super().__init__(
            name="wind",
            name_ui="Ветер",
            description="Повышает крит. шанс и крит. урон",
            image_path="assets/elements/wind.png",
        )
        self.level = level

    def apply(self, player):
        player.critical_chance += WIND_CRIT_STEP * self.level
        player.critical_damage += WIND_CRIT_STEP * self.level
