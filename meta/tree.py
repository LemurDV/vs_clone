from dataclasses import dataclass

from meta.equipment import EQUIPMENT_SLOT_IDS, EQUIPMENT_STATS
from settings.equipment import PROJECTILE_BONUS_EVERY_LEVELS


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
        if self.id == "gem_hunting":
            # Шансы дропа самоцветов зависят от редкости элитки -
            # единая цифра за уровень не показывается
            return ""
        if self.id in ("crit_chance", "exp_gain", "coin_luck"):
            return f"+{self.per_level * 100:.0f}%"
        return f"+{self.per_level:g}"


# Дерево прокачки: базовое хп, базовый урон, шанс крита (+0.5% за уровень),
# радиус подбора, шанс дропа монет (самое дорогое), множитель опыта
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
    MetaUpgrade(
        id="magnet_radius",
        name="Магнетизм",
        description="Увеличивает радиус подбора предметов",
        per_level=20,
        max_level=5,
        base_cost=60,
        cost_growth=30,
    ),
    MetaUpgrade(
        id="hp_regen",
        name="Регенерация",
        description="Восстанавливает здоровье со временем",
        per_level=1,
        max_level=5,
        base_cost=60,
        cost_growth=30,
    ),
    MetaUpgrade(
        id="coin_luck",
        name="Золотоискатель",
        description="Повышает шанс выпадения монет с врагов",
        per_level=0.05,
        max_level=5,
        base_cost=200,
        cost_growth=150,
    ),
    MetaUpgrade(
        id="exp_gain",
        name="Мудрость",
        description="Увеличивает получаемый опыт",
        per_level=0.1,
        max_level=5,
        base_cost=120,
        cost_growth=60,
    ),
    MetaUpgrade(
        id="gem_hunting",
        name="Огранка",
        description=(
            "Открывает выпадение самоцветов с эпических "
            "и легендарных элиток"
        ),
        per_level=0.01,
        max_level=5,
        base_cost=250,
        cost_growth=150,
    ),
]


def apply_meta_upgrades(meta_save, game):
    """Применить купленные уровни дерева к забегу при старте"""
    player = game.player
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
        elif upgrade.id == "magnet_radius":
            player.magnet_radius += int(upgrade.per_level * level)
        elif upgrade.id == "hp_regen":
            player.hp_regen += int(upgrade.per_level * level)
        elif upgrade.id == "exp_gain":
            player.exp_boost += upgrade.per_level * level
        elif upgrade.id == "coin_luck":
            game.loot_manager.drop_chances["coin"] += upgrade.per_level * level

    apply_equipment_stats(meta_save, game)


def apply_equipment_stats(meta_save, game):
    """Применить прокачанную экипировку героя к забегу при старте"""
    player = game.player
    character_id = game.character.id
    for slot_id in EQUIPMENT_SLOT_IDS:
        level = meta_save.equipment_level(character_id, slot_id)
        if level <= 0:
            continue

        stat = EQUIPMENT_STATS[slot_id]
        bonus = stat["per_level"] * level
        if slot_id == "body":
            bonus = int(bonus)
            player.max_health += bonus
            player.health += bonus
        elif slot_id == "gloves":
            player.critical_chance += bonus
        elif slot_id == "weapon":
            player.base_damage += int(bonus)
        elif slot_id == "shoulders":
            # Размер атак - множитель: прибавляем к 1.0 базе
            player.increase_weapon_size(1 + bonus)
        elif slot_id == "bracers":
            player.critical_damage += bonus
        elif slot_id == "boots":
            player.speed += bonus
        elif slot_id == "helmet":
            # per_level отрицательный: множитель кулдаунов снижается
            player.cooldown_multiplier += bonus
        elif slot_id == "legs":
            # +1 снаряд за каждые PROJECTILE_BONUS_EVERY_LEVELS уровней
            player.bonus_projectiles += (
                level // PROJECTILE_BONUS_EVERY_LEVELS * stat["per_level"]
            )
