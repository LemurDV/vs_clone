from unittest.mock import patch

from entities.enemies import MimicChestEnemy, SlimeEnemy
from entities.enemy_rarity import Rarity
from game import Game
from settings import MIMIC_COIN_CHANCE, MIMIC_COIN_VALUE_MULTIPLIER


def kill_enemy(game, enemy):
    enemy.take_damage(10_000, game)
    return [
        item for item in game.loot_items if item.__class__.__name__ == "Coin"
    ]


def test_mimic_coin_chance_is_boosted():
    # Бросок 0.2: для обычного моба (15%) монеты нет, у мимика (50%) есть
    game = Game()
    with patch("random.random", return_value=0.2):
        slime_coins = kill_enemy(game, SlimeEnemy(400, 300))
    assert not slime_coins

    game = Game()
    with patch("random.random", return_value=0.2):
        mimic_coins = kill_enemy(game, MimicChestEnemy(400, 300))
    assert mimic_coins


def test_mimic_coins_are_worth_double():
    game = Game()
    with (
        patch("random.random", return_value=0.0),
        patch("random.randint", return_value=1),
    ):
        coins = kill_enemy(game, MimicChestEnemy(400, 300))

    assert coins
    assert coins[0].value == 1 * MIMIC_COIN_VALUE_MULTIPLIER


def test_mimic_elite_coins_are_also_worth_double():
    game = Game()
    mimic = MimicChestEnemy(400, 300)
    mimic.apply_elite(Rarity.RARE)

    with (
        patch("random.random", return_value=0.0),
        patch("random.randint", return_value=1),
    ):
        coins = kill_enemy(game, mimic)

    assert coins
    assert coins[0].value == 1 * MIMIC_COIN_VALUE_MULTIPLIER


def test_regular_mob_keeps_base_coin_settings():
    assert MIMIC_COIN_CHANCE == 0.5
    assert MIMIC_COIN_VALUE_MULTIPLIER == 2
