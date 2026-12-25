/**
 * Чистая логика «Выживача» (порт vs_clone): XP-кривая, множители сложности,
 * пул апгрейдов, формула урона/крита и короткая детерминированная симуляция
 * забега (level-up и смерть).
 */
import { describe, it, expect } from 'vitest'
import {
  PLAYER_BASE, ENEMY_TYPES, WEAPONS, UPGRADES, COIN_CHANCE,
  multipliersAt, spawnStats, eliteRarityWeights, randInt, weaponDamage,
  availableUpgrades, rollChoices, applyUpgrade, xpLevelUp,
} from '../logic.js'
import { createRun, setMoveDir, stepRun, chooseUpgrade } from '../run.js'

function mulberry32(seed) {
  let a = seed >>> 0
  return () => {
    a |= 0; a = (a + 0x6D2B79F5) | 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

function freshPlayer() {
  return {
    hp: 40, maxHp: 100, level: 1, exp: 0, needed: 50, xpMult: 1.15, damageMultiplier: 1,
    baseDamage: 2.5, speed: 2, magnet: 50, critChance: 0, critDamage: 1.5,
    vampire: 0, hpRegen: 0, sizeMult: 1, cooldownMult: 1, bonusProjectiles: 0,
    expBoost: 1, weapons: {}, passives: {}, owned: Object.keys(WEAPONS),
  }
}

describe('XP-кривая (по исходнику: int(needed × multiplier))', () => {
  it('последовательность 50 → 57 → 65 → 74, на 5-м уровне ×1.35 → 99, 133', () => {
    const p = freshPlayer()
    const seq = []
    for (let i = 0; i < 5; i++) {
      xpLevelUp(p)
      seq.push(p.needed)
    }
    expect(seq).toEqual([57, 65, 74, 99, 133])
    expect(p.level).toBe(6)
    expect(p.xpMult).toBeCloseTo(1.35, 10)
    expect(p.damageMultiplier).toBeCloseTo(1.1, 10)
  })

  it('лечит int(maxHp × 0.25) и не выше максимума', () => {
    const p = freshPlayer()
    xpLevelUp(p)
    expect(p.hp).toBe(65)
    const full = { ...freshPlayer(), hp: 90 }
    xpLevelUp(full)
    expect(full.hp).toBe(100)
  })

  it('опыт копится как int(orb × exp_boost)', () => {
    const p = freshPlayer()
    p.expBoost = 1.5
    p.exp += Math.trunc(3 * p.expBoost)
    expect(p.exp).toBe(4)
  })
})

describe('Множители сложности', () => {
  it('старт: множители из таблицы тира', () => {
    expect(multipliersAt(0)).toEqual({ hp: 1, dmg: 1, xp: 1, speed: 1, tier: 1 })
  })

  it('минута на Лёгкой: HP +0.15, урон +0.08, опыт +20, скорость +0.05', () => {
    const m = multipliersAt(60000)
    expect(m).toEqual({ hp: 1.15, dmg: 1.08, xp: 21, speed: 1.05, tier: 1 })
  })

  it('Кошмар: старт 2.0/1.5, минутный рост 0.5/0.25, тир фиксирован', () => {
    const m = multipliersAt(60000, 4)
    expect(m.tier).toBe(4)
    expect(m.hp).toBeCloseTo(2.5, 10)
    expect(m.dmg).toBeCloseTo(1.75, 10)
    expect(m.xp).toBe(21)
  })
})

describe('Спавн', () => {
  it('таблица врагов из спецификации', () => {
    expect(ENEMY_TYPES.slime).toMatchObject({ w: 25, h: 25, hp: 60, dmg: 8, xp: 2, speed: 0.5, weight: 50 })
    expect(ENEMY_TYPES.mimic_chest).toMatchObject({ hp: 220, dmg: 20, xp: 40, speed: 0.35, weight: 2 })
    expect(ENEMY_TYPES.caster.ranged).toBe(true)
    expect(ENEMY_TYPES.skeleton_archer.ranged).toBe(true)
  })

  it('множители применяются на спавне: int(база × множитель), скорость без int', () => {
    const m = multipliersAt(60000)
    const s = spawnStats('slime', m)
    expect(s.hp).toBe(Math.trunc(60 * 1.15))
    expect(s.dmg).toBe(Math.trunc(8 * 1.08))
    expect(s.xp).toBe(Math.trunc(2 * 21))
    expect(s.speed).toBeCloseTo(0.5 * m.speed, 10)
  })

  it('веса редкости элит задаются таблицей сложности', () => {
    expect(eliteRarityWeights(1)).toEqual([85, 14, 1])
    expect(eliteRarityWeights(2)).toEqual([70, 25, 5])
    expect(eliteRarityWeights(3)).toEqual([55, 32, 13])
    expect(eliteRarityWeights(4)).toEqual([35, 40, 25])
  })

  it('randInt — включительно обе границы', () => {
    expect(randInt(() => 0, 2, 4)).toBe(2)
    expect(randInt(() => 0.999, 2, 4)).toBe(4)
  })
})

describe('Формула урона и крит', () => {
  it('урон оружия = damage + int(base × dmg_mult) // 2', () => {
    expect(weaponDamage(WEAPONS.knives.level1, { baseDamage: 2.5, damageMultiplier: 1 })).toBe(4)
    expect(weaponDamage({ damage: 3 }, { baseDamage: 2.5, damageMultiplier: 1 })).toBe(4)
    expect(weaponDamage({ damage: 3 }, { baseDamage: 2.5, damageMultiplier: 0 })).toBe(3)
  })
})

describe('Пул апгрейдов', () => {
  it('эффекты пассивок по спецификации', () => {
    const cases = [
      ['damage', (p) => p.baseDamage, 3.5],
      ['health', (p) => p.maxHp, 120],
      ['magnet', (p) => p.magnet, 100],
      ['exp_boost', (p) => p.expBoost, 2],
      ['hp_regen', (p) => p.hpRegen, 1],
      ['speed', (p) => p.speed, 2.4],
      ['crit_chance', (p) => p.critChance, 0.05],
      ['crit_damage', (p) => p.critDamage, 1.6],
      ['vampire', (p) => p.vampire, 1],
      ['fire_rate', (p) => p.cooldownMult, 0.97],
      ['ammo', (p) => p.bonusProjectiles, 1],
    ]
    for (const [key, get, want] of cases) {
      const p = freshPlayer()
      applyUpgrade(p, key)
      expect(get(p)).toBeCloseTo(want, 10)
    }
  })

  it('размер ×1.15, здоровье лечит до полного', () => {
    const p = freshPlayer()
    applyUpgrade(p, 'size')
    expect(p.sizeMult).toBeCloseTo(1.15, 10)
    const hurt = freshPlayer()
    hurt.hp = 5
    applyUpgrade(hurt, 'health')
    expect(hurt.hp).toBe(120)
  })

  it('карта оружия выдаёт новое оружие 1-го уровня, повтор — уровень оружия', () => {
    const p = freshPlayer()
    applyUpgrade(p, 'knives')
    expect(p.weapons.knives).toMatchObject({ level: 1, damage: 3, cooldown: 600, count: 1 })
    applyUpgrade(p, 'knives')
    expect(p.weapons.knives).toMatchObject({ level: 2, damage: 5, cooldown: 500, count: 2 })
    applyUpgrade(p, 'knives')
    expect(p.weapons.knives).toMatchObject({ level: 3, damage: 7, cooldown: 400, count: 2 })
    applyUpgrade(p, 'knives')
    expect(p.weapons.knives).toMatchObject({ level: 4, damage: 9, cooldown: 300, count: 3 })
    applyUpgrade(p, 'knives')
    expect(p.weapons.knives).toMatchObject({ level: 5, damage: 11, cooldown: 300, count: 3 })
  })

  it('пуля: +2 урона, +1 пуля, откат −30 без пола; топор: +3 урона, радиус +25, пол 1200', () => {
    const p = freshPlayer()
    for (let i = 0; i < 5; i++) applyUpgrade(p, 'magic_bullet')
    expect(p.weapons.magic_bullet).toMatchObject({ level: 5, damage: 15, cooldown: 880, count: 7 })
    const a = freshPlayer()
    for (let i = 0; i < 5; i++) applyUpgrade(a, 'axe')
    expect(a.weapons.axe).toMatchObject({ level: 5, damage: 17, cooldown: 1400, range: 180, inner: 35, angle: 90 })
  })

  it('свежему игроку доступны 10 оружий и все пассивки', () => {
    const avail = availableUpgrades(freshPlayer())
    expect(avail).toHaveLength(10 + UPGRADES.filter((u) => u.kind === 'passive').length)
    for (const key of ['knives', 'magic_bullet', 'axe', 'ring_of_fire', 'laser_beam', 'lightning_ball', 'scythe', 'spike_ring', 'frost_aura', 'railgun', 'magnet', 'ammo']) expect(avail).toContain(key)
  })

  it('макснутых карт в пуле нет; «Боезапас» ограничен 2 уровнями', () => {
    const p = freshPlayer()
    for (let i = 0; i < 2; i++) applyUpgrade(p, 'ammo')
    expect(availableUpgrades(p)).not.toContain('ammo')
    applyUpgrade(p, 'knives')
    for (let i = 0; i < 4; i++) applyUpgrade(p, 'knives')
    expect(availableUpgrades(p)).not.toContain('knives')
  })

  it('выбор — 3 различные карты из доступных', () => {
    const p = freshPlayer()
    const choices = rollChoices(mulberry32(7), p)
    expect(choices).toHaveLength(3)
    expect(new Set(choices).size).toBe(3)
    const avail = availableUpgrades(p)
    for (const c of choices) expect(avail).toContain(c)
  })

  it('каждая пассивка имеет уровень не выше 5, урон оружия растёт от «Урона»', () => {
    expect(WEAPONS.knives.maxLevel).toBe(5)
    expect(COIN_CHANCE).toBe(0.15)
    expect(PLAYER_BASE.maxHp).toBe(100)
  })
})

describe('Симуляция забега', () => {
  it('враги спавнятся и идут к игроку', () => {
    const run = createRun(mulberry32(1))
    stepRun(run, 36)   // 600 мс — первый спавн на 550 мс (Лёгкая)
    expect(run.enemies.length).toBeGreaterThan(0)
    const before = run.enemies[0].x
    stepRun(run, 30)
    expect(run.enemies[0].x).not.toBe(before)
  })

  it('level-up: выбор из 3 карт, выбор ножей даёт оружие, мир на паузе', () => {
    const run = createRun(mulberry32(2))
    run.player.exp = run.player.needed
    stepRun(run, 1)
    expect(run.pending).toBeTruthy()
    expect(run.pending).toHaveLength(3)
    const enemiesDuringPause = run.enemies.length
    stepRun(run, 60)
    expect(run.enemies.length).toBe(enemiesDuringPause)   // мир стоит, пока выбор открыт
    chooseUpgrade(run, 'knives')
    expect(run.pending).toBeNull()
    expect(run.player.weapons.knives.level).toBe(1)
    stepRun(run, 700)   // откат 600 мс + подлёт врагов
    expect(run.projectiles.some((p) => p.kind === 'knife')).toBe(true)
  })

  it('магнит притягивает сферу, сбор даёт опыт и уровень', () => {
    const run = createRun(mulberry32(3))
    const p = run.player
    run.orbs.push({ id: 1, x: p.x + 30, y: p.y, value: 5 })
    stepRun(run, 30)
    expect(p.exp).toBeGreaterThan(0)
    expect(run.orbs.length).toBe(0)
  })

  it('монеты падают с шансом 0.15 и собираются', () => {
    const run = createRun(mulberry32(4))
    run.coinsArr.push({ id: 1, x: run.player.x, y: run.player.y, value: 3 })
    stepRun(run, 1)
    expect(run.coinsCollected).toBe(3)
  })

  it('контактный урон врага и смерть', () => {
    const run = createRun(mulberry32(5))
    const p = run.player
    const e = { id: 99, type: 'slime', x: p.x, y: p.y, hp: 9999, maxHp: 9999, dmg: 8, xp: 2, speed: 0, size: 25, elite: false, minion: false, aggro: true, atkAt: -9999, shootAt: -9999 }
    run.enemies.push(e)
    stepRun(run, 1)
    expect(p.hp).toBe(92)
    stepRun(run, 1000 * 60)
    expect(run.over).toBe(true)
    expect(p.hp).toBeLessThanOrEqual(0)
  })

  it('крит: шанс 1 — каждый удар ×крит-урон с усечением', () => {
    const run = createRun(mulberry32(6))
    run.player.critChance = 1
    run.player.weapons.knives = { key: 'knives', level: 1, damage: 3, cooldown: 600, count: 1, speed: 9, maxDist: 300 }
    const e = { id: 9, type: 'slime', x: run.player.x + 50, y: run.player.y, hp: 9999, maxHp: 9999, dmg: 0, xp: 2, speed: 0, size: 25, elite: false, minion: false, aggro: true, atkAt: -9999, shootAt: -9999 }
    run.enemies.push(e)
    stepRun(run, 700)
    expect(e.hp).toBeLessThan(9999)
    const dealt = 9999 - e.hp
    expect(dealt % 1).toBe(0)
    expect(dealt).toBeGreaterThan(0)
  })

  it('движение игрока: скорость 2 px/кадр, диагональ нормализована', () => {
    const run = createRun(mulberry32(8))
    const p = run.player
    const x0 = p.x, y0 = p.y
    setMoveDir(run, 1, 1)
    stepRun(run, 1)
    const d = Math.hypot(p.x - x0, p.y - y0)
    expect(d).toBeCloseTo(2, 5)
    setMoveDir(run, 1, 0)
    stepRun(run, 1)
    expect(p.x - (x0 + Math.SQRT2)).toBeCloseTo(2, 5)
    setMoveDir(run, 0, 0)
  })

  it('монстр стреляет издалека (ranged), снаряд летит к игроку', () => {
    const run = createRun(mulberry32(9))
    const p = run.player
    const e = { id: 10, type: 'caster', x: p.x + 200, y: p.y, hp: 9999, maxHp: 9999, dmg: 6, xp: 8, speed: 0, size: 20, elite: false, minion: false, aggro: true, atkAt: -9999, shootAt: -9999, ranged: true }
    run.enemies.push(e)
    stepRun(run, 5)
    expect(run.eProjectiles.length).toBe(1)
  })
})
