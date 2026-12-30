"""Снапшот констант ядра «Выживача» для теста паритета веб-порта.

Экспортирует константные таблицы ядра в webapp/parity.json. Тест
webapp/tests/vs_parity.test.js сверяет файл с экспортами webapp/logic.js:
изменение константы ядра роняет JS-тест, пока порт не обновлён.

Запуск из корня репозитория: python tools/dump_constants.py
"""

import inspect
import json
import os
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Оружия в конструкторах строят pygame-поверхности и шрифты - headless
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame


pygame.init()

from entities.enemy_rarity import ELITE_RARITIES
from entities.entity import Entity
from settings.elements import (
    BLOOD_CHANCE_STEP,
    BLOOD_DAMAGE_STEP,
    BLOOD_HEAL_STEP,
    FIRE_EFFECT_STEP,
    FIRE_MAX_CHANCE,
    GEM_DROP_CHANCES,
    GEM_IDS,
    GEM_NIGHTMARE_TIER,
    GEM_UPGRADE_GOLD_BASE,
    TOXIC_CHANCE_STEP,
    TOXIC_DAMAGE_STEP,
    WATER_CHANCE_STEP,
    WATER_SPLASH_RADIUS,
    WATER_SPLASH_RATIO,
    WIND_CRIT_STEP,
)
from settings.enemies import (
    AFFIX_FIRE_DAMAGE,
    AFFIX_FIRE_RADIUS,
    AFFIX_MORTAR_INTERVAL,
    AFFIX_MORTAR_SPEED_RATIO,
    AFFIX_REFLECT_RATIO,
    AFFIX_SUMMON_INTERVAL,
    AFFIX_SUMMON_SPREAD,
    AFFIX_SWIFT_MAX_SPEED_BONUS,
    AFFIX_TELEPORT_INTERVAL,
    AFFIX_TELEPORT_MAX_DISTANCE,
    AFFIX_TELEPORT_MIN_DISTANCE,
    DESPAWN_DISTANCE,
    DIFFICULTY_EXP_PER_MINUTE,
    DIFFICULTY_SPEED_PER_MINUTE,
    DIFFICULTY_TIERS,
    ELITE_AGGRO_RADIUS,
    ELITE_COIN_BONUS_PER_TIER,
    ELITE_DESPAWN_DISTANCE,
    ELITE_PACK_MAX,
    ELITE_PACK_MIN,
    ELITE_PACK_SPREAD,
    ELITE_SIZE_RATIO,
    ENEMY_HALF_SIZE_MARGIN,
    ENEMY_PROJECTILE_LIFETIME,
    ENEMY_PROJECTILE_MAX_DISTANCE,
    ENEMY_PROJECTILE_SPEED,
    ENEMY_TYPES,
    MAX_ENEMIES_EXTRA_PER_LEVEL,
    MINION_HEALTH_RATIO,
    RANGED_SHOOT_COOLDOWN,
    RANGED_SHOOT_RANGE,
    SPAWN_MAX_DISTANCE,
    SPAWN_MIN_DISTANCE,
)
from settings.items import (
    AFFIX_POOLS,
    AFFIX_RANGES,
    AFFIX_STAT_NAMES,
    ELITE_ITEM_DROPS_BY_TIER,
    EQUIPMENT_DROP_CHANCE_BY_TIER,
    ITEM_RARITIES,
    MATERIAL_SYNTHESIS_CHAIN,
    MATERIAL_SYNTHESIS_RATE,
    NORMAL_ITEM_RARITY_WEIGHTS_BY_TIER,
    REROLL_COST,
    SALVAGE_REWARDS,
    STAT_ORDER,
    TIER_REWARD_MULTIPLIERS,
)
from settings.loot import (
    ELITE_DROP_TABLE,
    MIMIC_COIN_CHANCE,
    MIMIC_COIN_VALUE_MULTIPLIER,
)
from settings.player import (
    BASE_EXPERIENCE,
    EXPERIENCE_MULTIPLIER,
    LEVEL_UP_HEAL_PERCENT,
    MAGNET_RADIUS,
    MAX_PASSIVES,
    MAX_WEAPONS,
    PLAYER_HEALTH,
    PLAYER_SPEED,
)
from settings.weapons import FROST_SLOW_DURATION, FROST_SLOW_FACTOR
from systems.effect_manager import EffectManager
from systems.loot_system import LootSystem


def player_base():
    """База игрока и ступени левелапа (entities/player.py)"""
    from entities.player import Player

    player = Player(0, 0)
    return {
        "maxHp": PLAYER_HEALTH,
        "speed": PLAYER_SPEED,
        "magnet": MAGNET_RADIUS,
        "baseDamage": 2.5,
        "critChance": 0.0,
        "critDamage": 1.5,
        "xpStart": BASE_EXPERIENCE,
        "xpMultiplier": EXPERIENCE_MULTIPLIER,
        "xpHealPercent": LEVEL_UP_HEAL_PERCENT,
        # каждые 5 уровней: experience_multiplier += 0.2, damage += 0.1
        "levelUpXpStep": 0.2,
        "levelUpDamageStep": 0.1,
        "maxWeapons": MAX_WEAPONS,
        "maxPassives": MAX_PASSIVES,
        "hpRegen": player.hp_regen,
        "vampire": player.vampire,
        "critVampire": player.crit_vampire,
        "expBoost": player.exp_boost,
        "damageMultiplier": player.damage_multiplier,
        "sizeMult": player.size_multiplier,
        "cooldownMult": player.cooldown_multiplier,
        "bonusProjectiles": player.bonus_projectiles,
    }


def enemy_types():
    out = {}
    for key, enemy in ENEMY_TYPES.items():
        out[key] = {
            "w": enemy.width,
            "h": enemy.height,
            "hp": enemy.health,
            "dmg": enemy.damage,
            "xp": enemy.experience,
            "speed": enemy.speed,
            "weight": enemy.spawn_weight,
            "minTier": enemy.min_tier,
        }
    return out


def difficulty_tiers():
    out = {}
    for tier, data in DIFFICULTY_TIERS.items():
        out[str(tier)] = {
            "name": data.name,
            "hpStart": data.health_start,
            "hpPerMin": data.health_per_minute,
            "dmgStart": data.damage_start,
            "dmgPerMin": data.damage_per_minute,
            "spawnMs": data.spawn_rate_ms,
            "capBase": data.max_enemies_base,
            "eliteEveryMs": data.elite_interval_ms,
            "eliteMax": data.elite_max_on_map,
            "eliteWeights": list(data.elite_rarity_weights),
        }
    return out


def elite_rarities():
    """Модификаторы элиток + монеты из таблицы дропа (JS RARITIES)"""
    out = {}
    for profile in ELITE_RARITIES.values():
        out[profile.drop_key] = {
            "hp": profile.health_multiplier,
            "dmg": profile.damage_multiplier,
            "xp": profile.experience_multiplier,
            "coins": list(ELITE_DROP_TABLE[profile.drop_key]["coins"]),
            "affixCount": profile.affix_count,
        }
    return out


def affixes():
    """Аффиксы элиток (entities/enemy_affixes.py + settings/enemies.py)"""
    return {
        "fire": {"radius": AFFIX_FIRE_RADIUS, "damage": AFFIX_FIRE_DAMAGE},
        "summoner": {"interval": AFFIX_SUMMON_INTERVAL, "spread": AFFIX_SUMMON_SPREAD},
        "swift": {"maxBonus": AFFIX_SWIFT_MAX_SPEED_BONUS},
        "teleporter": {
            "interval": AFFIX_TELEPORT_INTERVAL,
            "minDist": AFFIX_TELEPORT_MIN_DISTANCE,
            "maxDist": AFFIX_TELEPORT_MAX_DISTANCE,
        },
        "mortar": {"interval": AFFIX_MORTAR_INTERVAL, "speedRatio": AFFIX_MORTAR_SPEED_RATIO},
        "reflect": {"ratio": AFFIX_REFLECT_RATIO},
    }


def elite_pack():
    return {
        "size": ELITE_SIZE_RATIO,
        "packMin": ELITE_PACK_MIN,
        "packMax": ELITE_PACK_MAX,
        "spread": ELITE_PACK_SPREAD,
        "minionRatio": MINION_HEALTH_RATIO,
        "aggroDist": ELITE_AGGRO_RADIUS,
        "coinTierFactor": ELITE_COIN_BONUS_PER_TIER,
    }


def elite_scraps():
    table = ELITE_DROP_TABLE["rare"]
    return {"chance": table["scraps_chance"], "count": list(table["scraps"])}


def loot_base():
    """Базовые шансы лута LootSystem + мимик и зелье"""
    chances = LootSystem().drop_chances
    return {
        "coinChance": chances["coin"],
        "potionChance": chances["health_potion"],
        "potionEliteChance": ELITE_DROP_TABLE["rare"]["potion"],
        "potionHeal": 10,
        "coinValueRange": [1, 3],
        "mimicCoinChance": MIMIC_COIN_CHANCE,
        "mimicCoinMultiplier": MIMIC_COIN_VALUE_MULTIPLIER,
    }


def status_spec():
    specs = {
        "bleed": EffectManager.create_bleed_effect(None, damage_per_tick=1),
        "poison": EffectManager.create_poison_effect(None, damage_per_tick=1),
        "burn": EffectManager.create_burn_effect(None, base_damage=1),
        "slow": EffectManager.create_slow_effect(
            FROST_SLOW_FACTOR, FROST_SLOW_DURATION
        ),
    }
    return {
        key: {
            "tickInterval": effect.tick_interval,
            "duration": effect.duration,
            "maxStacks": effect.max_stack_count,
            **({"slowFactor": effect.speed_factor} if key == "slow" else {}),
        }
        for key, effect in specs.items()
    }


def elements():
    return {
        "fire": {"chanceStep": FIRE_EFFECT_STEP, "maxChance": FIRE_MAX_CHANCE, "dotStep": FIRE_EFFECT_STEP},
        "toxic": {"chanceStep": TOXIC_CHANCE_STEP, "dotStep": TOXIC_DAMAGE_STEP},
        "blood": {"chanceStep": BLOOD_CHANCE_STEP, "dotStep": BLOOD_DAMAGE_STEP, "healStep": BLOOD_HEAL_STEP},
        "water": {"chanceStep": WATER_CHANCE_STEP, "splashRadius": WATER_SPLASH_RADIUS, "splashRatio": WATER_SPLASH_RATIO},
        "wind": {"critStep": WIND_CRIT_STEP},
    }


def gems():
    return {
        "ids": sorted(GEM_IDS),
        "nightmareTier": GEM_NIGHTMARE_TIER,
        "dropChances": dict(GEM_DROP_CHANCES),
        "upgradeGoldBase": GEM_UPGRADE_GOLD_BASE,
    }


def weapons():
    from weapons.axe_weapon import AxeWeapon
    from weapons.frost_aura_weapon import FrostAuraWeapon
    from weapons.knife_weapon import KnifeWeapon
    from weapons.laser_beam_weapon import LaserBeamWeapon
    from weapons.lightning_ball_weapon import LightningBallWeapon
    from weapons.magic_bullet_weapon import MagicBulletWeapon
    from weapons.railgun_weapon import RailgunWeapon
    from weapons.ring_of_fire_weapon import RingOfFireWeapon
    from weapons.scythe import ScytheWeapon
    from weapons.spike_ring_weapon import SpikeRingWeapon
    from weapons.types.lightning_ball_projectile import LightningBallProjectile
    from weapons.types.projectile import Projectile

    knife = KnifeWeapon()
    bullet = MagicBulletWeapon()
    axe = AxeWeapon()
    ring = RingOfFireWeapon()
    laser = LaserBeamWeapon()
    ball = LightningBallWeapon()
    scythe = ScytheWeapon()
    spikes = SpikeRingWeapon()
    frost = FrostAuraWeapon()
    railgun = RailgunWeapon()
    projectile = Projectile(0, 0, None, 1)
    ball_projectile = LightningBallProjectile(0, 0, 0, 1, 1, 300)

    def chances(weapon):
        out = {}
        if weapon.causes_bleeding_chance:
            out["bleedChance"] = weapon.causes_bleeding_chance
        if weapon.causes_burn_chance:
            out["burnChance"] = weapon.causes_burn_chance
        return out

    def upgradable(weapon):
        # Оружие не качается (level_up возвращает False) - в пуле прокачки
        # не участвует. Проба - на отдельном инстансе, чтобы не прокачать
        # оружие, у которого снимаем статы
        return type(weapon)().level_up() is not False

    def ranged_spec(weapon, radius):
        return {
            "maxLevel": weapon.max_level,
            "upgradable": upgradable(weapon),
            "level1": {
                "damage": weapon.damage,
                "cooldown": weapon.cooldown,
                "count": weapon.max_projectiles,
                "speed": weapon.bullet_speed if hasattr(weapon, "bullet_speed") else weapon.knife_speed,
                **({"radius": radius} if radius is not None else {}),
                **({"maxDist": weapon.max_distance} if hasattr(weapon, "max_distance") else {}),
            },
            **chances(weapon),
        }

    def melee_spec(weapon, inner=False):
        level1 = {
            "damage": weapon.damage,
            "cooldown": weapon.cooldown,
            "range": weapon.attack_range,
            "angle": weapon.attack_angle,
            "swingMs": weapon.attack_duration,
        }
        if inner:
            level1["inner"] = weapon.attack_min_range
        spec = {"maxLevel": weapon.max_level, "upgradable": upgradable(weapon), "level1": level1, **chances(weapon)}
        return spec

    return {
        "knives": ranged_spec(knife, None),
        "magic_bullet": ranged_spec(bullet, projectile.radius),
        "axe": melee_spec(axe, inner=True),
        "ring_of_fire": {
            "maxLevel": ring.max_level,
            "upgradable": upgradable(ring),
            "level1": {"damage": ring.damage, "cooldown": ring.cooldown, "radius": ring.radius},
        },
        "laser_beam": {
            "maxLevel": laser.max_level,
            "upgradable": upgradable(laser),
            "level1": {
                "damage": laser.damage,
                "cooldown": laser.cooldown,
                "count": laser.beam_count,
                "length": laser.beam_length,
                "width": laser.beam_width,
                "sweepMs": laser.beam_duration,
                "gateMs": laser.damage_interval,
            },
        },
        "lightning_ball": {
            "maxLevel": ball.max_level,
            "upgradable": upgradable(ball),
            "level1": {
                "damage": ball.damage,
                "cooldown": ball.cooldown,
                "count": ball.max_projectiles,
                "speed": ball.ball_speed,
                "radius": ball_projectile.radius,
                "pulseMs": ball.pulse_interval,
                "pulseRadius": ball.aoe_radius,
            },
        },
        "scythe": melee_spec(scythe),
        "spike_ring": {
            "maxLevel": spikes.max_level,
            "upgradable": upgradable(spikes),
            "level1": {
                "damage": spikes.damage,
                "cooldown": spikes.hit_interval,
                "count": spikes.spike_count,
                "orbit": spikes.orbit_radius,
                "spikeRadius": spikes.spike_radius,
                "rotationMs": spikes.rotation_period,
                "hitInterval": spikes.hit_interval,
            },
        },
        "frost_aura": {
            "maxLevel": frost.max_level,
            "upgradable": upgradable(frost),
            "level1": {
                "damage": frost.damage,
                "cooldown": frost.zone_tick,
                "slowRadius": frost.slow_radius,
                "slowFactor": frost.slow_factor,
                "slowMs": frost.slow_duration,
                "zoneRadius": frost.zone_radius,
                "zoneLifetimeMs": frost.zone_lifetime,
                "spawnMs": frost.zone_spawn_interval,
                "maxZones": frost.max_zones,
                "enemyTargetChance": frost.enemy_target_chance,
            },
        },
        "railgun": {
            "maxLevel": railgun.max_level,
            "upgradable": upgradable(railgun),
            "level1": {
                "damage": railgun.damage,
                "cooldown": railgun.cooldown,
                "count": railgun.beam_count(),
                "length": railgun.beam_length,
                "width": railgun.beam_width,
                "beamMs": railgun.beam_duration,
            },
        },
    }


def item_rarities():
    return {
        rarity.id: {"name": rarity.name, "color": list(rarity.color), "affixCount": rarity.affix_count}
        for rarity in ITEM_RARITIES
    }


def elite_item_drops():
    out = []
    for tier_table in ELITE_ITEM_DROPS_BY_TIER:
        row = {}
        for drop_key, (chance, weights) in tier_table.items():
            row[drop_key] = {"chance": chance, "weights": weights}
        out.append(row)
    return out


def salvage_rewards():
    return {rarity: {"matId": mat, "count": count} for rarity, (mat, count) in SALVAGE_REWARDS.items()}


def reroll_cost():
    return {rarity: {"matId": mat, "count": count} for rarity, (mat, count) in REROLL_COST.items()}


def material_synthesis():
    return {
        "rate": MATERIAL_SYNTHESIS_RATE,
        "chain": dict(MATERIAL_SYNTHESIS_CHAIN),
    }


def affix_stat_names():
    return {stat: {"name": full, "short": short} for stat, (full, short) in AFFIX_STAT_NAMES.items()}


def affix_ranges():
    return {
        stat: {rarity: list(bounds) for rarity, bounds in by_rarity.items()}
        for stat, by_rarity in AFFIX_RANGES.items()
    }


def build_snapshot():
    return {
        "_comment": (
            "Снапшот констант ядра vs_clone для webapp/tests/vs_parity.test.js. "
            "Регенерация: python tools/dump_constants.py"
        ),
        "playerBase": player_base(),
        "enemyTypes": enemy_types(),
        "difficultyTiers": difficulty_tiers(),
        "perMinute": {"xp": DIFFICULTY_EXP_PER_MINUTE, "speed": DIFFICULTY_SPEED_PER_MINUTE},
        "spawn": {
            "minDist": SPAWN_MIN_DISTANCE,
            "maxDist": SPAWN_MAX_DISTANCE,
            "capPerLevel": MAX_ENEMIES_EXTRA_PER_LEVEL,
            "despawnDist": DESPAWN_DISTANCE,
            "eliteDespawnDist": ELITE_DESPAWN_DISTANCE,
        },
        "elite": elite_pack(),
        "eliteRarities": elite_rarities(),
        "affixes": affixes(),
        "eliteScraps": elite_scraps(),
        "enemyRadius": inspect.signature(Entity.__init__).parameters["radius"].default,
        "ranged": {
            "range": RANGED_SHOOT_RANGE,
            "cooldownMs": RANGED_SHOOT_COOLDOWN,
            "speed": ENEMY_PROJECTILE_SPEED,
            "maxDist": ENEMY_PROJECTILE_MAX_DISTANCE,
            "lifeMs": ENEMY_PROJECTILE_LIFETIME,
        },
        "halfSizeMargin": ENEMY_HALF_SIZE_MARGIN,
        "lootBase": loot_base(),
        "statusSpec": status_spec(),
        "elements": elements(),
        "gems": gems(),
        "weapons": weapons(),
        "itemRarities": item_rarities(),
        "affixPools": {
            slot: list(pools) for slot, pools in sorted(AFFIX_POOLS.items())
        },
        "affixStatNames": affix_stat_names(),
        "statOrder": list(STAT_ORDER),
        "affixRanges": affix_ranges(),
        "equipmentDropChanceByTier": list(EQUIPMENT_DROP_CHANCE_BY_TIER),
        "normalItemRarityWeightsByTier": NORMAL_ITEM_RARITY_WEIGHTS_BY_TIER,
        "eliteItemDropsByTier": elite_item_drops(),
        "salvageRewards": salvage_rewards(),
        "rerollCost": reroll_cost(),
        "materialSynthesis": material_synthesis(),
        "tierRewardMultipliers": list(TIER_REWARD_MULTIPLIERS),
    }


def main():
    # get_image грузит спрайты по относительным путям от корня репозитория
    os.chdir(ROOT)
    # convert_alpha в get_image требует режима видео; dummy-драйвер без окна
    pygame.display.set_mode((1, 1))
    snapshot = build_snapshot()
    out_path = ROOT / "webapp" / "parity.json"
    with open(out_path, "w", encoding="utf-8") as file:
        json.dump(snapshot, file, ensure_ascii=False, indent=2, sort_keys=False)
        file.write("\n")
    print(f"OK: {out_path}")


if __name__ == "__main__":
    main()
