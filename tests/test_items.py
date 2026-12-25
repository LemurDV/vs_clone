import json

import pytest

from meta.items import (
    Item,
    ItemAffix,
    item_display_name,
    item_from_dict,
    item_to_dict,
    roll_item,
    roll_single_affix,
    sorted_affixes,
)
from meta.save import MetaSave
from settings.items import (
    AFFIX_POOLS,
    AFFIX_RANGES,
    ITEM_RARITIES,
    REROLL_COST,
    SALVAGE_REWARDS,
)


def test_affix_count_matches_rarity():
    # Дубликатов статов нет: если пул короче лимита редкости,
    # аффиксов столько, сколько статов в пуле (пулы расширятся позже)
    for slot_id, pool in AFFIX_POOLS.items():
        for rarity in ITEM_RARITIES:
            item = roll_item(slot_id, rarity.id)
            assert len(item.affixes) == min(rarity.affix_count, len(pool))


def test_stat_ids_unique():
    for slot_id in AFFIX_POOLS:
        for rarity in ITEM_RARITIES:
            item = roll_item(slot_id, rarity.id)
            stat_ids = [affix.stat_id for affix in item.affixes]
            assert len(set(stat_ids)) == len(stat_ids)


def test_sorted_affixes_orders_by_stat_order():
    # Порядок отображения: статы выстраиваются по STAT_ORDER
    item = Item(
        uid=1,
        slot_id="weapon",
        rarity="orange",
        affixes=(
            ItemAffix(stat_id="vampire", value=1),
            ItemAffix(stat_id="crit_chance", value=0.1),
            ItemAffix(stat_id="base_damage", value=7),
            ItemAffix(stat_id="attack_size", value=0.09),
        ),
    )
    assert [affix.stat_id for affix in sorted_affixes(item)] == [
        "base_damage",
        "crit_chance",
        "vampire",
        "attack_size",
    ]


def _slot_for_stat(stat_id: str) -> str:
    for slot_id, pool in AFFIX_POOLS.items():
        if stat_id in pool:
            return slot_id
    raise AssertionError(f"Стат не входит ни в один пул: {stat_id}")


def test_roll_values_within_ranges():
    # Для каждого стата и редкости роллим 200 предметов нужного слота:
    # все значения аффиксов внутри диапазона редкости
    for stat_id, ranges in AFFIX_RANGES.items():
        slot_id = _slot_for_stat(stat_id)
        for rarity, (low, high) in ranges.items():
            values = []
            for _ in range(200):
                item = roll_item(slot_id, rarity)
                values.extend(
                    affix.value
                    for affix in item.affixes
                    if affix.stat_id == stat_id
                )
            assert values
            assert min(values) >= low
            assert max(values) <= high


def test_uid_auto_generated_unique():
    first = roll_item("boots", "white")
    second = roll_item("boots", "white")
    assert first.uid >= 1
    assert first.uid != second.uid


def test_roll_item_explicit_uid():
    item = roll_item("body", "blue", uid=42)
    assert item.uid == 42


def test_roundtrip_to_dict_and_back():
    item = roll_item("gloves", "purple", uid=7)
    data = item_to_dict(item)
    assert data == {
        "uid": 7,
        "slot_id": "gloves",
        "rarity": "purple",
        "enchanted": None,
        "legendary_power": None,
        "affixes": [
            {"stat_id": affix.stat_id, "value": affix.value}
            for affix in item.affixes
        ],
    }
    restored = item_from_dict(data)
    assert restored == item


def test_item_from_dict_rejects_bad_data():
    good = item_to_dict(roll_item("gloves", "blue", uid=1))

    bad_slot = dict(good, slot_id="hat")
    with pytest.raises(KeyError):
        item_from_dict(bad_slot)

    bad_rarity = dict(good, rarity="green")
    with pytest.raises(KeyError):
        item_from_dict(bad_rarity)

    bad_stat = dict(good, affixes=[{"stat_id": "luck", "value": 0.5}])
    with pytest.raises(KeyError):
        item_from_dict(bad_stat)


def test_item_from_dict_accepts_stat_out_of_slot_pool():
    # Пулы правились: предмет со статом вне текущего пула слота грузится
    # (валидация только по глобальному списку статов)
    good = item_to_dict(roll_item("gloves", "blue", uid=1))
    legacy = dict(good, affixes=[{"stat_id": "max_health", "value": 10}])
    item = item_from_dict(legacy)

    assert item.affixes[0].stat_id == "max_health"


def test_roll_item_unknown_slot_and_rarity():
    with pytest.raises(KeyError):
        roll_item("hat", "white")
    with pytest.raises(KeyError):
        roll_item("gloves", "green")


def test_item_display_name():
    item = roll_item("gloves", "white")
    assert item_display_name(item) == "Перчатки"
    unknown = Item(uid=1, slot_id="hat", rarity="white", affixes=())
    assert item_display_name(unknown) == "hat"


# --- Персист предметов в MetaSave ---


def test_meta_save_bank_items_roundtrip(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    gloves = roll_item("gloves", "blue", uid=1)
    boots = roll_item("boots", "orange", uid=2)
    meta.bank_items([gloves, None, boots])
    meta.bank_items([gloves])
    meta.equip_item("barbarian", 1)
    meta.save()

    loaded = MetaSave(path)
    assert [item_to_dict(i) for i in loaded.inventory] == [
        item_to_dict(boots),
        item_to_dict(gloves),
    ]
    equipped = loaded.item_equipped["barbarian"]
    assert set(equipped) == {"gloves"}
    assert item_to_dict(equipped["gloves"]) == item_to_dict(gloves)


def test_meta_save_equip_swap_unequip(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    first = roll_item("gloves", "white", uid=1)
    second = roll_item("gloves", "purple", uid=2)
    meta.bank_items([first, second])

    assert meta.equip_item("barbarian", 1)
    assert [item.uid for item in meta.inventory] == [2]
    assert meta.equipped_item("barbarian", "gloves") == first

    # Второй предмет в тот же слот: первый возвращается в пул
    assert meta.equip_item("barbarian", 2)
    assert meta.equipped_item("barbarian", "gloves") == second
    assert [item.uid for item in meta.inventory] == [1]

    # Неизвестный uid - отказ
    assert not meta.equip_item("barbarian", 999)

    # Снятие возвращает предмет в пул
    assert meta.unequip_item("barbarian", "gloves")
    assert meta.equipped_item("barbarian", "gloves") is None
    assert [item.uid for item in meta.inventory] == [1, 2]
    assert not meta.unequip_item("barbarian", "gloves")


def test_meta_save_equip_item_goes_to_own_slot(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    gloves = roll_item("gloves", "blue", uid=5)
    meta.bank_items([gloves])

    assert meta.equip_item("barbarian", 5)
    assert set(meta.item_equipped["barbarian"]) == {"gloves"}
    assert meta.equipped_item("barbarian", "gloves") == gloves
    assert meta.equipped_item("barbarian", "helmet") is None


def test_meta_save_loads_legacy_equipment_key(tmp_path):
    path = str(tmp_path / "meta_save.json")
    with open(path, "w", encoding="utf-8") as file:
        json.dump({"equipment": {"barbarian": {"body": 3}}}, file)

    meta = MetaSave(path)
    assert meta.inventory == []
    assert meta.item_equipped == {}


def test_meta_save_skips_corrupted_inventory(tmp_path):
    path = str(tmp_path / "meta_save.json")
    good = item_to_dict(roll_item("helmet", "blue", uid=3))
    data = {
        "inventory": [
            good,
            dict(good, uid=4, affixes=[{"stat_id": "luck", "value": 1}]),
        ],
    }
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file)

    meta = MetaSave(path)
    assert [item.uid for item in meta.inventory] == [3]


def test_meta_save_load_seeds_uid_counter(tmp_path):
    # После загрузки сейва новые предметы не пересекаются по uid
    # с сохранёнными
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    meta.bank_items(
        [roll_item("gloves", "white", uid=100), roll_item("boots", "blue", uid=101)]
    )
    meta.equip_item("barbarian", 101)
    meta.save()

    loaded = MetaSave(path)
    fresh = roll_item("helmet", "white")
    loaded_uids = {item.uid for item in loaded.inventory}
    loaded_uids.update(
        item.uid
        for slots in loaded.item_equipped.values()
        for item in slots.values()
    )
    assert fresh.uid > 101
    assert fresh.uid not in loaded_uids


def test_meta_save_skips_corrupted_equipped_structure(tmp_path):
    path = str(tmp_path / "meta_save.json")
    item = item_to_dict(roll_item("gloves", "white", uid=9))
    data = {
        "equipped_items": {
            "barbarian": {"gloves": item},
            "rogue": ["не", "словарь"],
        },
    }
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file)
    meta = MetaSave(path)
    assert set(meta.item_equipped) == {"barbarian"}

    broken = {"equipped_items": ["не", "словарь"]}
    broken_path = str(tmp_path / "broken.json")
    with open(broken_path, "w", encoding="utf-8") as file:
        json.dump(broken, file)
    meta = MetaSave(broken_path)
    assert meta.item_equipped == {}


# --- Разбор предметов на материалы ---


def test_salvage_credits_materials_per_rarity(tmp_path):
    # Разбор начисляет материалы ровно по SALVAGE_REWARDS для каждой редкости
    for rarity_id, (material_id, count) in SALVAGE_REWARDS.items():
        meta = MetaSave(str(tmp_path / f"{rarity_id}.json"))
        item = roll_item("gloves", rarity_id, uid=1)
        meta.bank_items([item])
        assert meta.salvage_item(1)
        assert meta.materials.get(material_id, 0) == count


def test_salvage_removes_item_from_pool(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    item = roll_item("boots", "purple", uid=3)
    meta.bank_items([item])

    assert meta.salvage_item(3)
    assert [pool.uid for pool in meta.inventory] == []
    # Повторный разбор того же uid - отказ
    assert not meta.salvage_item(3)


def test_salvage_unknown_uid_keeps_materials(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    meta.materials["scraps_rare"] = 5
    assert not meta.salvage_item(999)
    assert meta.materials["scraps_rare"] == 5


def test_salvage_equipped_item_impossible(tmp_path):
    # Надетый предмет не в пуле инвентаря, поэтому разбору не поддаётся
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    item = roll_item("helmet", "orange", uid=4)
    meta.bank_items([item])
    meta.equip_item("barbarian", 4)
    meta.inventory.clear()

    assert not meta.salvage_item(4)
    assert meta.materials == {}
    assert meta.equipped_item("barbarian", "helmet") == item


def test_salvaged_materials_survive_save_load(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    meta.bank_items([roll_item("gloves", "white", uid=1)])
    assert meta.salvage_item(1)
    meta.save()

    loaded = MetaSave(path)
    assert loaded.materials["scraps_common"] == 1


# --- Реролл одного аффикса предмета ---


def test_reroll_affix_replaces_one_and_keeps_identity(tmp_path):
    import random

    meta = MetaSave(str(tmp_path / "meta_save.json"))
    item = roll_item("gloves", "blue", uid=7)
    meta.bank_items([item])
    meta.materials["scraps_rare"] = 10

    # Засеянный ролл: реролл первого аффикса внутри метода выдаёт ровно
    # тот же новый аффикс, что и контрольный roll_single_affix
    random.seed(123)
    stat_id = item.affixes[0].stat_id
    frozen = item.affixes[1]
    assert meta.reroll_affix(7, stat_id)
    random.seed(123)
    replacement = roll_single_affix("gloves", "blue", (frozen.stat_id,))

    rerolled = meta.inventory[0]
    assert rerolled.uid == 7
    assert rerolled.slot_id == "gloves"
    assert rerolled.rarity == "blue"
    # Реролл зачаровывает слот аффикса (D3): зачарован стат этого слота,
    # остальные заперты
    assert rerolled.enchanted == rerolled.affixes[0].stat_id
    # Менялся ровно один аффикс, остальные заморожены
    assert len(rerolled.affixes) == len(item.affixes)
    assert rerolled.affixes[1] == frozen
    assert rerolled.affixes[0].stat_id == replacement.stat_id
    assert rerolled.affixes[0].value == replacement.value
    # Новый стат не совпал с прочими аффиксами предмета
    other_stats = {affix.stat_id for affix in item.affixes[1:]}
    assert rerolled.affixes[0].stat_id not in other_stats
    # Старый предмет заменён, а не дополнен
    assert len(meta.inventory) == 1


def test_reroll_locks_other_affixes_but_not_enchanted(tmp_path):
    import random

    meta = MetaSave(str(tmp_path / "meta_save.json"))
    item = roll_item("gloves", "purple", uid=1)
    meta.bank_items([item])
    meta.materials["scraps_epic"] = 100

    # Первый реролл: зачаровывает слот первого аффикса
    enchanted_stat = item.affixes[0].stat_id
    random.seed(5)
    assert meta.reroll_affix(1, enchanted_stat)
    enchanted_item = meta.inventory[0]
    assert enchanted_item.enchanted is not None
    assert enchanted_item.enchanted in (
        affix.stat_id for affix in enchanted_item.affixes
    )

    # Прочие аффиксы заперты навсегда: реролл другого стата - отказ
    locked_stat = enchanted_item.affixes[1].stat_id
    materials_before = meta.materials["scraps_epic"]
    assert not meta.reroll_affix(1, locked_stat)
    assert meta.inventory[0] == enchanted_item
    assert meta.materials["scraps_epic"] == materials_before

    # Зачарованный стат можно крутить дальше сколько угодно
    random.seed(6)
    assert meta.reroll_affix(1, enchanted_item.enchanted)
    again = meta.inventory[0]
    assert again.enchanted in (affix.stat_id for affix in again.affixes)
    # Запертые аффиксы не тронулись
    locked_before = [
        affix
        for affix in enchanted_item.affixes
        if affix.stat_id != enchanted_item.enchanted
    ]
    locked_after = [
        affix
        for affix in again.affixes
        if affix.stat_id != again.enchanted
    ]
    assert locked_after == locked_before


def test_enchanted_stat_survives_save_load(tmp_path):
    import random

    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    meta.bank_items([roll_item("gloves", "blue", uid=5)])
    meta.materials["scraps_rare"] = 10
    stat_id = meta.inventory[0].affixes[0].stat_id
    random.seed(1)
    assert meta.reroll_affix(5, stat_id)
    enchanted = meta.inventory[0].enchanted
    meta.save()

    loaded = MetaSave(path)
    assert loaded.inventory[0].enchanted == enchanted


def test_item_without_reroll_roundtrip_keeps_no_enchantment(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    item = roll_item("gloves", "white", uid=9)
    meta.bank_items([item])
    meta.save()

    loaded = MetaSave(path)
    assert loaded.inventory[0] == item
    assert loaded.inventory[0].enchanted is None


def test_reroll_affix_deducts_cost(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    item = roll_item("gloves", "blue", uid=1)
    meta.bank_items([item])
    meta.materials["scraps_rare"] = 10

    assert meta.reroll_affix(1, item.affixes[0].stat_id)
    material_id, count = REROLL_COST[item.rarity]
    assert meta.materials[material_id] == 10 - count


def test_reroll_affix_without_materials_fails(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    item = roll_item("gloves", "purple", uid=1)
    meta.bank_items([item])

    before = meta.inventory[0]
    assert not meta.reroll_affix(1, item.affixes[0].stat_id)
    # Предмет не тронут, материалы не ушли в минус
    assert meta.inventory[0] == before
    assert meta.materials.get("scraps_epic", 0) == 0


def test_reroll_affix_unknown_stat_fails(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    item = roll_item("gloves", "blue", uid=1)
    meta.bank_items([item])
    meta.materials["scraps_rare"] = 10

    # Стата нет на предмете: отказ без списания и без изменений
    assert not meta.reroll_affix(1, "max_health")
    assert meta.inventory[0] == item
    assert meta.materials["scraps_rare"] == 10


def test_reroll_affix_unknown_uid_and_equipped_fail(tmp_path):
    meta = MetaSave(str(tmp_path / "meta_save.json"))
    item = roll_item("boots", "white", uid=2)
    meta.bank_items([item])
    meta.equip_item("barbarian", 2)
    meta.inventory.clear()
    meta.materials["scraps_common"] = 100

    assert not meta.reroll_affix(2, item.affixes[0].stat_id)
    assert not meta.reroll_affix(999, "max_health")
    # Надетый предмет остался на месте, тряпки не списаны
    assert meta.equipped_item("barbarian", "boots") is item
    assert meta.materials["scraps_common"] == 100


def test_rerolled_affix_survives_save_load(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    item = roll_item("gloves", "blue", uid=5)
    meta.bank_items([item])
    meta.materials["scraps_rare"] = 3
    assert meta.reroll_affix(5, item.affixes[0].stat_id)
    meta.save()

    loaded = MetaSave(path)
    assert loaded.inventory[0].uid == 5
    assert loaded.materials["scraps_rare"] == 3 - REROLL_COST["blue"][1]
