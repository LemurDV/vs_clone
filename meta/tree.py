from dataclasses import dataclass


@dataclass(frozen=True)
class MetaUpgrade:
    """Улучшение дерева прокачки, покупаемое за золото между забегами"""

    id: str
    name: str
    description: str
    per_level: float  # прибавка за уровень
    max_level: int
    base_cost: int
    cost_growth: int  # рост цены за каждый купленный уровень

    def format_per_level(self) -> str:
        if self.id == "crit_chance":
            return f"+{self.per_level * 100:.1f}%"
        return f"+{self.per_level:g}"


# Дерево прокачки: базовое хп, базовый урон, шанс крита (+0.5% за уровень)
META_UPGRADES = [
    MetaUpgrade(
        id="base_health",
        name="Живучесть",
        description="Увеличивает базовое здоровье",
        per_level=10,
        max_level=5,
        base_cost=50,
        cost_growth=25,
    ),
    MetaUpgrade(
        id="base_damage",
        name="Мощь",
        description="Увеличивает базовый урон",
        per_level=1,
        max_level=5,
        base_cost=75,
        cost_growth=50,
    ),
    MetaUpgrade(
        id="crit_chance",
        name="Точность",
        description="Увеличивает шанс критического удара",
        per_level=0.005,
        max_level=10,
        base_cost=100,
        cost_growth=75,
    ),
]


def apply_meta_upgrades(meta_save, player):
    """Применить купленные уровни дерева к игроку при старте забега"""
    for upgrade in META_UPGRADES:
        level = meta_save.meta_level(upgrade.id)
        if level <= 0:
            continue

        if upgrade.id == "base_health":
            bonus = int(upgrade.per_level * level)
            player.max_health += bonus
            player.health += bonus
        elif upgrade.id == "base_damage":
            player.base_damage += int(upgrade.per_level * level)
        elif upgrade.id == "crit_chance":
            player.critical_chance += upgrade.per_level * level
