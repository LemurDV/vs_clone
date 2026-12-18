from elements.base_element import BaseElement
from settings import (
    blood_bleed_chance,
    blood_bleed_damage_ratio,
    blood_heal_ratio,
)


class BloodElement(BaseElement):
    """Кровь: попадание оружием с шансом вызывает кровотечение,
    урон тика - доля от урона оружия; каждый удар лечит долю урона.
    Эффект читается CollisionSystem'ом по элементам игрока."""

    def __init__(self, level: int = 1):
        super().__init__(
            name="blood",
            name_ui="Кровь",
            description="Кровотечение и лечение",
            image_path="assets/elements/blood.png",
        )
        self.level = level
        self.bleed_chance = blood_bleed_chance(level)
        self.bleed_damage_ratio = blood_bleed_damage_ratio(level)
        self.heal_ratio = blood_heal_ratio(level)

    def apply(self, player):
        # Эффект элемента применяется через player.elements
        # (см. CollisionSystem.apply_element_effects)
        pass
