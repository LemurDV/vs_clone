from types import SimpleNamespace

from entities.player import Player
from meta.characters import CHARACTERS, CHARACTERS_LEGACY
from meta.equipment import ARMOR_MATERIALS
from meta.save import MetaSave
from meta.tree import META_UPGRADES, apply_meta_upgrades
from meta.weapons import DEFAULT_WEAPON_ID, STARTER_WEAPONS, get_starter_weapon
from settings import LEVEL_UP_HEAL_PERCENT
from systems.evolution_manager import WeaponEvolutionManager
from systems.loot_system import LootSystem


def test_clean_save_has_zeroes(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    assert meta.gold == 0
    assert all(meta.meta_level(u.id) == 0 for u in META_UPGRADES)
    assert meta.owned_weapons == {DEFAULT_WEAPON_ID}
    assert meta.materials == {}
    assert meta.item_equipped == {}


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
    base_regen = player.hp_regen
    base_exp_boost = player.exp_boost

    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.meta_levels = {
        "base_health": 2,
        "base_damage": 3,
        "crit_chance": 4,
        "magnet_radius": 2,
        "hp_regen": 2,
        "exp_gain": 3,
        "coin_luck": 5,
    }
    fake_game = SimpleNamespace(
        player=player,
        loot_manager=LootSystem(),
        character=CHARACTERS[0],
    )
    apply_meta_upgrades(meta, fake_game)

    assert player.max_health == base_hp + 20
    assert player.health == base_hp + 20
    assert player.base_damage == base_damage + 3
    assert abs(player.critical_chance - (base_crit + 0.02)) < 1e-9
    assert player.magnet_radius == base_magnet + 40
    assert player.hp_regen == base_regen + 2
    assert abs(player.exp_boost - (base_exp_boost + 0.3)) < 1e-9
    assert abs(fake_game.loot_manager.drop_chances["coin"] - 0.4) < 1e-9


def test_player_has_no_default_regeneration():
    player = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    assert player.hp_regen == 0


def test_level_up_keeps_max_health_and_heals_part():
    player = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    max_health = player.max_health

    player.health = 40
    player.level_up()

    assert player.max_health == max_health  # HP с уровнем не растёт
    assert player.health == 40 + int(max_health * LEVEL_UP_HEAL_PERCENT)


def test_level_up_does_not_overheal():
    player = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    player.health = player.max_health
    player.level_up()

    assert player.health == player.max_health


def test_characters_and_legacy_are_separate():
    assert len(CHARACTERS) == 4
    assert len({c.id for c in CHARACTERS}) == 4
    active_ids = {c.id for c in CHARACTERS}
    assert not {c.id for c in CHARACTERS_LEGACY} & active_ids


def test_starter_weapons_registry():
    ids = [weapon.id for weapon in STARTER_WEAPONS]
    assert len(ids) == len(set(ids))
    assert get_starter_weapon(DEFAULT_WEAPON_ID).cost == 0
    for weapon in STARTER_WEAPONS:
        assert weapon.weapon_class().name


def test_default_save_owns_only_default_weapon(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    assert meta.owned_weapons == {DEFAULT_WEAPON_ID}


def test_buy_weapon_deducts_gold_and_persists(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    meta.bank_gold(200)

    assert meta.buy_weapon("aura")
    assert meta.gold == 50
    assert meta.is_weapon_owned("aura")
    meta.save()
    assert MetaSave(path).is_weapon_owned("aura")


def test_buy_weapon_needs_gold(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_gold(10)

    assert not meta.buy_weapon("aura")
    assert not meta.is_weapon_owned("aura")


def test_cannot_buy_default_weapon(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_gold(1000)

    assert not meta.buy_weapon(DEFAULT_WEAPON_ID)


def test_bank_materials_persists(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    meta.bank_materials({"scraps_rare": 3, "scraps_epic": 2})
    meta.save()

    loaded = MetaSave(path)
    assert loaded.materials["scraps_rare"] == 3
    assert loaded.materials["scraps_epic"] == 2


def test_save_ignores_unknown_materials_and_weapons(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    meta.materials["not_a_material"] = 5
    meta.owned_weapons.add("not_a_weapon")
    meta.save()

    loaded = MetaSave(path)
    assert "not_a_material" not in loaded.materials
    assert "not_a_weapon" not in loaded.owned_weapons


def test_broken_save_file_falls_back_to_zeroes(tmp_path):
    path = tmp_path / "meta_save.json"
    path.write_text("{битый json", encoding="utf-8")

    meta = MetaSave(str(path))
    assert meta.gold == 0
    assert all(meta.meta_level(u.id) == 0 for u in META_UPGRADES)
    assert meta.owned_weapons == {DEFAULT_WEAPON_ID}
    assert meta.materials == {}
