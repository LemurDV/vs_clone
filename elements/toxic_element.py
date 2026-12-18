from elements.base_element import BaseElement
from settings import toxic_poison_chance, toxic_poison_damage_ratio


class ToxicElement(BaseElement):
    """Токсик: попадание оружием с шансом отравляет врага,
    урон тика яда - доля от урона оружия. Эффект читается
    CollisionSystem'ом по элементам игрока."""

    def __init__(self, level: int = 1):
        super().__init__(
            name="toxic",
            name_ui="Яд",
            description="Отравляет врагов",
            image_path="assets/elements/toxic.png",
        )
        self.level = level
        self.poison_chance = toxic_poison_chance(level)
        self.poison_damage_ratio = toxic_poison_damage_ratio(level)

    def apply(self, player):
        # Эффект элемента применяется через player.elements
        # (см. CollisionSystem.apply_element_effects)
        pass
