import random

from entities.enemy_rarity import ELITE_RARITIES
from entities.loot.coin import Coin
from entities.loot.experience_orb import ExperienceOrb
from entities.loot.health_potion import HealthPotion
from entities.loot.material_drop import MaterialDrop
from meta.equipment import RARITY_MATERIALS
from settings import ELITE_COIN_BONUS_PER_TIER, ELITE_DROP_TABLE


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

        # Дополнительный лут
        for loot_type, chance in self.drop_chances.items():
            if random.random() < chance:
                self.create_loot(
                    loot_type, enemy.rect.centerx, enemy.rect.centery, game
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
                value = int(random.randint(1, 3) * game.player.coin_multiplier)
                game.add_loot_item(
                    Coin(
                        x + random.randint(-20, 20),
                        y + random.randint(-20, 20),
                        value,
                    )
                )

        if random.random() < table.get("potion", 0.0):
            game.add_loot_item(HealthPotion(x, y))

        # Тряпки для прокачки брони: качество совпадает с редкостью элитки
        scraps_range = table.get("scraps")
        if scraps_range:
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

        # Задел под будущий лут: ключи таблицы расширяются без правки логики

    def create_loot(self, loot_type, x, y, game):
        """Создать конкретный лут"""
        if loot_type == "health_potion":
            item = HealthPotion(x, y)
        elif loot_type == "coin":
            value = int(random.randint(1, 3) * game.player.coin_multiplier)
            item = Coin(x, y, value)
        else:
            return

        game.add_loot_item(item)
