from unittest.mock import patch

import pygame

from entities.enemies import MimicChestEnemy, SlimeEnemy
from entities.enemy_affixes import FireAffix, SummonerAffix, SwiftAffix
from entities.enemy_rarity import ELITE_RARITIES, Rarity
from game import Game
from settings import (
    AFFIX_FIRE_DAMAGE,
    AFFIX_SWIFT_MAX_SPEED_BONUS,
    DEBUG_ELITE_ARROW_RADIUS,
    DIFFICULTY_TIER_DAMAGE_BONUS,
    DIFFICULTY_TIER_HEALTH_BONUS,
    DIFFICULTY_TIER_INTERVAL,
    ELITE_DESPAWN_DISTANCE,
    ELITE_EPIC_WEIGHT_RISE,
    ELITE_LEGENDARY_WEIGHT_RISE,
    ELITE_MAX_ON_MAP,
    ELITE_PACK_MAX,
    ELITE_PACK_MIN,
    ELITE_RARE_WEIGHT_DROP,
    ELITE_RARE_WEIGHT_FLOOR,
    ELITE_SPAWN_INTERVAL,
    ENEMY_TYPES,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from systems.enemy_manager import ENEMY_POOL


def test_difficulty_tick_does_not_spawn_extra_enemies():
    game = Game()
    manager = game.enemy_manager
    manager.start_time = pygame.time.get_ticks() - 120_000  # 2 минуты назад

    game.enemy_manager.spawn_enemy(
        current_level=game.player.level, player=game.player
    )

    assert manager.elapsed_minutes == 2
    # Один спавн - один враг: ежеминутного босса больше нет
    assert len(manager.enemies) == 1


def test_try_spawn_elite_respects_interval():
    game = Game()
    manager = game.enemy_manager
    now = pygame.time.get_ticks()

    manager.try_spawn_elite(game.player, now)
    assert not manager.enemies  # только что инициализирован таймер

    manager.try_spawn_elite(game.player, now + ELITE_SPAWN_INTERVAL + 1)
    elites = [enemy for enemy in manager.enemies if enemy.is_elite]
    assert len(elites) == 1
    # Спавнится пак: предводитель + свита 2-4 миньона
    assert (
        ELITE_PACK_MIN + 1 <= len(manager.enemies) <= ELITE_PACK_MAX + 1
    )

    count_before = len(manager.enemies)
    manager.try_spawn_elite(game.player, now + ELITE_SPAWN_INTERVAL + 2)
    assert len(manager.enemies) == count_before  # интервал ещё не прошёл


def test_elite_stats_scale_by_rarity():
    game = Game()
    manager = game.enemy_manager

    manager.spawn_elite(game.player)
    elite = next(enemy for enemy in manager.enemies if enemy.is_elite)

    profile = ELITE_RARITIES[elite.rarity]
    base = type(elite)(0, 0)

    assert elite.rarity in ELITE_RARITIES
    assert elite.health == int(base.health * profile.health_multiplier), (
        f"{elite.rarity}: {elite.health}"
    )
    assert elite.damage == int(base.damage * profile.damage_multiplier)
    assert elite.experience_value == int(
        base.experience_value * profile.experience_multiplier
    )


def test_elites_capped_on_map():
    game = Game()
    manager = game.enemy_manager
    now = pygame.time.get_ticks()

    for i in range(ELITE_MAX_ON_MAP + 3):
        manager.try_spawn_elite(
            game.player, now + i * (ELITE_SPAWN_INTERVAL + 1)
        )

    elites = [enemy for enemy in manager.enemies if enemy.is_elite]
    assert len(elites) == ELITE_MAX_ON_MAP


def test_elite_aura_draw_does_not_crash():
    game = Game()
    game.enemy_manager.spawn_elite(game.player)
    game.enemy_manager.refresh_active()
    game.enemy_manager.rebuild_grid()

    game.draw()


def test_elite_hud_bar_draws_name_and_health():
    game = Game()
    manager = game.enemy_manager
    manager.enemies.clear()
    manager.spawn_elite(game.player)
    elite = manager.enemies[0]
    elite.aggressive = True

    game.hud.draw_ui()  # не должно падать

    # Без агрессивной элиты полоска не рисуется (просто не падает)
    elite.aggressive = False
    game.hud.draw_ui()


def test_elite_arrow_points_to_nearest_elite():
    game = Game()
    manager = game.enemy_manager
    manager.enemies.clear()
    game.hud.draw_ui()  # без элит стрелки нет - просто не падает

    player = game.player
    rare = SlimeEnemy(player.rect.centerx + 600, player.rect.centery)
    rare.apply_elite(Rarity.RARE)
    far = SlimeEnemy(player.rect.centerx + 2000, player.rect.centery)
    far.apply_elite(Rarity.EPIC)
    manager.enemies.extend((rare, far))

    surface = pygame.display.get_surface()
    game.hud.draw_ui()

    # Стрелка смотрит на ближайшую элиту (синяя, справа от игрока):
    # пиксель у кончика на линии центр экрана -> элита в цвете редкости
    tip = (SCREEN_WIDTH // 2 + DEBUG_ELITE_ARROW_RADIUS - 4, SCREEN_HEIGHT // 2)
    assert surface.get_at(tip)[:3] == (60, 140, 255)


def test_elite_arrow_can_be_disabled():
    game = Game()
    manager = game.enemy_manager
    manager.enemies.clear()
    manager.spawn_elite(game.player)

    with patch("ui.base_hud.DEBUG_ELITE_ARROW", False):
        game.hud.draw_ui()  # выключена - не рисуется и не падает


def test_difficulty_tier_scales_mobs_weights_and_gold():
    game = Game()
    manager = game.enemy_manager

    # Базовые веса при тире 1
    assert manager.elite_rarity_weights() == [70, 25, 5]

    # Прошло 4 тира (8 минут) - тир подскочил, мобы жирнее
    health_before = manager.health_multiplier
    damage_before = manager.damage_multiplier
    manager.start_time = pygame.time.get_ticks() - 4 * DIFFICULTY_TIER_INTERVAL
    manager.update_difficulty(game.player)
    assert manager.difficulty_tier == 5
    # За событие: минутный рост + разовый тировый бамп
    assert manager.health_multiplier == (
        health_before
        + manager.health_increase_per_minute
        + DIFFICULTY_TIER_HEALTH_BONUS
    )
    assert manager.damage_multiplier == (
        damage_before
        + manager.damage_increase_per_minute
        + DIFFICULTY_TIER_DAMAGE_BONUS
    )

    # Редкие остаются основой почти всю игру, эпики догоняют к эндгейму
    rare, epic, legendary = manager.elite_rarity_weights()
    assert rare == max(ELITE_RARE_WEIGHT_FLOOR, 70 - 4 * ELITE_RARE_WEIGHT_DROP)
    assert epic == 25 + 4 * ELITE_EPIC_WEIGHT_RISE
    assert legendary == 5 + 4 * ELITE_LEGENDARY_WEIGHT_RISE

    # Золото с элитки растёт с тиром: редкий 3-5 * (1 + 0.25*4) = 6-10
    manager.enemies.clear()
    slime = SlimeEnemy(400, 300)
    slime.apply_elite(Rarity.RARE)
    game.enemy_died(slime)
    coins = [
        item for item in game.loot_items if item.__class__.__name__ == "Coin"
    ]
    assert 6 <= len(coins) <= 10


def test_elite_stands_until_aggro_then_chases():
    game = Game()
    manager = game.enemy_manager
    manager.enemies.clear()
    manager.spawn_elite(game.player)
    elite = manager.enemies[0]
    # Элита спавнится в кольце 460-700 - уже за пределами агро-радиуса (200)
    spawn_x = elite.x

    elite.update(game)
    assert not elite.aggressive
    assert elite.x == spawn_x  # стоит на месте

    # Подводим игрока в радиус агрессии
    game.player.move(
        elite.rect.centerx - 150 - game.player.rect.centerx,
        elite.rect.centery - game.player.rect.centery,
    )
    elite.update(game)
    assert elite.aggressive

    before = elite.x
    elite.update(game)
    assert elite.x != before  # догоняет игрока


def test_elite_survives_despawn_distance():
    game = Game()
    manager = game.enemy_manager
    manager.enemies.clear()
    manager.spawn_elite(game.player)
    elite = manager.enemies[0]
    # Спавн-кольцо 460-700 - ближе лимита деспавна элит (2000)
    manager.despawn_far(game.player)
    assert elite in manager.enemies

    # Убегаем по диагонали дальше лимита - элита деспавнится
    shift = ELITE_DESPAWN_DISTANCE + 1000
    game.player.move(shift, -shift)
    manager.despawn_far(game.player)
    assert elite not in manager.enemies


def test_elite_drop_by_rarity():
    game = Game()
    slime = SlimeEnemy(400, 300)
    slime.apply_elite(Rarity.RARE)

    game.enemy_died(slime)

    orbs = [
        item
        for item in game.loot_items
        if item.__class__.__name__ == "ExperienceOrb"
    ]
    coins = [
        item for item in game.loot_items if item.__class__.__name__ == "Coin"
    ]
    potions = [
        item
        for item in game.loot_items
        if item.__class__.__name__ == "HealthPotion"
    ]

    assert len(orbs) == 1
    assert orbs[0].value == slime.experience_value  # опыт уже умножен
    assert 3 <= len(coins) <= 5
    assert len(potions) == 1  # гарантированное зелье


def test_spawn_elite_gets_affixes():
    game = Game()
    manager = game.enemy_manager
    manager.spawn_elite(game.player)
    elite = next(enemy for enemy in manager.enemies if enemy.is_elite)

    profile = ELITE_RARITIES[elite.rarity]
    assert len(elite.affixes) == profile.affix_count
    assert len({type(a) for a in elite.affixes}) == profile.affix_count


def test_elite_type_follows_spawn_weights():
    game = Game()
    manager = game.enemy_manager
    manager.enemies.clear()

    calls = []

    def fake_choices(population, **kwargs):
        calls.append(kwargs.get("weights"))
        if len(calls) == 1:
            return [MimicChestEnemy]  # тип элиты
        if len(calls) == 2:
            return [Rarity.RARE]  # редкость
        return [SlimeEnemy]  # типы миньонов свиты

    with patch("systems.enemy_manager.random.choices", side_effect=fake_choices):
        manager.spawn_elite(game.player)

    elite = next(enemy for enemy in manager.enemies if enemy.is_elite)
    assert isinstance(elite, MimicChestEnemy)
    # Тип элиты выбирается тем же взвешенным выбором, что и обычные мобы
    assert calls[0] == [
        ENEMY_TYPES[enemy_class.type_key].spawn_weight
        for enemy_class in ENEMY_POOL
    ]


def test_fire_affix_explodes_on_death():
    game = Game()
    slime = SlimeEnemy(400, 300)  # игрок на (400, 300)
    fire = FireAffix()
    slime.affixes = [fire]

    health_before = game.player.health
    slime.take_damage(10_000, game)

    assert game.player.health == health_before - AFFIX_FIRE_DAMAGE


def test_fire_affix_no_explosion_when_far():
    game = Game()
    slime = SlimeEnemy(1000, 1000)  # игрок далеко
    slime.affixes = [FireAffix()]

    health_before = game.player.health
    slime.take_damage(10_000, game)

    assert game.player.health == health_before


def test_summoner_affix_spawns_minions():
    game = Game()
    game.enemy_manager.enemies.clear()
    slime = SlimeEnemy(400, 300)
    summoner = SummonerAffix()
    summoner.last_summon = pygame.time.get_ticks() - 10_000
    slime.affixes = [summoner]

    slime.update(game)

    minions = game.enemy_manager.enemies
    assert len(minions) == 1
    assert not minions[0].is_elite


def test_swift_affix_speeds_up_when_damaged():
    game = Game()
    slime = SlimeEnemy(400, 300)
    swift = SwiftAffix()
    slime.affixes = [swift]
    swift.on_attach(slime)
    base_speed = slime.speed

    slime.health = slime.max_health
    slime.update(game)
    assert slime.speed == base_speed  # полное здоровье - без бонуса

    slime.health = slime.max_health // 2  # половина HP
    slime.update(game)
    assert slime.speed == base_speed * (
        1 + AFFIX_SWIFT_MAX_SPEED_BONUS * 0.5
    )
