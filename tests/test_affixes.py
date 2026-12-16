import pygame

from entities.enemies import SlimeEnemy
from entities.enemy_affixes import (
    AFFIX_POOL,
    Affix,
    FireAffix,
    MortarAffix,
    ReflectAffix,
    SummonerAffix,
    TeleporterAffix,
    pick_affixes,
)
from entities.enemy_rarity import ELITE_RARITIES, Rarity
from game import Game
from settings import (
    AFFIX_REFLECT_RATIO,
    AFFIX_SUMMON_SPREAD,
    AFFIX_TELEPORT_MAX_DISTANCE,
    AFFIX_TELEPORT_MIN_DISTANCE,
    MINION_HEALTH_RATIO,
)


def test_teleporter_pulls_aggressive_elite_to_player():
    game = Game()
    player = game.player
    slime = SlimeEnemy(player.rect.centerx + 1000, player.rect.centery)
    slime.rarity = Rarity.RARE  # агрессия элиты: стоит, пока не агрится
    teleporter = TeleporterAffix()
    slime.affixes = [teleporter]
    teleporter.on_attach(slime)

    slime.update(game)  # не агрится - стоит на месте
    assert (slime.x, slime.y) == (
        player.rect.centerx + 1000,
        player.rect.centery,
    )

    slime.aggressive = True
    teleporter.last_teleport = pygame.time.get_ticks() - 10_000
    slime.update(game)

    distance = slime.distance_to(player)
    # Допуск ±1: после телепорта враг успевает сделать шаг преследования,
    # плюс округление координат rect до целых
    assert (
        AFFIX_TELEPORT_MIN_DISTANCE - 1
        <= distance
        <= AFFIX_TELEPORT_MAX_DISTANCE + 1
    )


def test_teleporter_waits_for_interval():
    game = Game()
    player = game.player
    slime = SlimeEnemy(player.rect.centerx + 1000, player.rect.centery)
    slime.rarity = Rarity.RARE
    slime.aggressive = True
    teleporter = TeleporterAffix()
    slime.affixes = [teleporter]
    teleporter.on_attach(slime)

    slime.update(game)  # интервал не прошёл - только преследование
    assert slime.distance_to(player) > AFFIX_TELEPORT_MAX_DISTANCE


def test_mortar_shoots_only_when_aggressive():
    game = Game()
    game.enemy_projectiles.clear()
    slime = SlimeEnemy(400, 300)
    slime.rarity = Rarity.RARE
    mortar = MortarAffix()
    slime.affixes = [mortar]
    mortar.on_attach(slime)

    slime.update(game)
    assert not game.enemy_projectiles  # не агрится - не стреляет

    slime.aggressive = True
    mortar.last_shot = pygame.time.get_ticks() - 10_000
    slime.update(game)

    assert len(game.enemy_projectiles) == 1
    projectile = game.enemy_projectiles[0]
    assert projectile.damage == slime.damage
    # Медленный снаряд: половина скорости обычного вражеского
    assert projectile.speed < 4


def test_reflect_returns_part_of_damage():
    game = Game()
    slime = SlimeEnemy(400, 300)
    slime.affixes = [ReflectAffix()]

    health_before = game.player.health
    slime.take_damage(100, game)

    assert game.player.health == health_before - int(100 * AFFIX_REFLECT_RATIO)


def test_reflect_skips_zero_damage():
    game = Game()
    slime = SlimeEnemy(400, 300)
    slime.affixes = [ReflectAffix()]

    health_before = game.player.health
    slime.take_damage(0, game)

    assert game.player.health == health_before


def test_base_affix_take_damage_is_noop():
    game = Game()
    slime = SlimeEnemy(400, 300)
    slime.affixes = [Affix()]  # базовый аффикс без поведения

    health_before = game.player.health
    slime.take_damage(100, game)

    assert game.player.health == health_before


def test_summoner_spawns_escorted_minions():
    game = Game()
    game.enemy_manager.enemies.clear()
    slime = SlimeEnemy(400, 300)
    slime.rarity = Rarity.EPIC
    summoner = SummonerAffix()
    summoner.last_summon = pygame.time.get_ticks() - 10_000
    slime.affixes = [summoner]

    slime.update(game)

    minions = game.enemy_manager.enemies
    assert len(minions) == 1
    minion = minions[0]
    assert not minion.is_elite

    # Свита усиленная: доля множителей редкости призывателя
    base = type(minion)(0, 0)
    profile = ELITE_RARITIES[Rarity.EPIC]
    assert minion.health == int(
        base.health * profile.health_multiplier * MINION_HEALTH_RATIO
    )
    # Подкрашена цветом редкости призывателя и стоит рядом с ним
    assert minion.escort_color == profile.color
    assert minion.distance_to(slime) <= AFFIX_SUMMON_SPREAD * 2**0.5 + 2


def test_summoner_minion_draw_does_not_crash():
    game = Game()
    game.enemy_manager.enemies.clear()
    slime = SlimeEnemy(400, 300)
    slime.rarity = Rarity.RARE
    summoner = SummonerAffix()
    summoner.last_summon = pygame.time.get_ticks() - 10_000
    slime.affixes = [summoner]

    slime.update(game)
    game.enemy_manager.refresh_active()
    game.enemy_manager.rebuild_grid()

    game.draw()


def test_summoned_minions_stand_and_aggro_with_pack():
    game = Game()
    game.enemy_manager.enemies.clear()
    player = game.player
    slime = SlimeEnemy(player.rect.centerx + 1000, player.rect.centery)
    slime.rarity = Rarity.RARE
    summoner = SummonerAffix()
    summoner.last_summon = pygame.time.get_ticks() - 10_000
    slime.affixes = [summoner]
    # В игре призыватель живёт в списке врагов менеджера
    game.enemy_manager.enemies.append(slime)

    slime.update(game)
    minion = next(
        enemy for enemy in game.enemy_manager.enemies if not enemy.is_elite
    )

    # Свита стоит, пока игрок вне радиуса агрессии
    minion.update(game)
    assert not minion.aggressive

    # Игрок подошёл к свите - агрится вся пачка, включая призывателя
    player.move(
        minion.rect.centerx - 150 - player.rect.centerx,
        minion.rect.centery - player.rect.centery,
    )
    minion.update(game)
    assert minion.aggressive
    assert slime.aggressive


def test_pick_affixes_variety():
    # Пул из 6 аффиксов: легендарка больше не получает всегда один и тот же набор
    samples = {frozenset(map(type, pick_affixes(3))) for _ in range(30)}
    assert len(samples) > 1
    assert all(len(sample) == 3 for sample in samples)
    assert all(
        affix_class in AFFIX_POOL
        for sample in samples
        for affix_class in sample
    )


def test_display_name_composed_from_affixes():
    slime = SlimeEnemy(0, 0)
    assert slime.display_name == "Слизень"  # обычный моб - только тип

    slime.apply_elite(Rarity.RARE)
    slime.affixes = [FireAffix(), TeleporterAffix()]
    assert slime.display_name == "Огненный-Телепортатор Слизень"


def test_hud_draws_elite_display_name():
    game = Game()
    game.enemy_manager.enemies.clear()
    slime = SlimeEnemy(400, 300)
    slime.apply_elite(Rarity.RARE)
    slime.affixes = [FireAffix()]
    slime.aggressive = True
    game.enemy_manager.enemies.append(slime)

    game.hud.draw_ui()  # не должно падать

    # Не-элитная агрессия не рисует полоску (полоска только для элит)
    slime.rarity = None
    game.hud.draw_ui()
