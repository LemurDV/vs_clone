"""DPS-замеры оружий: детерминированная симуляция (tests/dps_harness.py).

Замер не претендует на «одно честное число»: DPS зависит от расстановки
целей, поэтому каждое оружие меряется в двух сценариях - focus (одна
цель) и swarm (12 целей кольцом) - на каждом уровне 1..max_level.

Теория считается из показателей самого оружия (урон, кулдаун, углы,
снаряды) - правка цифр в settings/weapons.py и level_up'ов не роняет
тесты, а поломка механики оружия - роняет.

Без DoT, без самоцветов, без критов и элементов - чистые удары оружия.
"""

from dps_harness import (
    FOCUS_DUMMY as FOCUS_POSITIONS,
    SWARM_COUNT,
    dps_arena,
    player_damage_bonus,
    swarm_dummies,
)
import pytest

from weapons.axe_weapon import AxeWeapon
from weapons.knife_weapon import KnifeWeapon
from weapons.laser_beam_weapon import LaserBeamWeapon
from weapons.lightning_ball_weapon import LightningBallWeapon
from weapons.magic_bullet_weapon import MagicBulletWeapon
from weapons.ring_of_fire_weapon import RingOfFireWeapon
from weapons.scythe import ScytheWeapon


SECONDS = 10

WEAPONS = [
    ("magic_bullet", MagicBulletWeapon),
    ("ring_of_fire", RingOfFireWeapon),
    ("scythe", ScytheWeapon),
    ("axe", AxeWeapon),
    ("knives", KnifeWeapon),
    ("lightning_ball", LightningBallWeapon),
    ("laser_beam", LaserBeamWeapon),
]

WEAPON_BY_NAME = dict(WEAPONS)

SCENARIOS = {
    "focus": FOCUS_POSITIONS,
    "swarm": swarm_dummies(),
}


def leveled(weapon_class, level: int):
    """Оружие, прокачанное до уровня level (уровень 1 = без прокачки)"""
    weapon = weapon_class()
    for _ in range(level - 1):
        weapon.level_up()
    return weapon


def theoretical_dps(weapon, scenario: str) -> float:
    """Ожидаемый DPS из показателей оружия (без критов и элементов).

    Площадные оружия бьют долю кольца по своему углу атаки, точечные -
    одну цель; лазер ограничен циклом кулдаун+оборот луча, шар -
    пульсами по случайному пути. Допуски в ассертах покрывают подлёт
    снарядов и геометрию.
    """
    damage = weapon.damage + player_damage_bonus()
    per_second = damage * 1000 / weapon.cooldown
    if weapon.name == "ring_of_fire":
        return per_second * len(SCENARIOS[scenario])
    if weapon.name == "magic_bullet":
        bullets = min(weapon.max_projectiles, len(SCENARIOS[scenario]))
        return per_second * bullets
    if weapon.name == "knives":
        # Ножи сами ограничивают свой темп: квота, летящая в воздухе,
        # не пополняется - новый нож вылетает только когда старые
        # истекают (полёт 300px / 9px за кадр = 555мс). Полезный нож -
        # восточный, раз за цикл max(кулдаун, полёт). В кольце
        # восточная линия задевает ~2.5 манекена (пара у линии ±15°),
        # с квотой 3+ добавляется СВ-нож ровно по манекену на 45°.
        flight_s = weapon.max_distance / (weapon.knife_speed * 60)
        rate = 1 / max(weapon.cooldown / 1000, flight_s)
        if scenario == "focus":
            return damage * rate
        targets = 2.5
        if weapon.max_projectiles > 2:
            targets += 0.75 * (weapon.max_projectiles - 2)
        return damage * rate * targets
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
        return 2 * damage * weapon.beam_count * len(SCENARIOS[scenario]) / cycle
    # Melee (коса, топор): доля кольца по углу атаки из самого оружия
    arc = weapon.attack_angle / 360 * SWARM_COUNT
    targets = max(1.0, arc) if scenario == "swarm" else 1.0
    return per_second * targets


def collect_measurements(dps_arena) -> dict:
    """Матрица замеров: оружие × уровень 1..max × сценарий.

    Свежий инстанс на каждый замер: оружие накапливает состояние
    (тайминги замаха, снаряды), которое ломает следующий прогон.
    """
    measurements = {}
    for name, weapon_class in WEAPONS:
        max_level = weapon_class().max_level
        for level in range(1, max_level + 1):
            for scenario, positions in SCENARIOS.items():
                key = (name, level, scenario)
                weapon = leveled(weapon_class, level)
                measurements[key] = dps_arena(weapon, positions, SECONDS)
    return measurements


def print_report(measurements):
    print(f"\nDPS-отчёт по уровням ({SECONDS} c, без критов/элементов/DoT):")
    print(f"{'оружие':<20}{'focus':>8}{'swarm':>8}{'теория f/s':>16}")
    for name, _ in WEAPONS:
        max_level = WEAPON_BY_NAME[name]().max_level
        for level in range(1, max_level + 1):
            weapon = leveled(WEAPON_BY_NAME[name], level)
            focus = measurements[(name, level, "focus")]["dps"]
            swarm = measurements[(name, level, "swarm")]["dps"]
            theory = (
                theoretical_dps(weapon, "focus"),
                theoretical_dps(weapon, "swarm"),
            )
            label = f"{name} L{level}"
            print(
                f"{label:<20}{focus:>8.1f}{swarm:>8.1f}"
                f"{theory[0]:>7.1f}/{theory[1]:<7.1f}"
            )


def test_dps_matrix_by_level(dps_arena):
    """Матрица уровней: замер в полосе 0.5x-2x от теории конфига.

    Поломка механики оружия (перестал стрелять, потерял цели,
    прокачка не меняет DPS) роняет тест; правка цифр конфига -
    нет, теория пересчитывается из показателей оружия сама.
    """
    measurements = collect_measurements(dps_arena)
    print_report(measurements)

    for (name, level, scenario), result in measurements.items():
        weapon = leveled(WEAPON_BY_NAME[name], level)
        expected = theoretical_dps(weapon, scenario)
        assert result["dps"] > 0, (name, level, scenario)
        assert expected * 0.5 <= result["dps"] <= expected * 2.0, (
            name,
            level,
            scenario,
            expected,
            result["dps"],
        )


def test_focus_invariant_bullet_leads(dps_arena):
    """Соло-цель (уровень 1): самонаводящаяся пуля - лучший соло-урон"""
    focus = {
        name: dps_arena(weapon_class(), FOCUS_POSITIONS, SECONDS)
        for name, weapon_class in WEAPONS
    }
    for name, result in focus.items():
        if name != "magic_bullet":
            assert focus["magic_bullet"]["dps"] > result["dps"], (
                name,
                focus["magic_bullet"]["dps"],
                result["dps"],
            )


def test_swarm_invariant_aura_leads(dps_arena):
    """Толпа (уровень 1): кольцо пламени бьёт все 12 целей каждый тик -
    максимум площади. Порядок melee (коса/топор) сознательно не
    фиксируется - он балансируется руками, полосы от теории это уже
    покрывают"""
    swarm = {
        name: dps_arena(weapon_class(), swarm_dummies(), SECONDS)
        for name, weapon_class in WEAPONS
    }
    for name, result in swarm.items():
        if name != "ring_of_fire":
            assert swarm["ring_of_fire"]["dps"] > result["dps"], (
                name,
                swarm["ring_of_fire"]["dps"],
                result["dps"],
            )


def test_bullet_does_not_scale_with_crowd(dps_arena):
    """Пуля бьёт максимум max_projectiles целей: толпа ей не помогает"""
    focus = dps_arena(MagicBulletWeapon(), FOCUS_POSITIONS, SECONDS)
    swarm = dps_arena(MagicBulletWeapon(), swarm_dummies(), SECONDS)
    assert swarm["dps"] <= focus["dps"] * 3.5


def test_dps_is_deterministic(dps_arena):
    """Тот же seed - тот же замер: база для сравнения ребалансов"""
    first = dps_arena(RingOfFireWeapon(), FOCUS_POSITIONS, SECONDS)
    second = dps_arena(RingOfFireWeapon(), FOCUS_POSITIONS, SECONDS)
    assert first["dps"] == second["dps"]
    assert first["hits"] == second["hits"]
