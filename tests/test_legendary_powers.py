import pytest

from meta.characters import CHARACTERS
from meta.items import (
    Item,
    item_from_dict,
    item_to_dict,
    roll_item,
)
from meta.save import MetaSave
from settings.items import ITEM_RARITY_IDS
from settings.legendary_powers import (
    LEGENDARY_POWER_IDS,
    LEGENDARY_POWER_POOLS,
)


def _legendary_item(slot_id: str, power_id: str, uid: int) -> Item:
    return Item(
        uid=uid,
        slot_id=slot_id,
        rarity="orange",
        affixes=(),
        legendary_power=power_id,
    )


def test_pools_match_registry():
    # Каждый эффект лежит в пуле своего слота, а все пулы непусты
    for power_id in LEGENDARY_POWER_IDS:
        pools = [
            slot_id
            for slot_id, pool in LEGENDARY_POWER_POOLS.items()
            if power_id in pool
        ]
        assert pools == [slot_id for slot_id in pools]
    for slot_id, pool in LEGENDARY_POWER_POOLS.items():
        assert pool


def test_roll_legendary_only_on_orange(monkeypatch):
    monkeypatch.setattr("meta.items.LEGENDARY_POWER_CHANCE", 1.0)
    assert roll_item("weapon", "white").legendary_power is None
    assert roll_item("weapon", "blue").legendary_power is None
    assert roll_item("weapon", "purple").legendary_power is None


def test_roll_legendary_chance(monkeypatch):
    # Шанс 0 - легендарок нет; шанс 1 - всегда есть и из пула слота
    monkeypatch.setattr("meta.items.LEGENDARY_POWER_CHANCE", 0.0)
    assert roll_item("weapon", "orange").legendary_power is None

    monkeypatch.setattr("meta.items.LEGENDARY_POWER_CHANCE", 1.0)
    for _ in range(20):
        item = roll_item("weapon", "orange")
        assert item.legendary_power in LEGENDARY_POWER_POOLS["weapon"]
    # Все 8 слотов имеют легендарки: ролл всегда из пула своего слота
    item = roll_item("shoulders", "orange")
    assert item.legendary_power in LEGENDARY_POWER_POOLS["shoulders"]


def test_roundtrip_with_legendary(monkeypatch):
    monkeypatch.setattr("meta.items.LEGENDARY_POWER_CHANCE", 1.0)
    item = roll_item("weapon", "orange", uid=99)
    assert item.legendary_power is not None
    data = item_to_dict(item)
    assert data["legendary_power"] == item.legendary_power
    assert item_from_dict(data) == item


def test_from_dict_without_field_loads_old_save():
    data = item_to_dict(roll_item("boots", "white", uid=1))
    data.pop("legendary_power")
    restored = item_from_dict(data)
    assert restored.legendary_power is None


def test_from_dict_rejects_bad_legendary():
    data = item_to_dict(roll_item("weapon", "orange", uid=1))
    data["legendary_power"] = "unknown_power"
    with pytest.raises(KeyError):
        item_from_dict(data)

    # Легендарка другого слота - тоже отказ
    helmet = item_to_dict(roll_item("helmet", "orange", uid=2))
    helmet["legendary_power"] = "giant_hunter"
    with pytest.raises(KeyError):
        item_from_dict(helmet)


def test_all_rarities_known_for_rolls():
    # Санкция на случай, если редкости переименуют: легендарка катится
    # только по id "orange"
    assert "orange" in ITEM_RARITY_IDS


def test_duplicate_power_rejected(tmp_path):
    """D3-правило: лимита по количеству нет, но свойство уникально"""
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    character_id = CHARACTERS[0].id

    # Свойство в чужом слоте: дубль отклоняется
    bracers = _legendary_item("bracers", "life_pulse", uid=1)
    body = _legendary_item("body", "life_pulse", uid=2)
    meta.bank_items([bracers, body])
    assert meta.equip_item(character_id, 1)
    assert not meta.equip_item(character_id, 2)
    assert meta.equipped_item(character_id, "body") is None

    # Свап легендарки в её собственном слоте разрешён
    replacement = _legendary_item("bracers", "overflow", uid=3)
    meta.bank_items([replacement])
    assert meta.equip_item(character_id, 3)
    assert meta.equipped_item(character_id, "bracers").legendary_power == (
        "overflow"
    )

    # Свойство в своём слоте (свап той же легендарки) - тоже ок
    same = _legendary_item("bracers", "overflow", uid=4)
    meta.bank_items([same])
    assert meta.equip_item(character_id, 4)


def test_equip_all_eight_powers(tmp_path):
    """Регресс на «лимита нет»: свойства на всех 8 слотах надеваются"""
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    character_id = CHARACTERS[0].id

    powers = (
        ("weapon", "double_tick"),
        ("helmet", "snowball"),
        ("body", "phoenix"),
        ("gloves", "glass_cannon"),
        ("bracers", "life_pulse"),
        ("legs", "heal_might"),
        ("boots", "corpse_burst"),
        ("shoulders", "rotten_lungs"),
    )
    items = [
        _legendary_item(slot_id, power_id, uid=i + 1)
        for i, (slot_id, power_id) in enumerate(powers)
    ]
    meta.bank_items(items)
    for i, (slot_id, _power_id) in enumerate(powers):
        assert meta.equip_item(character_id, i + 1)
        equipped = meta.equipped_item(character_id, slot_id)
        assert equipped.legendary_power == powers[i][1]
    assert meta.legendary_count(character_id) == 8


def test_hp_build_core_five_pieces(tmp_path):
    """Ядро ХП-жирка: 5 свойств в 5 разных слотах надеваются вместе"""
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    character_id = CHARACTERS[0].id

    core = (
        ("bracers", "life_pulse"),
        ("helmet", "regen_haste"),
        ("body", "gold_heal"),
        ("legs", "muscle_mass"),
        ("shoulders", "heal_might"),
    )
    meta.bank_items(
        [
            _legendary_item(slot_id, power_id, uid=i + 1)
            for i, (slot_id, power_id) in enumerate(core)
        ]
    )
    for i, (slot_id, power_id) in enumerate(core):
        assert meta.equip_item(character_id, i + 1)
        assert meta.equipped_item(character_id, slot_id).legendary_power == (
            power_id
        )
    assert meta.legendary_count(character_id) == 5


def test_dot_build_core_five_pieces(tmp_path):
    """Ядро дот-стакера: 5 свойств в 5 разных слотах надеваются вместе"""
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    character_id = CHARACTERS[0].id

    core = (
        ("weapon", "double_tick"),
        ("gloves", "dot_nest"),
        ("shoulders", "rotten_lungs"),
        ("helmet", "toxic_shock"),
        ("boots", "corpse_burst"),
    )
    meta.bank_items(
        [
            _legendary_item(slot_id, power_id, uid=i + 1)
            for i, (slot_id, power_id) in enumerate(core)
        ]
    )
    for i, (slot_id, power_id) in enumerate(core):
        assert meta.equip_item(character_id, i + 1)
        assert meta.equipped_item(character_id, slot_id).legendary_power == (
            power_id
        )
    assert meta.legendary_count(character_id) == 5


def test_equip_limit_not_triggered_by_normal_items(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    character_id = CHARACTERS[0].id
    for uid, slot in ((10, "helmet"), (11, "body"), (12, "boots")):
        meta.bank_items(
            [Item(uid=uid, slot_id=slot, rarity="orange", affixes=())]
        )
        assert meta.equip_item(character_id, uid)
    assert meta.legendary_count(character_id) == 0


def test_reroll_preserves_legendary(monkeypatch, tmp_path):
    monkeypatch.setattr("meta.items.LEGENDARY_POWER_CHANCE", 1.0)
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    character_id = CHARACTERS[0].id
    item = roll_item("weapon", "orange", uid=5)
    meta.bank_items([item])
    meta.equip_item(character_id, 5)
    meta.unequip_item(character_id, "weapon")

    stat_id = item.affixes[0].stat_id
    meta.materials["scraps_legendary"] = 100
    assert meta.reroll_affix(5, stat_id)
    rerolled = next(
        stored for stored in meta.inventory if stored.uid == 5
    )
    assert rerolled.legendary_power == item.legendary_power
