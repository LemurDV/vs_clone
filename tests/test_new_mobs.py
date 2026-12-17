from entities.enemies import (
    GhostEnemy,
    MimicChestEnemy,
    SkeletonArcherEnemy,
    SkeletonEnemy,
    SkeletonKnightEnemy,
    SlimeEnemy,
    ZombieEnemy,
)
from game import Game
from settings import ENEMY_TYPES


def test_new_mobs_in_registry_and_pool():
    new_keys = (
        "zombie",
        "skeleton",
        "skeleton_archer",
        "skeleton_knight",
        "ghost",
        "mimic_chest",
    )
    for key in new_keys:
        assert key in ENEMY_TYPES


def test_zombie_is_slow_tank():
    slime = SlimeEnemy(0, 0)
    zombie = ZombieEnemy(0, 0)

    assert zombie.health > slime.health
    assert zombie.damage > slime.damage
    assert zombie.speed < slime.speed


def test_skeleton_knight_is_tankier_than_zombie():
    zombie = ZombieEnemy(0, 0)
    knight = SkeletonKnightEnemy(0, 0)

    assert knight.health > zombie.health
    assert knight.damage > zombie.damage


def test_ghost_is_fast_but_frail():
    slime = SlimeEnemy(0, 0)
    ghost = GhostEnemy(0, 0)

    assert ghost.speed > slime.speed
    assert ghost.health < slime.health


def test_mimic_is_rare_and_rewarding():
    mimic = MimicChestEnemy(0, 0)
    mimic_type = ENEMY_TYPES["mimic_chest"]
    slime_type = ENEMY_TYPES["slime"]

    assert mimic.health > SlimeEnemy(0, 0).health * 2
    assert mimic_type.experience > slime_type.experience * 10
    assert mimic_type.spawn_weight < slime_type.spawn_weight / 10


def test_skeleton_archer_shoots_like_caster():
    game = Game()
    archer = SkeletonArcherEnemy(0, 0)

    assert archer.shoot_range > 0
    assert archer.shoot_cooldown > 0
    assert archer.health == ENEMY_TYPES["skeleton_archer"].health


def test_skeleton_is_weaker_than_knight():
    skeleton = SkeletonEnemy(0, 0)
    knight = SkeletonKnightEnemy(0, 0)

    assert skeleton.health < knight.health
    assert skeleton.damage < knight.damage
