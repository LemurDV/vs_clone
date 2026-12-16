from unittest.mock import patch

from entities.enemy_rarity import ELITE_RARITIES, Rarity
from entities.loot.material_drop import MaterialDrop
from game import Game
from meta.equipment import RARITY_MATERIALS
from settings import (
    ELITE_PACK_MAX,
    ELITE_PACK_MIN,
    MINION_DAMAGE_RATIO,
    MINION_HEALTH_RATIO,
    MINION_SIZE_RATIO,
)


def test_spawn_elite_creates_pack():
    game = Game()
    manager = game.enemy_manager
    manager.enemies.clear()
    manager.spawn_elite(game.player)

    elites = [enemy for enemy in manager.enemies if enemy.is_elite]
    minions = [enemy for enemy in manager.enemies if not enemy.is_elite]

    assert len(elites) == 1
    assert ELITE_PACK_MIN <= len(minions) <= ELITE_PACK_MAX
    # Свита того же базового типа, что и предводитель
    assert all(
        type(minion) is type(elites[0]) for minion in minions
    )
    # Эскорт подкрашен цветом редкости предводителя
    assert all(
        minion.escort_color == ELITE_RARITIES[elites[0].rarity].color
        for minion in minions
    )


def test_minions_spawn_near_leader():
    game = Game()
    manager = game.enemy_manager
    manager.enemies.clear()
    manager.spawn_elite(game.player)

    leader = next(enemy for enemy in manager.enemies if enemy.is_elite)
    minions = [enemy for enemy in manager.enemies if not enemy.is_elite]

    assert all(minion.distance_to(leader) < 150 for minion in minions)


def test_minion_stats_between_mob_and_elite():
    game = Game()
    manager = game.enemy_manager
    manager.enemies.clear()
    manager.spawn_elite(game.player)

    leader = next(enemy for enemy in manager.enemies if enemy.is_elite)
    minion = next(enemy for enemy in manager.enemies if not enemy.is_elite)

    profile = ELITE_RARITIES[leader.rarity]
    base = type(minion)(0, 0)

    assert minion.health == int(
        base.health * profile.health_multiplier * MINION_HEALTH_RATIO
    )
    assert base.health < minion.health < leader.health
    assert minion.damage == int(
        base.damage * profile.damage_multiplier * MINION_DAMAGE_RATIO
    )
    # У редкой элиты 1.8 * 0.5 = 0.9 - миньон примерно как обычный моб
    assert minion.damage <= leader.damage


def test_minion_smaller_than_leader():
    game = Game()
    manager = game.enemy_manager
    manager.enemies.clear()
    manager.spawn_elite(game.player)

    leader = next(enemy for enemy in manager.enemies if enemy.is_elite)
    minion = next(enemy for enemy in manager.enemies if not enemy.is_elite)

    assert minion.rect.width == int(leader.rect.width * MINION_SIZE_RATIO)


def test_escort_minions_stand_until_aggro():
    game = Game()
    manager = game.enemy_manager
    manager.enemies.clear()
    manager.spawn_elite(game.player)

    leader = next(enemy for enemy in manager.enemies if enemy.is_elite)
    minions = [enemy for enemy in manager.enemies if not enemy.is_elite]
    spawn_positions = [(m.x, m.y) for m in minions]

    # Эскорт стоит на месте, пока игрок вне радиуса агрессии
    for minion in minions:
        minion.update(game)
    assert all(not minion.aggressive for minion in minions)
    assert [(m.x, m.y) for m in minions] == spawn_positions


def test_player_aggros_whole_pack_from_any_member():
    game = Game()
    manager = game.enemy_manager
    manager.enemies.clear()
    manager.spawn_elite(game.player)

    leader = next(enemy for enemy in manager.enemies if enemy.is_elite)
    minions = [enemy for enemy in manager.enemies if not enemy.is_elite]

    # Игрок подходит к миньону эскорта
    target = minions[0]
    player = game.player
    player.move(
        target.rect.centerx - 150 - player.rect.centerx,
        target.rect.centery - player.rect.centery,
    )
    target.update(game)

    # Агрится вся пачка: миньон, предводитель и остальные миньоны
    assert target.aggressive
    assert leader.aggressive
    assert all(minion.aggressive for minion in minions)


def test_leader_aggro_pulls_the_whole_pack():
    game = Game()
    manager = game.enemy_manager
    manager.enemies.clear()
    manager.spawn_elite(game.player)

    leader = next(enemy for enemy in manager.enemies if enemy.is_elite)
    minions = [enemy for enemy in manager.enemies if not enemy.is_elite]

    player = game.player
    player.move(
        leader.rect.centerx - 150 - player.rect.centerx,
        leader.rect.centery - player.rect.centery,
    )
    leader.update(game)

    assert leader.aggressive
    assert all(minion.aggressive for minion in minions)


def test_minion_is_not_elite():
    game = Game()
    manager = game.enemy_manager
    manager.enemies.clear()
    manager.spawn_elite(game.player)

    minions = [enemy for enemy in manager.enemies if not enemy.is_elite]

    assert all(minion.rarity is None for minion in minions)
    assert all(not minion.affixes for minion in minions)


def test_minion_drops_no_materials():
    game = Game()
    manager = game.enemy_manager
    manager.enemies.clear()
    manager.spawn_elite(game.player)

    minion = next(enemy for enemy in manager.enemies if not enemy.is_elite)
    minion.take_damage(10_000, game)

    drops = [
        item for item in game.loot_items if isinstance(item, MaterialDrop)
    ]
    assert not drops

    orbs = [
        item
        for item in game.loot_items
        if item.__class__.__name__ == "ExperienceOrb"
    ]
    assert len(orbs) == 1


def test_leader_drops_materials_minions_do_not():
    game = Game()
    manager = game.enemy_manager
    manager.enemies.clear()
    manager.spawn_elite(game.player)

    leader = next(enemy for enemy in manager.enemies if enemy.is_elite)
    # Гарантируем выпадение тряпок: random.random() -> 0 < шанса 0.7
    with patch("random.random", return_value=0.0):
        leader.take_damage(10_000, game)

    drops = [
        item for item in game.loot_items if isinstance(item, MaterialDrop)
    ]
    assert 1 <= len(drops) <= 2
    # Качество тряпок привязано к редкости предводителя
    expected = RARITY_MATERIALS[ELITE_RARITIES[leader.rarity].drop_key]
    assert all(drop.material.id == expected for drop in drops)
