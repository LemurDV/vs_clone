from types import SimpleNamespace

from entities.player import Player
from meta.characters import CHARACTERS
from meta.items import Item, ItemAffix, apply_item_affixes
from meta.save import MetaSave
from systems.evolution_manager import WeaponEvolutionManager
from systems.loot_system import LootSystem


def make_item(slot_id: str, stat_id: str, value: float, uid: int = 1) -> Item:
    return Item(
        uid=uid,
        slot_id=slot_id,
        rarity="white",
        affixes=(ItemAffix(stat_id=stat_id, value=value),),
    )


def make_game(player) -> SimpleNamespace:
    return SimpleNamespace(
        player=player,
        loot_manager=LootSystem(),
        character=CHARACTERS[0],  # варвар
    )


def apply_with_item(tmp_path, item: Item, character_id: str = "barbarian"):
    player = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.item_equipped[character_id] = {item.slot_id: item}
    apply_item_affixes(meta, make_game(player))
    return player


def test_max_health_affix_raises_max_and_current_health(tmp_path):
    base = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    item = make_item("body", "max_health", 7.9)
    player = apply_with_item(tmp_path, item)

    assert player.max_health == base.max_health + 7
    assert player.health == base.max_health + 7


def test_crit_chance_affix_adds_fraction(tmp_path):
    base = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    item = make_item("gloves", "crit_chance", 0.02)
    player = apply_with_item(tmp_path, item)

    assert abs(player.critical_chance - (base.critical_chance + 0.02)) < 1e-9


def test_crit_damage_affix_adds_fraction(tmp_path):
    base = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    item = make_item("bracers", "crit_damage", 0.15)
    player = apply_with_item(tmp_path, item)

    assert abs(player.critical_damage - (base.critical_damage + 0.15)) < 1e-9


def test_base_damage_affix_adds_points(tmp_path):
    base = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    item = make_item("weapon", "base_damage", 4.9)
    player = apply_with_item(tmp_path, item)

    assert player.base_damage == base.base_damage + 4


def test_attack_size_affix_multiplies_weapon_size(tmp_path):
    base = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    item = make_item("shoulders", "attack_size", 0.05)
    player = apply_with_item(tmp_path, item)

    # Размер атак - множитель: прибавляем к 1.0 базе
    assert abs(player.size_multiplier - (1 + 0.05)) < 1e-9


def test_speed_affix_adds_points(tmp_path):
    base = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    item = make_item("boots", "speed", 0.1)
    player = apply_with_item(tmp_path, item)

    assert abs(player.speed - (base.speed + 0.1)) < 1e-9


def test_cooldown_affix_reduces_cooldown_multiplier(tmp_path):
    # Хранится положительным, применяется отрицательно
    item = make_item("helmet", "cooldown", 0.03)
    player = apply_with_item(tmp_path, item)

    assert abs(player.cooldown_multiplier - (1 - 0.03)) < 1e-9


def test_hp_regen_affix_adds_points_per_tick(tmp_path):
    base = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    item = make_item("body", "hp_regen", 2.9)
    player = apply_with_item(tmp_path, item)

    assert player.hp_regen == base.hp_regen + 2


def test_vampire_affix_adds_points_per_hit(tmp_path):
    base = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    item = make_item("weapon", "vampire", 1.9)
    player = apply_with_item(tmp_path, item)

    assert player.vampire == base.vampire + 1


def test_magnet_affix_adds_radius_points(tmp_path):
    base = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    item = make_item("boots", "magnet", 4.9)
    player = apply_with_item(tmp_path, item)

    assert player.magnet_radius == base.magnet_radius + 4


def test_exp_gain_affix_adds_to_exp_boost(tmp_path):
    base = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    item = make_item("helmet", "exp_gain", 0.05)
    player = apply_with_item(tmp_path, item)

    assert abs(player.exp_boost - (base.exp_boost + 0.05)) < 1e-9


def test_coin_luck_affix_adds_coin_chance(tmp_path):
    player = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.item_equipped["barbarian"] = {
        "boots": make_item("boots", "coin_luck", 0.05)
    }
    game = make_game(player)
    base_coin_chance = LootSystem().drop_chances["coin"]
    apply_item_affixes(meta, game)

    assert abs(
        game.loot_manager.drop_chances["coin"] - (base_coin_chance + 0.05)
    ) < 1e-9


def test_no_equipment_keeps_player_stats(tmp_path):
    base = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())

    meta = MetaSave(str(tmp_path / "meta_save.json"))
    player = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    apply_item_affixes(meta, make_game(player))

    assert player.max_health == base.max_health
    assert player.health == base.health
    assert player.base_damage == base.base_damage
    assert player.critical_chance == base.critical_chance
    assert player.critical_damage == base.critical_damage
    assert player.speed == base.speed
    assert player.size_multiplier == base.size_multiplier
    assert player.cooldown_multiplier == base.cooldown_multiplier


def test_other_character_items_do_not_apply(tmp_path):
    base = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    item = make_item("body", "max_health", 10)
    player = apply_with_item(tmp_path, item, character_id="wizard")

    assert player.max_health == base.max_health


def test_two_items_affixes_stack(tmp_path):
    base = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.item_equipped["barbarian"] = {
        "body": make_item("body", "max_health", 10, uid=1),
        "boots": make_item("boots", "speed", 0.1, uid=2),
    }
    player = Player(x=100, y=100, evolution_manager=WeaponEvolutionManager())
    apply_item_affixes(meta, make_game(player))

    assert player.max_health == base.max_health + 10
    assert abs(player.speed - (base.speed + 0.1)) < 1e-9
