import random

from entities.enemy_rarity import ELITE_RARITIES
from entities.loot.coin import Coin
from entities.loot.experience_orb import ExperienceOrb
from entities.loot.gem_drop import GemDrop
from entities.loot.health_potion import HealthPotion
from entities.loot.material_drop import MaterialDrop
from meta.equipment import RARITY_MATERIALS
from settings import (
    ELITE_COIN_BONUS_PER_TIER,
    ELITE_DROP_TABLE,
    GEM_DROP_CHANCES,
    GEM_IDS,
    MIMIC_COIN_CHANCE,
    MIMIC_COIN_VALUE_MULTIPLIER,
)


class LootSystem:
    """Управление дропом с врагов"""

    def __init__(self):
        self.drop_chances = {
            "health_potion": 0.1,
            "coin": 0.15,
        }

    def drop_from_enemy(self, enemy, game):
        """Создать лут с врага"""
        if enemy.is_elite:
            self.drop_from_elite(enemy, game)
            return

        game.add_loot_item(
            ExperienceOrb(
                enemy.rect.centerx,
                enemy.rect.centery,
                enemy.experience_value,
            ),
        )

        # Дополнительный лут; у мимика монеты чаще и жирнее
        for loot_type, chance in self.drop_chances.items():
            if loot_type == "coin":
                chance = self.coin_chance(enemy)
            if random.random() < chance:
                self.create_loot(
                    loot_type,
                    enemy.rect.centerx,
                    enemy.rect.centery,
                    game,
                    coin_value_multiplier=self.coin_value_multiplier(enemy),
                )

    def drop_from_elite(self, enemy, game):
        """Дроп с элиты по таблице редкости; золото растёт с тиром"""
        table = ELITE_DROP_TABLE[ELITE_RARITIES[enemy.rarity].drop_key]
        x, y = enemy.rect.centerx, enemy.rect.centery

        game.add_loot_item(ExperienceOrb(x, y, enemy.experience_value))

        coin_range = table.get("coins")
        if coin_range:
            tier = game.enemy_manager.difficulty_tier
            coin_factor = 1 + ELITE_COIN_BONUS_PER_TIER * (tier - 1)
            low = max(1, int(coin_range[0] * coin_factor))
            high = max(low, int(coin_range[1] * coin_factor))
            for _ in range(random.randint(low, high)):
                value = int(
                    random.randint(1, 3)
                    * game.player.coin_multiplier
                    * self.coin_value_multiplier(enemy)
                )
                game.add_loot_item(
                    Coin(
                        x + random.randint(-20, 20),
                        y + random.randint(-20, 20),
                        value,
                    )
                )

        if random.random() < table.get("potion", 0.0):
            game.add_loot_item(HealthPotion(x, y))

        # Тряпки для прокачки брони: качество совпадает с редкостью элитки,
        # шанс и количество одинаковы для всех редкостей
        scraps_range = table.get("scraps")
        if scraps_range and random.random() < table.get("scraps_chance", 1.0):
            material_id = RARITY_MATERIALS[
                ELITE_RARITIES[enemy.rarity].drop_key
            ]
            for _ in range(random.randint(*scraps_range)):
                game.add_loot_item(
                    MaterialDrop(
                        x + random.randint(-20, 20),
                        y + random.randint(-20, 20),
                        material_id,
                    )
                )

        self.try_drop_gem(game, enemy, x, y)

        # Задел под будущий лут: ключи таблицы расширяются без правки логики

    def try_drop_gem(self, game, enemy, x, y):
        """Самоцвет с эпической/легендарной элитки, если открыта "Огранка"."""
        meta_save = getattr(game, "meta_save", None)
        gem_level = meta_save.meta_level("gem_hunting") if meta_save else 0
        if gem_level <= 0:
            return

        drop_key = ELITE_RARITIES[enemy.rarity].drop_key
        chances = GEM_DROP_CHANCES.get(drop_key)
        if not chances:
            return

        if random.random() < chances[gem_level - 1]:
            game.add_loot_item(GemDrop(x, y, random.choice(sorted(GEM_IDS))))

    def coin_chance(self, enemy) -> float:
        """Шанс монеты с обычного моба: у мимика-сундука повышенный"""
        if enemy.type_key == "mimic_chest":
            return MIMIC_COIN_CHANCE
        return self.drop_chances["coin"]

    def coin_value_multiplier(self, enemy) -> int:
        """Множитель стоимости монет: мимик сыплет жирнее"""
        if enemy.type_key == "mimic_chest":
            return MIMIC_COIN_VALUE_MULTIPLIER
        return 1

    def create_loot(self, loot_type, x, y, game, coin_value_multiplier=1):
        """Создать конкретный лут"""
        if loot_type == "health_potion":
            item = HealthPotion(x, y)
        elif loot_type == "coin":
            value = int(
                random.randint(1, 3)
                * game.player.coin_multiplier
                * coin_value_multiplier
            )
            item = Coin(x, y, value)
        else:
            return

        game.add_loot_item(item)
