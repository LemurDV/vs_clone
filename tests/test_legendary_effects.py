from types import SimpleNamespace

import pygame

from entities.enemies import BatEnemy
from game import Game
from settings import (
    CORPSE_BURST_DAMAGE,
    HEAL_PULSE_COOLDOWN_MS,
    OVERFLOW_COOLDOWN_MS,
)
from systems.effect_manager import EffectManager, EffectType


def make_enemy(game, hp=9999):
    enemy = BatEnemy(x=500, y=500)
    enemy.health = hp
    enemy.max_health = hp
    game.enemy_manager.enemies.append(enemy)
    game.enemy_manager.refresh_active()
    game.enemy_manager.rebuild_grid()
    return enemy


def weapon_stub(bleed_damage=5, poison_damage=4):
    return SimpleNamespace(bleed_damage=bleed_damage, poison_damage=poison_damage)


def force_tick(enemy):
    """Отодвинуть метку последнего тика - следующий update_statuses тикает"""
    for effect in enemy.active_effects.values():
        effect.last_tick_time = pygame.time.get_ticks() - (
            effect.tick_interval + 1
        )


def test_double_tick_multiplies_poison_tick():
    game = Game()
    enemy = make_enemy(game)
    enemy.apply_effect(
        EffectManager.create_poison_effect(weapon_stub(poison_damage=4))
    )
    force_tick(enemy)
    before = enemy.health
    enemy.update_statuses(game)
    assert before - enemy.health == 4


def test_double_tick_doubles_poison_tick():
    game = Game()
    game.player.legendary_powers = {"double_tick"}
    enemy = make_enemy(game)
    enemy.apply_effect(
        EffectManager.create_poison_effect(weapon_stub(poison_damage=4))
    )
    force_tick(enemy)
    before = enemy.health
    enemy.update_statuses(game)
    assert before - enemy.health == 8


def test_double_tick_doubles_bleed_tick():
    game = Game()
    game.player.legendary_powers = {"double_tick"}
    enemy = make_enemy(game)
    enemy.apply_effect(EffectManager.create_bleed_effect(weapon_stub()))
    force_tick(enemy)
    before = enemy.health
    enemy.update_statuses(game)
    # База кровотечения: bleed_damage x2 = 10, тик удвоен
    assert before - enemy.health == 20


def test_double_tick_leaves_slow_untouched():
    game = Game()
    game.player.legendary_powers = {"double_tick"}
    enemy = make_enemy(game)
    enemy.apply_effect(EffectManager.create_slow_effect(0.6, 1000))
    force_tick(enemy)
    before = enemy.health
    enemy.update_statuses(game)
    # Замедление урона не наносит - множитель тика ни при чём
    assert before - enemy.health == 0
    assert enemy.speed_factor() == 0.6


def test_stacks_grow_linearly_burn():
    enemy = BatEnemy(x=0, y=0)
    effect = EffectManager.create_burn_effect(None, base_damage=2)
    enemy.apply_effect(effect)
    assert enemy.active_effects[EffectType.BURN].damage_per_tick == 2
    enemy.apply_effect(EffectManager.create_burn_effect(None, base_damage=2))
    assert enemy.active_effects[EffectType.BURN].damage_per_tick == 4
    enemy.apply_effect(EffectManager.create_burn_effect(None, base_damage=2))
    assert enemy.active_effects[EffectType.BURN].damage_per_tick == 6
    enemy.apply_effect(EffectManager.create_burn_effect(None, base_damage=2))
    assert enemy.active_effects[EffectType.BURN].damage_per_tick == 8


def test_stacks_grow_linearly_poison_caps():
    enemy = BatEnemy(x=0, y=0)
    for _ in range(5):
        enemy.apply_effect(
            EffectManager.create_poison_effect(weapon_stub(poison_damage=5))
        )
    effect = enemy.active_effects[EffectType.POISON]
    assert effect.current_stack_count == 5
    # Линейно: 5 стаков x база 5 = 25 (кап совпадает)
    assert effect.damage_per_tick == 25


def test_bleed_behavior_unchanged_after_fix():
    enemy = BatEnemy(x=0, y=0)
    for _ in range(3):
        enemy.apply_effect(EffectManager.create_bleed_effect(weapon_stub()))
    effect = enemy.active_effects[EffectType.BLEED]
    # База 10, кап 30, 3 стака - как и до фикса
    assert effect.damage_per_tick == 30
    # Четвёртая аппликация не растёт: лимит стаков достигнут
    enemy.apply_effect(EffectManager.create_bleed_effect(weapon_stub()))
    assert effect.damage_per_tick == 30
    assert effect.current_stack_count == 3


def test_debug_spawn_adds_all_legendaries_to_inventory(tmp_path):
    from meta.save import MetaSave
    from settings import LEGENDARY_POWER_IDS, LEGENDARY_POWER_POOLS

    meta = MetaSave(str(tmp_path / "meta_save.json"))
    game = Game(meta_save=meta)
    game.spawn_debug_legendary()
    assert len(meta.inventory) == len(LEGENDARY_POWER_IDS)
    for item in meta.inventory:
        assert item.rarity == "orange"
        assert item.legendary_power in LEGENDARY_POWER_IDS
        assert (
            item.legendary_power in LEGENDARY_POWER_POOLS[item.slot_id]
        )


def test_gold_magnate_doubles_coin_value():
    game = Game()
    game.loot_manager.create_loot("coin", 0, 0, game)
    plain = game.loot_items[-1]
    assert plain.value in (1, 2, 3)

    game.player.legendary_powers = {"gold_magnate"}
    game.loot_manager.create_loot("coin", 0, 0, game)
    doubled = game.loot_items[-1]
    assert doubled.value in (2, 4, 6)


def test_gold_heal_per_coin():
    game = Game()
    player = game.player
    player.health = player.max_health - 10
    from entities.loot.coin import Coin

    # Без легендарки монета HP не лечит
    Coin(0, 0, 5).apply(player, game)
    assert player.health == player.max_health - 10

    # С легендаркой та же монета лечит 1:1
    player.legendary_powers = {"gold_heal"}
    Coin(0, 0, 5).apply(player, game)
    assert player.health == player.max_health - 5


def test_legendary_coin_multiplier_values():
    game = Game()
    assert game.player.legendary_coin_multiplier() == 1.0
    game.player.legendary_powers = {"gold_magnate"}
    assert game.player.legendary_coin_multiplier() == 2.0


# --- Билдовые легендарки (plans/2026-12-28-build-archetypes.md) ---


def place_enemy_at_player(game, enemy):
    """Поставить врага в точку героя - в радиус любого пульса"""
    player = game.player
    enemy.rect.centerx = int(player.x)
    enemy.rect.centery = int(player.y)
    game.enemy_manager.rebuild_grid()
    return enemy


def test_heal_might_multiplies_and_clamps():
    game = Game()
    player = game.player
    player.legendary_powers = {"heal_might"}

    player.health = player.max_health - 10
    player.heal(4)
    # 4 x 1.5 = 6 восстановлено
    assert player.health == player.max_health - 4

    # Кламп: недостаёт 4, лечение 10 -> 15 -> фактические 4
    player.heal(10)
    assert player.health == player.max_health


def test_life_pulse_damages_on_actual_heal():
    game = Game()
    player = game.player
    player.legendary_powers = {"life_pulse"}
    enemy = place_enemy_at_player(game, make_enemy(game))

    player.health = player.max_health - 10
    before = enemy.health
    player.heal(10)
    # 200% от восстановленного 10 = 20 урона врагу рядом
    assert enemy.health == before - 20


def test_life_pulse_silent_at_full_health():
    game = Game()
    player = game.player
    player.legendary_powers = {"life_pulse"}
    enemy = place_enemy_at_player(game, make_enemy(game))

    before = enemy.health
    player.heal(10)
    # Лечение поверх полного HP не восстанавливает - пульса нет
    assert enemy.health == before


def test_life_pulse_accumulates_within_cooldown():
    game = Game()
    player = game.player
    player.legendary_powers = {"life_pulse"}
    enemy = place_enemy_at_player(game, make_enemy(game))

    player.health = player.max_health - 100
    before = enemy.health
    player.heal(4)
    # Первый пульс: 4 x 2.0 = 8
    assert enemy.health == before - 8

    # Второе лечение в окне кулдауна копится, пульса нет
    player.heal(6)
    assert enemy.health == before - 8

    # Кулдаун истёк: следующее лечение пульсит накопленным (6 + 2) x 2.0
    player.last_pulse_time = pygame.time.get_ticks() - (
        HEAL_PULSE_COOLDOWN_MS + 1
    )
    player.heal(2)
    assert enemy.health == before - 24


def test_dot_nest_expands_cap_to_seven():
    game = Game()
    game.player.legendary_powers = {"dot_nest"}
    enemy = BatEnemy(x=0, y=0)
    for _ in range(7):
        enemy.apply_effect(
            EffectManager.create_poison_effect(weapon_stub(poison_damage=5)),
            game.player,
        )
    effect = enemy.active_effects[EffectType.POISON]
    assert effect.current_stack_count == 7
    # Кап тика пересчитан: база 5 x 7 стаков
    assert effect.damage_per_tick == 35
    assert effect.max_damage_per_tick == 35

    # Восьмая аппликация выше капа не растёт
    enemy.apply_effect(
        EffectManager.create_poison_effect(weapon_stub(poison_damage=5)),
        game.player,
    )
    assert effect.current_stack_count == 7


def test_dot_nest_expands_burn_and_bleed_caps():
    """Гнездо действует на все доты: горение 4→6, кровотечение 3→5"""
    game = Game()
    game.player.legendary_powers = {"dot_nest"}
    enemy = BatEnemy(x=0, y=0)

    for _ in range(6):
        enemy.apply_effect(
            EffectManager.create_burn_effect(None, base_damage=2),
            game.player,
        )
    burn = enemy.active_effects[EffectType.BURN]
    assert burn.current_stack_count == 6
    # Кап тика пересчитан: база 2 x 6 стаков
    assert burn.damage_per_tick == 12
    assert burn.max_damage_per_tick == 12

    enemy2 = BatEnemy(x=0, y=0)
    for _ in range(5):
        enemy2.apply_effect(
            EffectManager.create_bleed_effect(weapon_stub(bleed_damage=5)),
            game.player,
        )
    bleed = enemy2.active_effects[EffectType.BLEED]
    assert bleed.current_stack_count == 5
    # База bleed_damage x 2 = 10, кап = 10 x 5
    assert bleed.damage_per_tick == 50
    assert bleed.max_damage_per_tick == 50


def test_poison_cap_unchanged_without_player():
    enemy = BatEnemy(x=0, y=0)
    for _ in range(6):
        enemy.apply_effect(
            EffectManager.create_poison_effect(weapon_stub(poison_damage=5))
        )
    effect = enemy.active_effects[EffectType.POISON]
    # Без передачи игрока канонический кап 5 сохранён
    assert effect.current_stack_count == 5
    assert effect.damage_per_tick == 25


def test_corpse_burst_explodes_on_dot_kill():
    game = Game()
    game.player.legendary_powers = {"corpse_burst"}
    victim = make_enemy(game, hp=5)
    neighbor = make_enemy(game)

    force_tick_prepared = EffectManager.create_poison_effect(
        weapon_stub(poison_damage=10)
    )
    victim.apply_effect(force_tick_prepared, game.player)
    force_tick(victim)
    victim.update_statuses(game)
    # Виктим умер от тика яда (source="dot") -> сосед получил взрыв 40
    assert not victim.active
    assert neighbor.health < neighbor.max_health
    assert neighbor.max_health - neighbor.health == CORPSE_BURST_DAMAGE


def test_corpse_burst_not_triggered_by_direct_or_pulse():
    game = Game()
    game.player.legendary_powers = {"corpse_burst"}
    victim = make_enemy(game, hp=10)
    neighbor = make_enemy(game)

    # Прямой урон: взрыва нет
    victim.take_damage(100, game)
    assert not victim.active
    assert neighbor.health == neighbor.max_health

    # Урон пульса: взрыва тоже нет (нет каскадов)
    victim2 = make_enemy(game, hp=10)
    victim2.take_damage(100, game, source="pulse")
    assert not victim2.active
    assert neighbor.health == neighbor.max_health


def test_regen_haste_ticks_twice_as_often():
    game = Game()
    player = game.player
    player.hp_regen = 3

    now = pygame.time.get_ticks()
    # Меньше 5с - без легендарки реген не тикает
    player.last_regent_time = now - 3_000
    player.health = player.max_health - 10
    player.hp_regenerate(game.particle_system)
    assert player.health == player.max_health - 10

    player.legendary_powers = {"regen_haste"}
    # 3с > 2.5с - с легендаркой тик прошёл
    player.last_regent_time = now - 3_000
    player.hp_regenerate(game.particle_system)
    assert player.health == player.max_health - 7


def test_overflow_explodes_at_full_health():
    game = Game()
    player = game.player
    player.legendary_powers = {"overflow"}
    enemy = place_enemy_at_player(game, make_enemy(game))

    before = enemy.health
    player.heal(10)
    # Лечение поверх полного HP: 100% избыточного в урон
    assert player.health == player.max_health
    assert enemy.health == before - 10


def test_overflow_triggers_on_clamp_tail():
    game = Game()
    player = game.player
    player.legendary_powers = {"overflow"}
    enemy = place_enemy_at_player(game, make_enemy(game))

    player.health = player.max_health - 4
    before = enemy.health
    player.heal(10)
    # Восстановлено 4, хвост 6 взорвался
    assert player.health == player.max_health
    assert enemy.health == before - 6


def test_overflow_accumulates_within_cooldown():
    game = Game()
    player = game.player
    player.legendary_powers = {"overflow"}
    enemy = place_enemy_at_player(game, make_enemy(game))

    before = enemy.health
    player.heal(10)
    assert enemy.health == before - 10

    # Второй перелив в окне кулдауна копится, взрыва нет
    player.heal(6)
    assert enemy.health == before - 10

    # Кулдаун истёк: следующий перелив бьёт накопленным (6 + 4)
    player.last_overflow_time = pygame.time.get_ticks() - (
        OVERFLOW_COOLDOWN_MS + 1
    )
    player.heal(4)
    assert enemy.health == before - 20


def test_overflow_scaled_by_heal_might():
    game = Game()
    player = game.player
    player.legendary_powers = {"overflow", "heal_might"}
    enemy = place_enemy_at_player(game, make_enemy(game))

    before = enemy.health
    # Живой источник усиливает лечение до клампа: 10 x 1.5 = 15 избытка
    player.heal(10)
    assert enemy.health == before - 15


def test_muscle_mass_scales_pulse_damage():
    game = Game()
    player = game.player
    player.legendary_powers = {"life_pulse", "muscle_mass"}
    enemy = place_enemy_at_player(game, make_enemy(game))

    # База 100 HP: множитель 1.0, пульс 10 x 2.0 = 20
    player.max_health = 100
    player.health = 90
    before = enemy.health
    player.heal(10)
    assert enemy.health == before - 20

    # Гора мышц: max HP 200 -> 1.0 + 100 x 0.03 = 4.0, пульс = 80
    player.max_health = 200
    player.health = 190
    player.last_pulse_time = pygame.time.get_ticks() - (
        HEAL_PULSE_COOLDOWN_MS + 1
    )
    player.heal(10)
    assert enemy.health == before - 100


def test_rotten_lungs_doubles_dot_durations():
    game = Game()
    game.player.legendary_powers = {"rotten_lungs"}
    enemy = BatEnemy(x=0, y=0)

    poison = EffectManager.create_poison_effect(weapon_stub())
    enemy.apply_effect(poison, game.player)
    assert enemy.active_effects[EffectType.POISON].duration == 20_000

    bleed = EffectManager.create_bleed_effect(weapon_stub())
    enemy.apply_effect(bleed, game.player)
    assert enemy.active_effects[EffectType.BLEED].duration == 28_000

    # Горение теперь тоже удлиняется, замедление - нет
    burn = EffectManager.create_burn_effect(None, base_damage=2)
    enemy.apply_effect(burn, game.player)
    assert enemy.active_effects[EffectType.BURN].duration == 16_000

    slow = EffectManager.create_slow_effect(0.6, 1000)
    enemy.apply_effect(slow, game.player)
    assert enemy.active_effects[EffectType.SLOW].duration == 1000


def test_toxic_shock_discharges_on_full_stack():
    game = Game()
    game.player.legendary_powers = {"toxic_shock"}
    enemy = make_enemy(game)

    before = enemy.health
    for _ in range(5):
        enemy.apply_effect(
            EffectManager.create_poison_effect(weapon_stub(poison_damage=5)),
            game.player,
        )
    # Пятый стак - разряд: база 5 x 16 тиков = 80 мгновенного урона
    assert enemy.health == before - 80

    # Аппликация на полном стаке не разряжает повторно
    enemy.apply_effect(
        EffectManager.create_poison_effect(weapon_stub(poison_damage=5)),
        game.player,
    )
    assert enemy.health == before - 80


def test_toxic_shock_with_dot_nest_fills_at_seven():
    game = Game()
    game.player.legendary_powers = {"toxic_shock", "dot_nest"}
    enemy = make_enemy(game)

    before = enemy.health
    for _ in range(7):
        enemy.apply_effect(
            EffectManager.create_poison_effect(weapon_stub(poison_damage=5)),
            game.player,
        )
    # Разряд на 7-м стаке (кап Гнезда): 5 x 16 = 80
    assert enemy.health == before - 80


def test_blood_drinker_heals_on_bleed_kill():
    game = Game()
    player = game.player
    player.legendary_powers = {"blood_drinker"}
    player.health = player.max_health - 10

    enemy = make_enemy(game, hp=10)
    enemy.apply_effect(EffectManager.create_bleed_effect(weapon_stub()), game.player)
    enemy.take_damage(100, game)
    # Убит с активным кровотечением - лечение 5 HP
    assert player.health == player.max_health - 5


def test_blood_drinker_ignores_kill_without_bleed():
    game = Game()
    player = game.player
    player.legendary_powers = {"blood_drinker"}
    player.health = player.max_health - 10

    enemy = make_enemy(game, hp=10)
    enemy.take_damage(100, game)
    assert player.health == player.max_health - 10
