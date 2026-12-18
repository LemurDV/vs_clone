from unittest.mock import patch

from entities.enemies import SlimeEnemy
from entities.enemy_rarity import Rarity
from entities.loot.gem_drop import GemDrop
from game import Game
from meta.save import MetaSave
from meta.tree import META_UPGRADES
from settings import (
    GEM_BLOOD,
    GEM_DROP_CHANCES,
    GEM_FIRE,
    GEM_IDS,
    GEM_UPGRADE_GOLD_BASE,
    gem_upgrade_cost,
)


def make_meta_with_gems(tmp_path, gem_level: int):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    meta.meta_levels = {"gem_hunting": gem_level}
    return Game(meta_save=meta)


def kill_elite(game, rarity: str):
    slime = SlimeEnemy(400, 300)
    slime.apply_elite(Rarity(rarity))
    game.loot_items.clear()
    game.enemy_died(slime)
    return [
        item
        for item in game.loot_items
        if isinstance(item, GemDrop)
    ]


def test_gem_drop_chances_table():
    assert GEM_DROP_CHANCES["epic"] == [0.01, 0.02, 0.03, 0.04, 0.05]
    assert GEM_DROP_CHANCES["legendary"] == [0.02, 0.04, 0.06, 0.08, 0.10]
    assert "rare" not in GEM_DROP_CHANCES


def test_gem_hunting_upgrade_in_tree():
    upgrade = next(u for u in META_UPGRADES if u.id == "gem_hunting")
    assert upgrade.max_level == 5
    assert upgrade.base_cost == 250
    assert upgrade.cost_growth == 150


def test_gem_upgrade_cost_curve():
    assert gem_upgrade_cost(1) == (1, 1 * GEM_UPGRADE_GOLD_BASE)
    assert gem_upgrade_cost(4) == (4, 4 * GEM_UPGRADE_GOLD_BASE)


def test_no_gem_drops_without_gem_hunting(tmp_path):
    game = Game()  # без мета-сохранения вообще
    gems = kill_elite(game, "legendary")
    assert gems == []

    # Уровень "Огранки" 0 - камней нет даже с сохранением
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    game = Game(meta_save=meta)
    gems = kill_elite(game, "epic")
    assert gems == []


def test_epic_elite_drops_gem_at_level(tmp_path):
    game = make_meta_with_gems(tmp_path, 1)

    with patch("random.random", return_value=0.0):  # всегда дроп
        gems = kill_elite(game, "epic")

    assert len(gems) == 1
    assert gems[0].gem_id in GEM_IDS  # тип камня случаен


def test_elite_can_drop_any_element_gem(tmp_path):
    game = make_meta_with_gems(tmp_path, 1)

    # Подменяем и шанс, и выбор типа: элита дропает заданный камень
    for expected_gem in (GEM_FIRE, GEM_BLOOD):
        game = make_meta_with_gems(tmp_path, 1)
        with patch("random.random", return_value=0.0), patch(
            "random.choice", return_value=expected_gem
        ):
            gems = kill_elite(game, "epic")

        assert len(gems) == 1
        assert gems[0].gem_id == expected_gem


def test_no_gem_drop_when_chance_missed(tmp_path):
    game = make_meta_with_gems(tmp_path, 5)

    with patch("random.random", return_value=0.99):  # всегда мимо
        gems = kill_elite(game, "legendary")

    assert gems == []


def test_legendary_drops_at_higher_chance_than_epic(tmp_path):
    game = make_meta_with_gems(tmp_path, 3)

    # Шанс 0.05: epic (3%) не дропает, legendary (6%) дропает
    with patch("random.random", return_value=0.05):
        epic_gems = kill_elite(game, "epic")
        legendary_gems = kill_elite(game, "legendary")

    assert epic_gems == []
    assert len(legendary_gems) == 1


def test_gem_pickup_goes_to_player():
    game = Game()
    drop = GemDrop(0, 0, GEM_FIRE)

    drop.apply(game.player, game)

    assert game.player.gems[GEM_FIRE] == 1


def test_bank_gems_persists(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    meta.bank_gems({GEM_FIRE: 3, "unknown_gem": 5})
    meta.save()

    loaded = MetaSave(path)
    assert loaded.gems[GEM_FIRE] == 3
    assert "unknown_gem" not in loaded.gems


def test_gems_banking_from_run(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    game = Game(meta_save=meta)

    game.player.add_gem(GEM_FIRE, 2)
    meta.bank_gems(game.player.gems)
    meta.save()

    loaded = MetaSave(path)
    assert loaded.gems[GEM_FIRE] == 2
