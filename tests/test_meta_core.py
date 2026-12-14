from types import SimpleNamespace

from entities.player import Player
from meta.characters import CHARACTERS
from meta.save import MetaSave
from meta.tree import META_UPGRADES, apply_meta_upgrades
from systems.evolution_manager import WeaponEvolutionManager
from systems.loot_system import LootSystem


def test_clean_save_has_zeroes(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    assert meta.gold == 0
    assert all(meta.meta_level(u.id) == 0 for u in META_UPGRADES)


def test_bank_gold_persists(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    meta.bank_gold(120)
    meta.save()

    assert MetaSave(path).gold == 120


def test_buy_cost_grows_and_needs_gold(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_gold(120)

    assert meta.meta_cost("base_health") == 50
    assert meta.buy("base_health")
    assert meta.gold == 70
    assert meta.meta_cost("base_health") == 75  # рост цены
    assert not meta.buy("base_health")  # 70 < 75


def test_upgrade_level_cap(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_gold(10_000)
    for _ in range(10):
        meta.buy("crit_chance")

    assert meta.meta_level("crit_chance") == 10
    assert not meta.can_buy("crit_chance")


def test_meta_upgrades_apply_to_run(tmp_path):
    player = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    base_hp = player.max_health
    base_damage = player.base_damage
    base_crit = player.critical_chance
    base_magnet = player.magnet_radius
    base_exp_boost = player.exp_boost

    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.meta_levels = {
        "base_health": 2,
        "base_damage": 3,
        "crit_chance": 4,
        "magnet_radius": 2,
        "exp_gain": 3,
        "coin_luck": 5,
    }
    fake_game = SimpleNamespace(player=player, loot_manager=LootSystem())
    apply_meta_upgrades(meta, fake_game)

    assert player.max_health == base_hp + 20
    assert player.health == base_hp + 20
    assert player.base_damage == base_damage + 3
    assert abs(player.critical_chance - (base_crit + 0.02)) < 1e-9
    assert player.magnet_radius == base_magnet + 40
    assert abs(player.exp_boost - (base_exp_boost + 0.3)) < 1e-9
    assert abs(fake_game.loot_manager.drop_chances["coin"] - 0.4) < 1e-9


def test_characters_have_unique_weapons():
    assert len(CHARACTERS) == 5
    assert len({c.id for c in CHARACTERS}) == 5
    for character in CHARACTERS:
        weapon = character.weapon_class()
        assert weapon.name
        assert weapon.owner is None


def test_broken_save_file_falls_back_to_zeroes(tmp_path):
    path = tmp_path / "meta_save.json"
    path.write_text("{битый json", encoding="utf-8")

    meta = MetaSave(str(path))
    assert meta.gold == 0
    assert all(meta.meta_level(u.id) == 0 for u in META_UPGRADES)
