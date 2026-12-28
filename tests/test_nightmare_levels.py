import pygame
import pytest

from main import bank_run_results
from meta.save import MetaSave
from settings import (
    DIFFICULTY_TIERS,
    ELITE_ITEM_DROPS_BY_TIER,
    GEM_NIGHTMARE_TIER,
    MAX_TIER,
    elite_drops_for_tier,
    equipment_drop_for_tier,
    tier_reward_multiplier,
)
from settings.enemies import difficulty_tier_data
from systems.enemy_manager import EnemyManager
from ui.start_menu import StartMenu


def make_meta(tmp_path):
    return MetaSave(str(tmp_path / "meta_save.json"))


# --- Экстраполяция тира ---


def test_canonical_tiers_unchanged():
    """Тиры 1-4 - каноническая таблица без изменений (регресс)"""
    for tier in range(1, 5):
        assert difficulty_tier_data(tier) == DIFFICULTY_TIERS[tier]


def test_nightmare_levels_extrapolate_monotonically():
    """Кошмар N растёт монотонно по всем ручкам сложности"""
    for tier in range(5, MAX_TIER + 1):
        previous = difficulty_tier_data(tier - 1)
        current = difficulty_tier_data(tier)
        assert current.health_start > previous.health_start
        assert current.damage_start > previous.damage_start
        assert current.max_enemies_base > previous.max_enemies_base
        assert current.elite_max_on_map > previous.elite_max_on_map


def test_nightmare_levels_named_and_counted():
    """Имена: тир 4 = «Кошмар», 5+ = «Кошмар N»; всего 14 тиров"""
    assert difficulty_tier_data(4).name == "Кошмар"
    assert difficulty_tier_data(5).name == "Кошмар 1"
    assert difficulty_tier_data(14).name == "Кошмар 10"
    assert MAX_TIER == 14


def test_nightmare_values_match_slope():
    """Экстраполяция по наклону тиров 3->4: точные значения"""
    base = DIFFICULTY_TIERS[4]
    tier5 = difficulty_tier_data(5)
    assert tier5.health_start == base.health_start + 0.4
    assert tier5.damage_start == base.damage_start + 0.2
    assert tier5.max_enemies_base == base.max_enemies_base + 30
    assert tier5.elite_max_on_map == base.elite_max_on_map + 1
    # Тир 14 = Кошмар 10
    tier14 = difficulty_tier_data(14)
    assert tier14.health_start == pytest.approx(base.health_start + 4.0)
    assert tier14.damage_start == pytest.approx(base.damage_start + 2.0)


def test_nightmare_intervals_clamped():
    """Интервалы спавна не уходят в минус: клампы снизу"""
    tier14 = difficulty_tier_data(14)
    assert tier14.spawn_rate_ms >= 100
    assert tier14.elite_interval_ms >= 5000
    # Тир 5 ещё в пределах наклона без клампа
    tier5 = difficulty_tier_data(5)
    assert tier5.spawn_rate_ms == DIFFICULTY_TIERS[4].spawn_rate_ms - 80
    assert tier5.elite_interval_ms == (
        DIFFICULTY_TIERS[4].elite_interval_ms - 10_000
    )


def test_nightmare_elite_weights_stay_non_negative():
    """Веса редкостей элиток не уходят в минус (редкие вымываются)"""
    tier5 = difficulty_tier_data(5)
    assert tier5.elite_rarity_weights == (15, 48, 37)
    tier6 = difficulty_tier_data(6)
    assert tier6.elite_rarity_weights == (0, 56, 49)
    for tier in range(5, MAX_TIER + 1):
        assert all(
            weight >= 0 for weight in difficulty_tier_data(tier).elite_rarity_weights
        )


def test_enemy_manager_accepts_nightmare_tier():
    """EnemyManager работает с любым уровнем Кошмара"""
    manager = EnemyManager(start_tier=9)
    assert manager.difficulty_tier == 9
    assert manager.tier_data.name == "Кошмар 5"
    assert manager.health_multiplier == difficulty_tier_data(9).health_start


# --- Экстраполяция лута и награды ---


def test_equipment_drop_extrapolates():
    """Дроп с обычных мобов: шанс растёт, белые вымываются"""
    chance, weights = equipment_drop_for_tier(1)
    assert chance == 0.02
    assert weights == {"white": 90, "blue": 10}

    chance, weights = equipment_drop_for_tier(7)
    assert chance == pytest.approx(0.08)
    assert weights == {"white": 0, "blue": 15, "purple": 42, "orange": 26}


def test_elite_drops_extrapolate():
    """Дроп с элиток: экстраполяция шанса и весов каждого drop_key"""
    assert elite_drops_for_tier(4) == ELITE_ITEM_DROPS_BY_TIER[3]
    drops = elite_drops_for_tier(7)
    assert drops["rare"] == (0.15, {"blue": 0, "purple": 155})
    assert drops["epic"] == (0.35, {"purple": 25, "orange": 75})
    assert drops["legendary"] == (0.6, {"orange": 105, "purple": 0})


def test_tier_reward_multiplier_grows():
    """Награда за ран: +0.5 за уровень Кошмара, тир 14 = x7.0"""
    assert tier_reward_multiplier(1) == 1.0
    assert tier_reward_multiplier(4) == 2.0
    assert tier_reward_multiplier(9) == 4.5
    assert tier_reward_multiplier(14) == 7.0


def test_bank_run_results_nightmare_tier(tmp_path):
    """Банкинг рана с уровня Кошмара: множитель экстраполирован"""
    from game import Game

    meta = make_meta(tmp_path)
    game = Game(meta_save=meta, difficulty_tier=9)
    game.player.coins = 100
    game.player.materials = {"scraps_common": 10}
    bank_run_results(meta, game, 9)
    # Награда Кошмара 5 = x4.5
    assert meta.gold == 450
    assert meta.materials["scraps_common"] == 45


# --- UI стартового меню ---


def test_start_menu_carousel_steps_through_nightmare_levels(tmp_path):
    menu = StartMenu(make_meta(tmp_path))

    menu.selected_difficulty = 4
    menu._step_difficulty(1)
    assert menu.selected_difficulty == 5
    assert menu._difficulty_name() == "Кошмар 1"

    # До последнего уровня и wrap на первую сложность
    menu.selected_difficulty = 14
    menu._step_difficulty(1)
    assert menu.selected_difficulty == 1
    menu._step_difficulty(-1)
    assert menu.selected_difficulty == 14

    menu.draw(pygame.display.get_surface())


def test_gem_drop_gate_works_for_nightmare_levels():
    """Гемы падают на любом уровне Кошмара (порог - тир 4)"""
    assert GEM_NIGHTMARE_TIER == 4
    assert MAX_TIER >= GEM_NIGHTMARE_TIER
