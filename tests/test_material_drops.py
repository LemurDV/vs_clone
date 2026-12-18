from unittest.mock import patch

from entities.enemies import SlimeEnemy
from entities.enemy_rarity import Rarity
from entities.loot.material_drop import MaterialDrop
from game import Game
from meta.equipment import RARITY_MATERIALS
from meta.save import MetaSave
from settings import ELITE_DROP_TABLE


SCRAPS_CHANCE = ELITE_DROP_TABLE["rare"]["scraps_chance"]


def test_elite_drops_scraps_by_rarity():
    game = Game()
    for drop_key in RARITY_MATERIALS:
        slime = SlimeEnemy(400, 300)
        slime.apply_elite(Rarity(drop_key))
        game.loot_items.clear()

        # Гарантируем выпадение: random.random() -> 0 всегда < шанса
        with patch("random.random", return_value=0.0):
            game.enemy_died(slime)

        drops = [
            item for item in game.loot_items
            if isinstance(item, MaterialDrop)
        ]
        assert 1 <= len(drops) <= 2, drop_key
        assert all(
            drop.material.id == RARITY_MATERIALS[drop_key]
            for drop in drops
        ), drop_key


def test_elite_scraps_can_fail_to_drop():
    game = Game()
    slime = SlimeEnemy(400, 300)
    slime.apply_elite(Rarity.RARE)

    # random.random() -> 0.9 > шанса 0.7 - тряпок нет
    with patch("random.random", return_value=0.9):
        game.enemy_died(slime)

    drops = [
        item for item in game.loot_items if isinstance(item, MaterialDrop)
    ]
    assert not drops


def test_material_pickup_goes_to_player(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    game = Game(meta_save=meta)

    drop = MaterialDrop(0, 0, "scraps_epic")
    drop.apply(game.player, game)

    assert game.player.materials["scraps_epic"] == 1
    # Над головой игрока всплывает название материала цветом редкости
    texts = game.particle_system.damage_texts
    assert len(texts) == 1
    assert texts[0].text == "Фиолетовые тряпки"
    # Цвет осветлён для яркости: (170, 0, 255) + 35% к белому
    assert texts[0].base_color == (199, 89, 255)


def test_run_materials_are_banked(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    meta.bank_gold(10)
    game = Game(meta_save=meta)

    game.player.add_material("scraps_rare", 4)
    meta.bank_gold(game.player.coins)
    meta.bank_materials(game.player.materials)
    meta.save()

    loaded = MetaSave(path)
    assert loaded.materials["scraps_rare"] == 4
