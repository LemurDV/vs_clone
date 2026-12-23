/**
 * Снапшот-тест паритета: webapp/parity.json — экспорт констант ядра vs_clone
 * (tools/dump_constants.py). Любое изменение константы ядра роняет тест,
 * пока порт в logic.js не обновлён. Регенерация снапшота — осознанный шаг
 * вместе с правкой порта.
 */
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import {
  PLAYER_BASE, ENEMY_TYPES, TIERS, PER_MINUTE, SPAWN, ELITE, RARITIES, RANGED,
  ENEMY_RADIUS, ENEMY_HALF_SIZE_MARGIN, COIN_CHANCE, POTION, WEAPONS,
  STATUS_SPEC, ELEMENTS, GEM_IDS, GEM_DROP_CHANCES,   ITEM_RARITIES,
  AFFIX_POOLS, AFFIX_STAT_NAMES, AFFIX_RANGES, EQUIPMENT_DROP_CHANCE_BY_TIER,
  NORMAL_ITEM_RARITY_WEIGHTS_BY_TIER, ELITE_ITEM_DROPS_BY_TIER, STAT_ORDER,
  SALVAGE_REWARDS, REROLL_COST,   ELITE_SCRAPS, rollScraps, xpLevelUp, MAX_WEAPONS, MAX_PASSIVES,
  AFFIX, AFFIX_POOL, pickAffixes,
} from '../logic.js'
import { gemUpgradeCost } from '../meta.js'
import { createRun, killEnemy } from '../run.js'

const parity = JSON.parse(
  readFileSync(join(dirname(fileURLToPath(import.meta.url)), '..', 'parity.json'), 'utf8'),
)

const STATUS_BY_KEY = { bleed: 'BLEED', poison: 'POISON', burn: 'BURN' }

describe('Паритет констант ядра (parity.json ↔ logic.js)', () => {
  it('база игрока', () => {
    const behavioral = new Set(['levelUpXpStep', 'levelUpDamageStep'])
    const separate = { maxWeapons: MAX_WEAPONS, maxPassives: MAX_PASSIVES }
    for (const [key, value] of Object.entries(parity.playerBase)) {
      if (behavioral.has(key)) continue
      const actual = key in separate ? separate[key] : PLAYER_BASE[key]
      expect(actual, `PLAYER_BASE.${key}`).toBe(value)
    }
  })

  it('ступени левелапа: +0.2 опыта и +0.1 урона каждые 5 уровней', () => {
    const player = {
      level: 1, exp: 99, needed: 50, maxHp: 100, hp: 10,
      xpMult: PLAYER_BASE.xpMultiplier, damageMultiplier: PLAYER_BASE.damageMultiplier,
    }
    for (let i = 0; i < 5; i++) xpLevelUp(player)
    expect(player.xpMult).toBe(PLAYER_BASE.xpMultiplier + parity.playerBase.levelUpXpStep)
    expect(player.damageMultiplier).toBe(PLAYER_BASE.damageMultiplier + parity.playerBase.levelUpDamageStep)
  })

  it('пул врагов: статы и минимальная сложность', () => {
    const js = Object.fromEntries(Object.entries(ENEMY_TYPES).map(([key, e]) => [key, {
      w: e.w, h: e.h, hp: e.hp, dmg: e.dmg, xp: e.xp, speed: e.speed, weight: e.weight, minTier: e.minTier,
    }]))
    expect(js).toEqual(parity.enemyTypes)
  })

  it('сложности: старт, минутный рост, спавн, элитки', () => {
    // rewardMult сверяется ниже со снапшотом tierRewardMultipliers
    const tiers = Object.fromEntries(Object.entries(TIERS).map(([tier, t]) => {
      const { rewardMult, ...rest } = t
      return [tier, rest]
    }))
    expect(tiers).toEqual(parity.difficultyTiers)
  })

  it('спавн, минутный рост, элитный пак, радиус врага, стрелки', () => {
    expect(SPAWN).toEqual(parity.spawn)
    expect(PER_MINUTE).toEqual(parity.perMinute)
    expect(ELITE).toEqual(parity.elite)
    expect(ENEMY_RADIUS).toBe(parity.enemyRadius)
    expect(ENEMY_HALF_SIZE_MARGIN).toBe(parity.halfSizeMargin)
    for (const key of Object.keys(parity.ranged)) {
      expect(RANGED[key], `RANGED.${key}`).toBe(parity.ranged[key])
    }
  })

  it('редкости элиток с монетами из таблицы дропа и числом аффиксов', () => {
    expect(RARITIES).toEqual(parity.eliteRarities)
  })

  it('аффиксы элиток: константы поведения', () => {
    expect(AFFIX).toEqual(parity.affixes)
    expect(AFFIX_POOL).toEqual(['fire', 'summoner', 'swift', 'teleporter', 'mortar', 'reflect'])
  })

  it('тряпки с элиток: шанс и количество', () => {
    expect(ELITE_SCRAPS.chance).toBe(parity.eliteScraps.chance)
    expect(rollScraps(() => 0, 'rare')).toEqual({
      matId: 'scraps_rare', count: parity.eliteScraps.count[0],
    })
    expect(rollScraps(() => parity.eliteScraps.chance - 1e-9, 'epic')).toEqual({
      matId: 'scraps_epic', count: parity.eliteScraps.count[1],
    })
    expect(rollScraps(() => parity.eliteScraps.chance, 'legendary')).toBeNull()
  })

  it('монеты и зелья: шансы, лечение, диапазон стоимости', () => {
    expect(COIN_CHANCE).toBe(parity.lootBase.coinChance)
    expect(POTION.dropChance).toBe(parity.lootBase.potionChance)
    expect(POTION.dropElite).toBe(parity.lootBase.potionEliteChance)
    expect(POTION.heal).toBe(parity.lootBase.potionHeal)
    expect(parity.lootBase.coinValueRange).toEqual([1, 3])
  })

  it('мимик: шанс монет 0.5 и множитель ×2 (killEnemy)', () => {
    const rand = () => 0.4
    const mimic = createRun(rand, {})
    killEnemy(mimic, { type: 'mimic_chest', x: 0, y: 0, xp: 1, elite: false })
    // монета есть (0.4 < 0.5), стоимость 2×2: randInt(1,3)=2, множитель мимика
    expect(mimic.coinsArr).toHaveLength(1)
    expect(mimic.coinsArr[0].value).toBe(parity.lootBase.mimicCoinMultiplier * 2)

    const plain = createRun(rand, {})
    killEnemy(plain, { type: 'slime', x: 0, y: 0, xp: 1, elite: false })
    expect(plain.coinsArr).toHaveLength(0) // 0.4 ≥ 0.15 — монеты нет
  })

  it('статусы: интервал тика, длительность, стаки', () => {
    for (const [key, spec] of Object.entries(parity.statusSpec)) {
      expect(STATUS_SPEC[STATUS_BY_KEY[key]], key).toEqual(spec)
    }
  })

  it('элементы: шансы и коэффициенты по уровням 1..5', () => {
    const el = parity.elements
    for (let level = 1; level <= 5; level++) {
      expect(ELEMENTS.fire.chance(level), `fire.chance(${level})`)
        .toBe(Math.min(el.fire.maxChance, el.fire.chanceStep * level))
      expect(ELEMENTS.fire.dot(10, level), `fire.dot(10, ${level})`)
        .toBe(Math.max(1, Math.trunc(10 * el.fire.dotStep * level)))
      expect(ELEMENTS.toxic.chance(level)).toBe(Math.min(1, el.toxic.chanceStep * level))
      expect(ELEMENTS.toxic.dot(10, level)).toBe(Math.max(1, Math.trunc(10 * el.toxic.dotStep * level)))
      expect(ELEMENTS.blood.chance(level)).toBe(Math.min(1, el.blood.chanceStep * level))
      expect(ELEMENTS.blood.dot(10, level)).toBe(Math.max(1, Math.trunc(10 * el.blood.dotStep * level)))
      expect(ELEMENTS.blood.heal(10, level)).toBe(Math.max(1, Math.trunc(10 * el.blood.healStep * level)))
      expect(ELEMENTS.water.chance(level)).toBe(Math.min(1, el.water.chanceStep * level))
      expect(ELEMENTS.water.splash(10, level)).toBe(Math.max(1, Math.trunc(10 * el.water.splashRatio)))
    }
    expect(ELEMENTS.water.splashRadius).toBe(el.water.splashRadius)
    expect(ELEMENTS.wind.critStep).toBe(el.wind.critStep)
  })

  it('самоцветы: id, шансы дропа, цена прокачки', () => {
    expect(GEM_IDS).toEqual(parity.gems.ids)
    for (let level = 1; level <= parity.gems.dropMaxLevel; level++) {
      expect(GEM_DROP_CHANCES[level - 1][0], `epic L${level}`).toBe(parity.gems.dropChances.epic[level - 1])
      expect(GEM_DROP_CHANCES[level - 1][1], `legendary L${level}`).toBe(parity.gems.dropChances.legendary[level - 1])
      expect(gemUpgradeCost(level)).toEqual({
        gems: level, gold: parity.gems.upgradeGoldBase * level,
      })
    }
  })

  it('оружия: базовые статы уровня 1', () => {
    const js = Object.fromEntries(Object.keys(parity.weapons).map((key) => {
      const spec = WEAPONS[key]
      const out = {
        maxLevel: spec.maxLevel,
        // у источника upgradable = level_up() не возвращает False (косы-эволюции)
        upgradable: spec.maxLevel > 1,
        level1: { ...spec.level1 },
      }
      delete out.level1.maxCount // в источнике квота залпа = count
      if (spec.bleedChance) out.bleedChance = spec.bleedChance
      if (spec.burnChance) out.burnChance = spec.burnChance
      return [key, out]
    }))
    expect(js).toEqual(parity.weapons)
  })

  it('редкости предметов и аффиксы', () => {
    expect(ITEM_RARITIES).toEqual(parity.itemRarities)
    expect(AFFIX_POOLS).toEqual(parity.affixPools)
    expect(AFFIX_STAT_NAMES).toEqual(parity.affixStatNames)
    expect(STAT_ORDER).toEqual(parity.statOrder)
    expect(AFFIX_RANGES).toEqual(parity.affixRanges)
  })

  it('дроп предметов по тирам, разбор и реролл', () => {
    expect(EQUIPMENT_DROP_CHANCE_BY_TIER).toEqual(parity.equipmentDropChanceByTier)
    expect(NORMAL_ITEM_RARITY_WEIGHTS_BY_TIER).toEqual(parity.normalItemRarityWeightsByTier)
    expect(ELITE_ITEM_DROPS_BY_TIER).toEqual(parity.eliteItemDropsByTier)
    expect(SALVAGE_REWARDS).toEqual(parity.salvageRewards)
    expect(REROLL_COST).toEqual(parity.rerollCost)
  })

  it('множитель награды за забег по тирам (банкинг в мету)', () => {
    for (let tier = 1; tier <= 4; tier++) {
      expect(TIERS[tier].rewardMult, `TIERS[${tier}].rewardMult`)
        .toBe(parity.tierRewardMultipliers[tier - 1])
    }
  })
})
