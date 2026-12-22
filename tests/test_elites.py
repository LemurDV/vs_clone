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
    DIFFICULTY_TIERS,
    ELITE_DESPAWN_DISTANCE,
    ELITE_PACK_MAX,
    ELITE_PACK_MIN,
    ENEMY_TYPES,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from systems.enemy_manager import ENEMY_POOL, EnemyManager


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
    interval = manager.tier_data.elite_interval_ms

    manager.try_spawn_elite(game.player, now)
    assert not manager.enemies  # только что инициализирован таймер

    manager.try_spawn_elite(game.player, now + interval + 1)
    elites = [enemy for enemy in manager.enemies if enemy.is_elite]
    assert len(elites) == 1
    # Спавнится пак: предводитель + свита 2-4 миньона
    assert (
        ELITE_PACK_MIN + 1 <= len(manager.enemies) <= ELITE_PACK_MAX + 1
    )

    count_before = len(manager.enemies)
    manager.try_spawn_elite(game.player, now + interval + 2)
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
    interval = manager.tier_data.elite_interval_ms
    cap = manager.tier_data.elite_max_on_map

    for i in range(cap + 3):
        manager.try_spawn_elite(game.player, now + i * (interval + 1))

    elites = [enemy for enemy in manager.enemies if enemy.is_elite]
    assert len(elites) == cap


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


def test_difficulty_tier_tables():
    """Каждая сложность: стартовые множители и веса элиток из таблицы"""
    expected_hp = {1: 1.0, 2: 1.3, 3: 1.6, 4: 2.0}
    expected_weights = {
        1: [85, 14, 1],
        2: [70, 25, 5],
        3: [55, 32, 13],
        4: [35, 40, 25],
    }
    for tier, tier_data in DIFFICULTY_TIERS.items():
        manager = EnemyManager(start_tier=tier)
        assert manager.health_multiplier == expected_hp[tier]
        assert manager.damage_multiplier == tier_data.damage_start
        assert manager.elite_rarity_weights() == expected_weights[tier]


def test_difficulty_grows_per_minute_without_tier_jumps():
    """Минутный рост по таблице сложности; стартовый тир фиксирован"""
    game = Game()
    manager = game.enemy_manager

    manager.start_time = pygame.time.get_ticks() - 60_000  # прошла минута
    manager.update_difficulty(game.player)

    assert manager.difficulty_tier == 1
    assert manager.health_multiplier == (
        manager.tier_data.health_start + manager.tier_data.health_per_minute
    )
    assert manager.damage_multiplier == (
        manager.tier_data.damage_start + manager.tier_data.damage_per_minute
    )


def test_elite_gold_scales_with_tier():
    """Кошмар: монеты с редкой элиты x1.75 - 3-5 превращаются в 5-8"""
    game = Game(difficulty_tier=4)
    slime = SlimeEnemy(400, 300)
    slime.apply_elite(Rarity.RARE)

    game.enemy_died(slime)

    coins = [
        item for item in game.loot_items if item.__class__.__name__ == "Coin"
    ]
    assert 5 <= len(coins) <= 8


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
    # Тип элиты выбирается тем же взвешенным выбором, что и обычные мобы:
    # пул ограничен сложностью забега
    pool = [
        enemy_class
        for enemy_class in ENEMY_POOL
        if ENEMY_TYPES[enemy_class.type_key].min_tier
        <= manager.difficulty_tier
    ]
    assert calls[0] == [
        ENEMY_TYPES[enemy_class.type_key].spawn_weight
        for enemy_class in pool
    ]


def test_enemy_pool_unlocks_by_tier():
    """Тяжёлые типы врагов появляются со своих сложностей"""
    seen = {}

    def fake_choices_for(tier):
        def fake_choices(population, **kwargs):
            seen[tier] = population
            return [population[0]]

        return fake_choices

    for tier in (1, 2, 3):
        manager = EnemyManager(start_tier=tier)
        with patch(
            "systems.enemy_manager.random.choices",
            side_effect=fake_choices_for(tier),
        ):
            manager.pick_enemy_type(0, 0)

    keys_t1 = {enemy_class.type_key for enemy_class in seen[1]}
    keys_t2 = {enemy_class.type_key for enemy_class in seen[2]}
    keys_t3 = {enemy_class.type_key for enemy_class in seen[3]}

    assert keys_t1 == {"slime", "big_slime", "bat", "ghost"}
    assert {"zombie", "skeleton", "caster", "skeleton_archer"} <= keys_t2
    assert "zombie" in keys_t2 and keys_t2 - keys_t1
    assert {"skeleton_knight", "mimic_chest"} <= keys_t3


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
