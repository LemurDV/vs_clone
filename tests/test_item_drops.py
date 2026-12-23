import json
from unittest.mock import patch

from entities.enemies import SlimeEnemy
from entities.enemy_rarity import ELITE_RARITIES, Rarity
from entities.loot.equipment_drop import EquipmentDrop
from game import Game
from meta.equipment import ARMOR_MATERIALS, EQUIPMENT_SLOT_IDS
from meta.items import roll_item
from meta.save import MetaSave
from settings import (
    ELITE_ITEM_DROPS_BY_TIER,
    EQUIPMENT_DROP_CHANCE_BY_TIER,
    ITEM_RARITIES,
    NORMAL_ITEM_RARITY_WEIGHTS_BY_TIER,
    SALVAGE_REWARDS,
)
from systems.loot_system import item_roll_for


_RARITY_COLORS = {rarity.id: rarity.color for rarity in ITEM_RARITIES}
_RARITY_NAMES = {rarity.id: rarity.name for rarity in ITEM_RARITIES}


def test_item_roll_for_normal_enemy():
    slime = SlimeEnemy(400, 300)

    # Дефолт - лёгкая сложность
    assert item_roll_for(slime) == (
        EQUIPMENT_DROP_CHANCE_BY_TIER[0],
        NORMAL_ITEM_RARITY_WEIGHTS_BY_TIER[0],
    )


def test_item_roll_for_normal_enemy_scales_with_tier():
    slime = SlimeEnemy(400, 300)

    for tier in range(1, 5):
        assert item_roll_for(slime, tier) == (
            EQUIPMENT_DROP_CHANCE_BY_TIER[tier - 1],
            NORMAL_ITEM_RARITY_WEIGHTS_BY_TIER[tier - 1],
        )
    # Кошмар: шанс в 2.5 раза выше лёгкой
    assert item_roll_for(slime, 4)[0] == 0.05


def test_item_roll_for_elite_by_drop_key():
    for tier in range(1, 5):
        for rarity in ELITE_RARITIES:
            slime = SlimeEnemy(400, 300)
            slime.apply_elite(rarity)

            assert item_roll_for(slime, tier) == ELITE_ITEM_DROPS_BY_TIER[
                tier - 1
            ][ELITE_RARITIES[rarity].drop_key]


def test_item_roll_for_unknown_elite_rarity_is_none():
    slime = SlimeEnemy(400, 300)
    # is_elite - свойство: достаточно подменить редкость на неизвестную
    slime.rarity = "unknown"

    assert item_roll_for(slime) is None


def test_normal_enemy_drops_item_by_chance():
    game = Game()
    slime = SlimeEnemy(400, 300)

    # Гарантируем выпадение: random.random() -> 0 всегда < шанса
    with patch("random.random", return_value=0.0):
        game.enemy_died(slime)

    drops = [
        item for item in game.loot_items if isinstance(item, EquipmentDrop)
    ]
    assert len(drops) == 1
    item = drops[0].item
    assert item.rarity in NORMAL_ITEM_RARITY_WEIGHTS_BY_TIER[0]
    assert item.slot_id in EQUIPMENT_SLOT_IDS


def test_normal_enemy_item_can_fail_to_drop():
    game = Game()
    slime = SlimeEnemy(400, 300)

    # random.random() -> 0.9 > шанса 0.02 - предмета нет
    with patch("random.random", return_value=0.9):
        game.enemy_died(slime)

    drops = [
        item for item in game.loot_items if isinstance(item, EquipmentDrop)
    ]
    assert not drops


def test_elite_item_rarity_follows_weights():
    for tier in range(1, 5):
        for drop_key, (_, weights) in ELITE_ITEM_DROPS_BY_TIER[tier - 1].items():
            game = Game(difficulty_tier=tier)
            slime = SlimeEnemy(400, 300)
            slime.apply_elite(Rarity(drop_key))
            game.loot_items.clear()

            with patch("random.random", return_value=0.0):
                game.enemy_died(slime)

            drops = [
                item for item in game.loot_items
                if isinstance(item, EquipmentDrop)
            ]
            assert len(drops) == 1, drop_key
            assert drops[0].item.rarity in weights, drop_key


def test_legendary_elite_drops_orange_item():
    # На Сложной легендарная элита первым весом роняет оранжевый предмет
    game = Game(difficulty_tier=3)
    slime = SlimeEnemy(400, 300)
    slime.apply_elite(Rarity.LEGENDARY)

    # random.random() -> 0: шанс пройден, взвешенный выбор берёт первый вес
    with patch("random.random", return_value=0.0):
        game.enemy_died(slime)

    drops = [
        item for item in game.loot_items if isinstance(item, EquipmentDrop)
    ]
    assert len(drops) == 1
    assert drops[0].item.rarity == "orange"


def test_equipment_pickup_goes_to_run_inventory():
    game = Game()
    item = roll_item("gloves", "blue", uid=1)

    EquipmentDrop(0, 0, item).apply(game.player, game)

    assert game.player.run_inventory == [item]
    notification = game.loot_notifications[-1]
    assert notification.text == "Перчатки [Синий]"
    assert notification.icon.get_size() == (20, 20)
    assert notification.color == _RARITY_COLORS["blue"]


def test_notification_text_uses_rarity_name():
    game = Game()
    item = roll_item("boots", "orange", uid=2)

    EquipmentDrop(0, 0, item).apply(game.player, game)

    notification = game.loot_notifications[-1]
    assert notification.text == f"Обувь [{_RARITY_NAMES['orange']}]"


def test_auto_salvage_pickup_converts_item_to_materials(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    meta.toggle_auto_salvage("blue")
    game = Game(meta_save=meta)
    item = roll_item("gloves", "blue", uid=4)

    EquipmentDrop(0, 0, item).apply(game.player, game)

    # Предмет не доходит до пула: сразу превращается в тряпки мета-банка
    assert game.player.run_inventory == []
    material_id, count = SALVAGE_REWARDS["blue"]
    assert meta.materials[material_id] == count
    notification = game.loot_notifications[-1]
    assert (
        notification.text
        == f"Разобрано: {ARMOR_MATERIALS[material_id].name} +{count}"
    )


def test_auto_salvage_settings_survive_save_and_reload(tmp_path):
    path = str(tmp_path / "meta_save.json")

    meta = MetaSave(path)
    meta.toggle_auto_salvage("white")
    meta.toggle_auto_salvage("orange")
    meta.toggle_auto_salvage("white")
    meta.save()
    assert MetaSave(path).auto_salvage == {"orange"}

    # Неизвестные редкости из сейва отбрасываются
    with open(path, encoding="utf-8") as file:
        data = json.load(file)
    data["auto_salvage"].append("rainbow")
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file)
    assert MetaSave(path).auto_salvage == {"orange"}


def test_run_items_are_banked(tmp_path):
    path = str(tmp_path / "meta_save.json")
    meta = MetaSave(path)
    item = roll_item("boots", "white", uid=3)

    meta.bank_items([item])
    meta.save()

    loaded = MetaSave(path)
    assert [saved.uid for saved in loaded.inventory] == [3]
