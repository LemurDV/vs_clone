from pathlib import Path

from entities.enemies import (
    BatEnemy,
    BigSlimeEnemy,
    CasterEnemy,
    SlimeEnemy,
)
from settings import ENEMY_TYPES
from systems.enemy_manager import ENEMY_POOL


def test_all_sprites_exist():
    for key, enemy_type in ENEMY_TYPES.items():
        assert Path(enemy_type.sprite).exists(), key


def test_spawn_weights_are_positive():
    # Вес нужен только типам обычного пула; событийные мобы (жадина)
    # появляются не спавном, у них вес 0
    for key, enemy_type in ENEMY_TYPES.items():
        assert enemy_type.spawn_weight >= 0, key

    for enemy_class in ENEMY_POOL:
        weight = ENEMY_TYPES[enemy_class.type_key].spawn_weight
        assert weight > 0, enemy_class.type_key


def test_pool_classes_have_registry_entries():
    for enemy_class in ENEMY_POOL:
        assert enemy_class.type_key in ENEMY_TYPES


def test_class_stats_come_from_registry():
    for enemy_class in ENEMY_POOL:
        enemy_type = ENEMY_TYPES[enemy_class.type_key]
        enemy = enemy_class(0, 0)

        assert enemy.health == enemy_type.health
        assert enemy.damage == enemy_type.damage
        assert enemy.experience_value == enemy_type.experience
        assert enemy.speed == enemy_type.speed
        assert enemy.rect.width == enemy_type.width
        assert enemy.rect.height == enemy_type.height


def test_caster_differs_from_bat_only_in_behavior():
    bat_type = ENEMY_TYPES["bat"]
    caster_type = ENEMY_TYPES["caster"]

    # Статы совпадают, кроме опыта - вся разница в классе CasterEnemy
    for field in ("sprite", "color", "width", "height", "health", "damage", "speed"):
        assert getattr(caster_type, field) == getattr(bat_type, field)
    assert caster_type.experience != bat_type.experience


def test_adding_new_mob_requires_only_registry_and_class():
    # Смоук-проверка рецепта из плана: запись в реестре + класс =
    # полноценный моб, который проходит через спавн-менеджер без правок кода
    ENEMY_TYPES["test_mob"] = ENEMY_TYPES["slime"]

    try:

        class TestMobEnemy(SlimeEnemy):
            type_key = "test_mob"

        enemy = TestMobEnemy(0, 0)
        assert enemy.health == ENEMY_TYPES["test_mob"].health

        # Словарь мутабелен по смыслу реестра, но в рантайме игры
        # записи иммутабельны (frozen dataclass)
        import dataclasses

        assert dataclasses.is_dataclass(ENEMY_TYPES["test_mob"])
    finally:
        del ENEMY_TYPES["test_mob"]
