import random

from entities.enemy_rarity import ELITE_RARITIES
from entities.loot.coin import Coin
from entities.loot.equipment_drop import EquipmentDrop
from entities.loot.experience_orb import ExperienceOrb
from entities.loot.gem_drop import GemDrop
from entities.loot.health_potion import HealthPotion
from entities.loot.material_drop import MaterialDrop
from entities.loot.power_orb import PowerOrb
from meta.equipment import EQUIPMENT_SLOT_IDS, RARITY_MATERIALS
from meta.items import roll_item
from settings import (
    ELITE_COIN_BONUS_PER_TIER,
    ELITE_DROP_TABLE,
    GEM_DROP_CHANCES,
    GEM_IDS,
    GEM_NIGHTMARE_TIER,
    GOBLIN_COINS_MAX,
    GOBLIN_COINS_MIN,
    GOBLIN_SCRAPS_MAX,
    GOBLIN_SCRAPS_MIN,
    MIMIC_COIN_CHANCE,
    MIMIC_COIN_VALUE_MULTIPLIER,
    POWER_ORB_DROP_CHANCE_NORMAL,
    POWER_ORB_ELITE_CHANCES,
    POWER_ORB_IDS,
    POWER_ORB_MIMIC_CHANCE,
    SALVAGE_REWARDS,
    elite_drops_for_tier,
    equipment_drop_for_tier,
)


def _weighted_rarity(weights: dict) -> str:
    """Взвешенный выбор редкости предмета: ключи в отсортированном порядке"""
    threshold = random.random() * sum(weights.values())
    accumulated = 0
    for rarity_id in sorted(weights):
        accumulated += weights[rarity_id]
        if threshold < accumulated:
            return rarity_id
    return sorted(weights)[-1]


def item_roll_for(enemy, difficulty_tier: int = 1):
    """Шанс и веса редкостей дропа предмета для врага или None.

    Обычный моб - общий шанс и веса сложности; элитка - по своему
    drop_key в таблице сложности. Неизвестная редкость элитки или ключ
    таблицы - None: дропа нет. Тиры выше канонической таблицы
    (уровни Кошмара) экстраполируются.
    """
    if not enemy.is_elite:
        return equipment_drop_for_tier(difficulty_tier)
    profile = ELITE_RARITIES.get(enemy.rarity)
    if profile is None:
        return None
    return elite_drops_for_tier(difficulty_tier).get(profile.drop_key)


class LootSystem:
    """Управление дропом с врагов"""

    def __init__(self):
        self.drop_chances = {
            "health_potion": 0.1,
            "coin": 0.15,
        }

    def drop_from_enemy(self, enemy, game):
        """Создать лут с врага"""
        if enemy.type_key == "treasure_goblin":
            self.drop_from_goblin(enemy, game)
            return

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

        self.try_drop_item(
            enemy, game, enemy.rect.centerx, enemy.rect.centery
        )
        self.try_drop_power_orb(
            self.power_orb_chance(enemy),
            game,
            enemy.rect.centerx,
            enemy.rect.centery,
        )

    def drop_from_goblin(self, enemy, game):
        """Жирный лут жадины: награда за то, что успел убить до побега.

        Монеты россыпью (значения как у элиток), гарантированный предмет
        экипировки по весам редкостей тира, тряпки той же редкости,
        зелье и большой шар опыта.
        """
        x, y = enemy.rect.centerx, enemy.rect.centery
        game.add_loot_item(ExperienceOrb(x, y, enemy.experience_value))

        for _ in range(random.randint(GOBLIN_COINS_MIN, GOBLIN_COINS_MAX)):
            value = int(
                random.randint(1, 3)
                * game.player.coin_multiplier
                * game.player.legendary_coin_multiplier()
            )
            game.add_loot_item(
                Coin(x + random.randint(-25, 25), y + random.randint(-25, 25), value)
            )

        chance, weights = equipment_drop_for_tier(
            game.enemy_manager.difficulty_tier
        )
        rarity = _weighted_rarity(weights)
        slot_ids = sorted(EQUIPMENT_SLOT_IDS)
        slot_id = slot_ids[random.randrange(len(slot_ids))]
        game.add_loot_item(EquipmentDrop(x, y, roll_item(slot_id, rarity)))

        # Цвет тряпок - по редкости выпавшего предмета (как при разборе)
        material_id = SALVAGE_REWARDS[rarity][0]
        for _ in range(random.randint(GOBLIN_SCRAPS_MIN, GOBLIN_SCRAPS_MAX)):
            game.add_loot_item(
                MaterialDrop(
                    x + random.randint(-20, 20),
                    y + random.randint(-20, 20),
                    material_id,
                )
            )

        game.add_loot_item(HealthPotion(x, y))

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
                    * game.player.legendary_coin_multiplier()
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
        self.try_drop_item(enemy, game, x, y)
        self.try_drop_power_orb(
            self.power_orb_chance(enemy),
            game,
            x,
            y,
        )

        # Задел под будущий лут: ключи таблицы расширяются без правки логики

    def try_drop_item(self, enemy, game, x, y):
        """Предмет экипировки: шанс и редкости по сложности забега"""
        roll = item_roll_for(
            enemy, game.enemy_manager.difficulty_tier
        )
        if roll is None:
            return
        chance, weights = roll
        if random.random() >= chance:
            return
        rarity = _weighted_rarity(weights)
        # random.choice не используем: тесты лута подменяют его целиком
        slot_ids = sorted(EQUIPMENT_SLOT_IDS)
        slot_id = slot_ids[random.randrange(len(slot_ids))]
        game.add_loot_item(EquipmentDrop(x, y, roll_item(slot_id, rarity)))

    def try_drop_gem(self, game, enemy, x, y):
        """Самоцвет с эпической/легендарной элитки на Кошмаре (тир 4)."""
        if game.enemy_manager.difficulty_tier < GEM_NIGHTMARE_TIER:
            return

        drop_key = ELITE_RARITIES[enemy.rarity].drop_key
        chance = GEM_DROP_CHANCES.get(drop_key)
        if not chance:
            return

        if random.random() < chance:
            game.add_loot_item(GemDrop(x, y, random.choice(sorted(GEM_IDS))))

    def try_drop_power_orb(self, chance: float, game, x: int, y: int):
        """Сфера силы: доп. бросок поверх основного лута.

        Тип сферы - равномерный выбор из реестра.
        """
        if chance <= 0.0 or random.random() >= chance:
            return
        # random.choice не используем: тесты сфер подменяют его целиком
        orb_ids = sorted(POWER_ORB_IDS)
        orb_id = orb_ids[random.randrange(len(orb_ids))]
        game.add_loot_item(PowerOrb(x, y, orb_id))

    def power_orb_chance(self, enemy) -> float:
        """Шанс сферы силы: у мимика повышенный, у элиток - по редкости"""
        if enemy.type_key == "mimic_chest":
            return POWER_ORB_MIMIC_CHANCE
        if enemy.is_elite:
            profile = ELITE_RARITIES.get(enemy.rarity)
            if profile is None:
                return 0.0
            return POWER_ORB_ELITE_CHANCES.get(profile.drop_key, 0.0)
        return POWER_ORB_DROP_CHANCE_NORMAL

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
                * game.player.legendary_coin_multiplier()
            )
            item = Coin(x, y, value)
        else:
            return

        game.add_loot_item(item)
