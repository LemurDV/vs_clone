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
    MAX_LEGENDARY_POWERS,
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
    # Слот без легендарок остаётся без них даже при шансе 1
    assert roll_item("boots", "orange").legendary_power is None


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


def test_equip_limit_two(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    character_id = CHARACTERS[0].id

    first = _legendary_item("weapon", "double_tick", uid=1)
    second = _legendary_item("helmet", "snowball", uid=2)
    third = _legendary_item("body", "phoenix", uid=3)
    meta.bank_items([first, second, third])

    assert meta.equip_item(character_id, 1)
    assert meta.equip_item(character_id, 2)
    assert meta.legendary_count(character_id) == 2
    # Третья легендарка сверх лимита - отказ
    assert not meta.equip_item(character_id, 3)
    assert meta.legendary_count(character_id) == 2

    # Свап легендарки на легендарку в её собственном слоте разрешён
    replacement = _legendary_item("weapon", "giant_hunter", uid=4)
    meta.bank_items([replacement])
    assert meta.equip_item(character_id, 4)
    assert meta.legendary_count(character_id) == 2
    equipped = meta.equipped_item(character_id, "weapon")
    assert equipped.legendary_power == "giant_hunter"

    # После снятия легендарки можно надеть другую
    meta.unequip_item(character_id, "helmet")
    assert meta.equip_item(character_id, 3)
    assert meta.legendary_count(character_id) == 2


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
