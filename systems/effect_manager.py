from dataclasses import dataclass
from enum import Enum

from settings import BLEED, BURN, POISON


class EffectType(Enum):
    BLEED = "bleed"
    POISON = "poison"
    BURN = "burn"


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
            max_damage_per_tick=base_damage * 8,
            max_stack_count=4,
            tick_interval=500,
            duration=8_000,
            color=BURN,
        )
