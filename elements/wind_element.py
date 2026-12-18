from elements.base_element import BaseElement
from settings import wind_whirl_chance


class WindElement(BaseElement):
    """Ветер: попадание оружием с шансом создаёт вихрь - отбрасывает
    врагов вокруг точки попадания и наносит им урон. Эффект читается
    CollisionSystem'ом по элементам игрока."""

    def __init__(self, level: int = 1):
        super().__init__(
            name="wind",
            name_ui="Ветер",
            description="Вихрь отбрасывает врагов",
            image_path="assets/elements/wind.png",
        )
        self.level = level
        self.whirl_chance = wind_whirl_chance(level)

    def apply(self, player):
        # Эффект элемента применяется через player.elements
        # (см. CollisionSystem.apply_element_effects)
        pass
