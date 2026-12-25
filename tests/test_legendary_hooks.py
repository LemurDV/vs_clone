from types import SimpleNamespace
from unittest.mock import MagicMock

from entities.enemies import BatEnemy
from game import Game
from meta.characters import CHARACTERS
from meta.items import Item
from meta.save import MetaSave


def test_hooks_noop_without_powers():
    game = Game()
    player = game.player
    assert player.legendary_powers == set()
    assert player.legendary_damage_multiplier(None) == 1.0
    assert player.legendary_dot_multiplier() == 1.0
    assert not player.on_lethal_damage(None)
    # Смертельный урон проходит как раньше
    died = player.take_damage(10_000)
    assert died
    assert not player.active


def test_take_damage_survives_on_lethal_hook():
    game = Game()
    player = game.player
    player.on_lethal_damage = lambda game: True
    assert not player.take_damage(10_000)
    assert player.active


def test_apply_legendary_powers_from_save(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    character_id = CHARACTERS[0].id
    meta.bank_items(
        [
            Item(
                uid=1,
                slot_id="weapon",
                rarity="orange",
                affixes=(),
                legendary_power="double_tick",
            )
        ]
    )
    assert meta.equip_item(character_id, 1)
    game = Game(character=CHARACTERS[0], meta_save=meta)
    assert game.player.legendary_powers == {"double_tick"}


def test_enemy_killed_hook_called():
    game = Game()
    game.player.on_enemy_killed = MagicMock()
    enemy = BatEnemy(x=500, y=500)
    game.enemy_died(enemy)
    game.player.on_enemy_killed.assert_called_once()
    assert game.enemies_killed == 1


def test_damage_taken_hook_called():
    game = Game()
    game.player.on_damage_taken = MagicMock()
    game.player.take_damage(1)
    game.player.on_damage_taken.assert_called_once()
