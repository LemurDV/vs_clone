from elements.base_element import BaseElement
from settings import fire_burn_chance, fire_burn_damage_ratio


class FireElement(BaseElement):
    """Огонь: любое попадание оружием с шансом поджигает врага,
    урон горения - доля от урона оружия. Эффект читается
    CollisionSystem'ом по элементам игрока."""

    def __init__(self, level: int = 1):
        super().__init__(
            name="fire",
            name_ui="Огонь",
            description="Поджигает врагов",
            image_path="assets/elements/fire.png",
        )
        self.level = level
        self.burn_chance = fire_burn_chance(level)
        self.burn_damage_ratio = fire_burn_damage_ratio(level)

    def apply(self, player):
        # Эффект элемента применяется через player.elements
        # (см. CollisionSystem.apply_element_effects)
        pass
