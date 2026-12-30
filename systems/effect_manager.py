from dataclasses import dataclass
from enum import Enum

from settings import BLEED, BURN, LIGHT_BLUE, POISON


class EffectType(Enum):
    BLEED = "bleed"
    POISON = "poison"
    BURN = "burn"
    SLOW = "slow"


@dataclass
class StatusEffect:
    effect_type: EffectType
    damage_per_tick: int
    max_damage_per_tick: int
    tick_interval: int  # ms
    duration: int  # ms
    color: tuple
    current_stack_count: int = 1
    max_stack_count: int = 3
    last_tick_time: int = 0
    start_time: int = 0
    active: bool = True
    # Множитель скорости передвижения (SLOW: 0.6 - враг ползёт)
    speed_factor: float = 1.0
    # База урона тика до стаков: стаки считаются как база x стаки
    base_damage_per_tick: int = 0


class EffectManager:
    @staticmethod
    def create_bleed_effect(source_weapon, damage_per_tick: int | None = None):
        """Кровотечение: тик каждые 2с, 14с, до 3 стаков.

        Без параметра - оружие (bleed_damage x2), с параметром -
        явный урон тика (элемент Крови: доля урона оружия).
        """
        if damage_per_tick is None:
            damage_per_tick = source_weapon.bleed_damage * 2
        return StatusEffect(
            effect_type=EffectType.BLEED,
            damage_per_tick=damage_per_tick,
            base_damage_per_tick=damage_per_tick,
            max_damage_per_tick=damage_per_tick * 3,
            max_stack_count=3,
            tick_interval=2_000,
            duration=14_000,
            color=BLEED,
        )

    @staticmethod
    def create_poison_effect(source_weapon, damage_per_tick: int | None = None):
        """Яд: тик каждую 1с, 10с, до 5 стаков.

        Без параметра - оружие (poison_damage), с параметром -
        явный урон тика (элемент Токсика: доля урона оружия).
        """
        if damage_per_tick is None:
            damage_per_tick = source_weapon.poison_damage
        return StatusEffect(
            effect_type=EffectType.POISON,
            damage_per_tick=damage_per_tick,
            base_damage_per_tick=damage_per_tick,
            max_damage_per_tick=damage_per_tick * 5,
            max_stack_count=5,
            tick_interval=1_000,
            duration=10_000,
            color=POISON,
        )

    @staticmethod
    def create_burn_effect(source_weapon, base_damage: int = 1):
        return StatusEffect(
            effect_type=EffectType.BURN,
            damage_per_tick=base_damage,
            base_damage_per_tick=base_damage,
            # Кап по числу стаков (легендарки расширяют кап в apply_effect)
            max_damage_per_tick=base_damage * 4,
            max_stack_count=4,
            tick_interval=500,
            duration=8_000,
            color=BURN,
        )

    @staticmethod
    def create_slow_effect(speed_factor: float, duration: int):
        """Замедление: урона не наносит, гасит скорость передвижения.

        Не стакается (max_stack_count = 1): попадание в зону
        замедления обновляет только длительность.
        """
        return StatusEffect(
            effect_type=EffectType.SLOW,
            damage_per_tick=0,
            max_damage_per_tick=0,
            max_stack_count=1,
            tick_interval=duration,
            duration=duration,
            color=LIGHT_BLUE,
            speed_factor=speed_factor,
        )
