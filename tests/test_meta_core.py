from types import SimpleNamespace

from entities.player import Player
from meta.characters import CHARACTERS, CHARACTERS_LEGACY
from meta.save import MetaSave
from meta.weapons import DEFAULT_WEAPON_ID, STARTER_WEAPONS, get_starter_weapon
from settings import LEVEL_UP_HEAL_PERCENT
from systems.evolution_manager import WeaponEvolutionManager


def test_clean_save_has_zeroes(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    assert meta.gold == 0
    assert meta.owned_weapons == {DEFAULT_WEAPON_ID}
    assert meta.materials == {}
    assert meta.item_equipped == {}


def test_bank_gold_persists(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    meta.bank_gold(120)
    meta.save()

    assert MetaSave(path).gold == 120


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

    assert meta.buy_weapon("ring_of_fire")
    assert meta.gold == 50
    assert meta.is_weapon_owned("ring_of_fire")
    meta.save()
    assert MetaSave(path).is_weapon_owned("ring_of_fire")


def test_buy_weapon_needs_gold(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.bank_gold(10)

    assert not meta.buy_weapon("ring_of_fire")
    assert not meta.is_weapon_owned("ring_of_fire")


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
    assert meta.owned_weapons == {DEFAULT_WEAPON_ID}
    assert meta.materials == {}
