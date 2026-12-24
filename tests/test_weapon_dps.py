"""DPS-замеры оружий: детерминированная симуляция (tests/dps_harness.py).

Замер не претендует на «одно честное число»: DPS зависит от расстановки
целей, поэтому каждое оружие меряется в двух сценариях - focus (одна
цель) и swarm (12 целей кольцом). Таблица печатается при ``pytest -s``,
ассерты - только инварианты порядка и полосы от теоретического DPS из
конфига (урон/кулдаун х цели): правка цифр в settings/weapons.py не
роняет тесты, а поломка механики оружия - роняет.

Без DoT, без самоцветов, без критов и элементов - чистые удары оружия.
"""

import math

from dps_harness import (
    FOCUS_DUMMY,
    SEED,
    SWARM_COUNT,
    dps_arena,
    player_damage_bonus,
    swarm_dummies,
)
import pytest

from settings import (
    LIGHTNING_BALL_AOE_RADIUS,
    LIGHTNING_BALL_PULSE_INTERVAL,
)
from weapons.aura_weapon import AuraWeapon
from weapons.axe_weapon import AxeWeapon
from weapons.knife_weapon import KnifeWeapon
from weapons.laser_beam_weapon import LaserBeamWeapon
from weapons.lightning_ball_weapon import LightningBallWeapon
from weapons.magic_bullet_weapon import MagicBulletWeapon
from weapons.scythe import ScytheWeapon


SECONDS = 10

WEAPONS = [
    ("magic_bullet", MagicBulletWeapon),
    ("aura", AuraWeapon),
    ("scythe", ScytheWeapon),
    ("axe", AxeWeapon),
    ("knives", KnifeWeapon),
    ("lightning_ball", LightningBallWeapon),
    ("laser_beam", LaserBeamWeapon),
]

SCENARIOS = {
    "focus": FOCUS_DUMMY,
    "swarm": swarm_dummies(),
}


def theoretical_dps(weapon, scenario: str) -> float:
    """Ожидаемый DPS из конфига оружия (уровень 1, без критов).

    Площадные оружия бьют все цели манекенов, точечные - одну;
    лазер ограничен воротами урона и оборотом луча, шар - пульсами.
    Допуски в ассертах покрывают подлёт снарядов и геометрию.
    """
    damage = weapon.damage + player_damage_bonus()
    per_second = damage * 1000 / weapon.cooldown
    if weapon.name == "aura":
        return per_second * len(SCENARIOS[scenario])
    if weapon.name == "magic_bullet":
        bullets = min(weapon.max_projectiles, len(SCENARIOS[scenario]))
        return per_second * bullets
    if weapon.name == "knives":
        knives = min(weapon.max_projectiles, len(SCENARIOS[scenario]))
        return per_second * knives
    if weapon.name == "lightning_ball":
        # Шар летит в случайном направлении: первый пульс и проход
        # через кольцо накрывают лишь часть манекенов, геометрия
        # пути неточна - полоса заведомо широкая
        targets = len(SCENARIOS[scenario]) if scenario == "swarm" else 1
        return per_second * max(1, targets // 3)
    if weapon.name == "laser_beam":
        # Цикл: кулдаун + оборот луча; каждую цель луч проходит дважды
        # за цикл (старт луча и его завершение - один и тот же угол)
        cycle = (weapon.cooldown + weapon.beam_duration) / 1000
        return 2 * damage * len(SCENARIOS[scenario]) / cycle
    if weapon.name == "scythe":
        arc = 60 / 360 * SWARM_COUNT
        targets = max(1.0, arc) if scenario == "swarm" else 1.0
        return per_second * targets
    if weapon.name == "axe":
        arc = 120 / 360 * SWARM_COUNT
        targets = max(1.0, arc) if scenario == "swarm" else 1.0
        return per_second * targets
    raise KeyError(weapon.name)


def collect_measurements(dps_arena) -> dict:
    return {
        (name, scenario): dps_arena(weapon_class(), positions, SECONDS)
        for name, weapon_class in WEAPONS
        for scenario, positions in SCENARIOS.items()
    }


def print_report(measurements):
    print(f"\nDPS-отчёт ({SECONDS} c, без критов/элементов/DoT):")
    print(f"{'оружие':<16}{'focus':>10}{'swarm':>10}{'теория f/s':>16}")
    for name, weapon_class in WEAPONS:
        focus = measurements[(name, "focus")]["dps"]
        swarm = measurements[(name, "swarm")]["dps"]
        weapon = weapon_class()
        theory = (
            theoretical_dps(weapon, "focus"),
            theoretical_dps(weapon, "swarm"),
        )
        print(
            f"{name:<16}{focus:>10.1f}{swarm:>10.1f}"
            f"{theory[0]:>7.1f}/{theory[1]:<7.1f}"
        )


def test_dps_report(dps_arena):
    measurements = collect_measurements(dps_arena)
    print_report(measurements)

    # Замер валиден: каждое оружие наносит урон в обоих сценариях
    for key, result in measurements.items():
        assert result["dps"] > 0, key
        assert result["targets"] > 0, key


def test_focus_invariant_bullet_leads(dps_arena):
    """Соло-цель: самонаводящаяся пуля - лучший соло-урон на 1 уровне"""
    measurements = {
        name: dps_arena(weapon_class(), FOCUS_DUMMY, SECONDS)
        for name, weapon_class in WEAPONS
    }
    for name, dps in measurements.items():
        if name != "magic_bullet":
            assert measurements["magic_bullet"]["dps"] > dps["dps"], (
                name,
                measurements["magic_bullet"]["dps"],
                dps["dps"],
            )


def test_swarm_invariant_area_weapons_lead(dps_arena):
    """Толпа расставляет оружии по ролям: аура - король площади,
    топор шире косы, а точечные пуля/ножи толпу не масштабируют"""
    swarm = {
        name: dps_arena(weapon_class(), swarm_dummies(), SECONDS)
        for name, weapon_class in WEAPONS
    }
    # Аура бьёт все 12 целей каждый тик - максимум площади
    for name, result in swarm.items():
        if name != "aura":
            assert swarm["aura"]["dps"] > result["dps"], (name,)
    # Топор с сектором 120° шире косы с конусом 60°
    assert swarm["axe"]["dps"] > swarm["scythe"]["dps"]


def test_bullet_does_not_scale_with_crowd(dps_arena):
    """Пуля бьёт максимум max_projectiles целей: толпа ей не помогает"""
    focus = dps_arena(MagicBulletWeapon(), FOCUS_DUMMY, SECONDS)
    swarm = dps_arena(MagicBulletWeapon(), swarm_dummies(), SECONDS)
    assert swarm["dps"] <= focus["dps"] * 3.5


def test_theoretical_bands(dps_arena):
    """Замер не дальше 0.5x-2x от теории конфига: поломка механики
    оружия (перестал стрелять, потерял цели) роняет тест, правка
    цифр в settings/weapons.py - нет (теория пересчитывается сама)"""
    for name, weapon_class in WEAPONS:
        for scenario, positions in SCENARIOS.items():
            weapon = weapon_class()
            expected = theoretical_dps(weapon, scenario)
            actual = dps_arena(weapon, positions, SECONDS)["dps"]
            assert expected * 0.5 <= actual <= expected * 2.0, (
                name,
                scenario,
                expected,
                actual,
            )


def test_dps_is_deterministic(dps_arena):
    """Тот же seed - тот же замер: база для сравнения ребалансов"""
    first = dps_arena(AuraWeapon(), FOCUS_DUMMY, SECONDS)
    second = dps_arena(AuraWeapon(), FOCUS_DUMMY, SECONDS)
    assert first["dps"] == second["dps"]
    assert first["hits"] == second["hits"]
