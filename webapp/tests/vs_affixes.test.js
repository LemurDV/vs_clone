/**
 * Аффиксы элиток — зеркало tests/test_affixes.py: телепорт, мортира,
 * отражение, призыватель, быстрый, огненный и выбор набора аффиксов.
 */
import { describe, expect, it } from 'vitest'
import { AFFIX, AFFIX_POOL, RARITIES, pickAffixes, RANGED } from '../logic.js'
import { createRun, stepRun, damageEnemy } from '../run.js'

// rand по очереди значений; когда очередь пуста — 0.99 (не крит, не монета)
function seqRand(values) {
  const q = [...values]
  return () => (q.length ? q.shift() : 0.99)
}

function stubEnemy(state, extra = {}) {
  return {
    id: state.nextId++, type: 'slime', x: 0, y: 0, hp: 60, maxHp: 60, dmg: 8,
    xp: 2, speed: 0.5, size: 25, aggro: false, elite: true, minion: false,
    rarity: 'rare', leaderId: null, atkAt: -Infinity, shootAt: -Infinity,
    ranged: false, affixes: [], speedBase: 0.5, ...extra,
  }
}

describe('Выбор аффиксов (pick_affixes)', () => {
  it('пул из 6, выбор уникален и укладывается в count', () => {
    expect(AFFIX_POOL).toHaveLength(6)
    for (let i = 0; i < 30; i++) {
      const picked = pickAffixes(seqRand([0, 0.1, 0.2]), 3)
      expect(picked).toHaveLength(3)
      expect(new Set(picked).size).toBe(3)
      for (const key of picked) expect(AFFIX_POOL).toContain(key)
    }
  })

  it('count больше пула — не больше 6, редкости задают число аффиксов', () => {
    expect(pickAffixes(() => 0, 9)).toHaveLength(6)
    expect(RARITIES.rare.affixCount).toBe(1)
    expect(RARITIES.epic.affixCount).toBe(2)
    expect(RARITIES.legendary.affixCount).toBe(3)
  })
})

describe('Телепортатор', () => {
  it('без агро стоит на месте, в бою рывок на кольцо 100–200', () => {
    const run = createRun(seqRand([]), {})
    const p = run.player
    const e = stubEnemy(run, {
      x: p.x + 1000, y: p.y,
      affixes: [{ key: 'teleporter', lastAt: -Infinity }],
    })
    run.enemies.push(e)

    stepRun(run, 1)   // не агрится — стоит на месте
    expect(e.x).toBe(p.x + 1000)
    expect(e.y).toBe(p.y)

    e.aggro = true
    stepRun(run, 1)
    const d = Math.hypot(e.x - p.x, e.y - p.y)
    // враг успевает шагнуть к игроку после рывка
    expect(d).toBeGreaterThanOrEqual(AFFIX.teleporter.minDist - 1)
    expect(d).toBeLessThanOrEqual(AFFIX.teleporter.maxDist + 1)
  })

  it('ждёт интервал между рывками', () => {
    const run = createRun(seqRand([]), {})
    const p = run.player
    const e = stubEnemy(run, {
      x: p.x + 500, y: p.y, aggro: true,
      affixes: [{ key: 'teleporter', lastAt: run.t }],
    })
    run.enemies.push(e)
    stepRun(run, 1)   // интервал не прошёл — только преследование
    expect(Math.hypot(e.x - p.x, e.y - p.y)).toBeGreaterThan(AFFIX.teleporter.maxDist)
  })
})

describe('Мортирщик', () => {
  it('не агрится — не стреляет; в бою медленный снаряд по игроку', () => {
    const run = createRun(seqRand([]), {})
    const p = run.player
    const e = stubEnemy(run, {
      x: p.x + 400, y: p.y,
      affixes: [{ key: 'mortar', lastAt: -Infinity }],
    })
    run.enemies.push(e)

    stepRun(run, 1)
    expect(run.eProjectiles).toHaveLength(0)

    e.aggro = true
    stepRun(run, 1)
    expect(run.eProjectiles).toHaveLength(1)
    const projectile = run.eProjectiles[0]
    expect(projectile.dmg).toBe(e.dmg)
    // медленный снаряд: половина скорости обычного вражеского
    expect(projectile.speed).toBe(RANGED.speed * AFFIX.mortar.speedRatio)
    expect(projectile.speed).toBeLessThan(RANGED.speed)
  })
})

describe('Отражающий', () => {
  it('возвращает часть урона игроку', () => {
    const run = createRun(seqRand([]), {})
    const e = stubEnemy(run, { x: 400, y: 300, affixes: [{ key: 'reflect', lastAt: 0 }] })
    run.enemies.push(e)
    damageEnemy(run, e, 100)
    expect(run.player.hp).toBe(100 - Math.trunc(100 * AFFIX.reflect.ratio))
  })

  it('нулевой урон не отражается', () => {
    const run = createRun(seqRand([]), {})
    const e = stubEnemy(run, { x: 400, y: 300, affixes: [{ key: 'reflect', lastAt: 0 }] })
    run.enemies.push(e)
    damageEnemy(run, e, 0)
    expect(run.player.hp).toBe(100)
  })
})

describe('Призыватель', () => {
  it('зовёт усиленную свиту рядом с собой: доля редкости от базовых статов', () => {
    const run = createRun(seqRand([0.1]), {})
    const e = stubEnemy(run, {
      x: 400, y: 300, rarity: 'epic',
      affixes: [{ key: 'summoner', lastAt: -Infinity }],
    })
    run.enemies.push(e)
    stepRun(run, 1)

    const minions = run.enemies.filter((m) => m !== e)
    expect(minions).toHaveLength(1)
    const minion = minions[0]
    expect(minion.elite).toBe(false)
    expect(minion.leaderId).toBe(e.id)
    // slime 60 HP × эпик 7 × 0.5 = 210; свита призывателя без тир-множителей
    expect(minion.maxHp).toBe(Math.trunc(60 * 7 * 0.5))
    expect(minion.size).toBe(Math.trunc(25 * 1.4 * 0.8))
    expect(Math.hypot(minion.x - e.x, minion.y - e.y))
      .toBeLessThanOrEqual(AFFIX.summoner.spread * Math.SQRT2 + 2)
  })

  it('свита стоит, пока игрок вне радиуса агрессии, агрится с пачкой', () => {
    const run = createRun(seqRand([0.1]), {})
    const p = run.player
    const e = stubEnemy(run, {
      x: p.x + 900, y: p.y,
      affixes: [{ key: 'summoner', lastAt: -Infinity }],
    })
    run.enemies.push(e)
    stepRun(run, 1)
    const minion = run.enemies.find((m) => m !== e)
    expect(minion.aggro).toBe(false)

    // игрок подошёл к свите — агрится вся пачка, включая призывателя
    p.x = minion.x - 150
    p.y = minion.y
    stepRun(run, 1)
    expect(minion.aggro).toBe(true)
    expect(e.aggro).toBe(true)
  })
})

describe('Быстрый', () => {
  it('скорость растёт с потерей здоровья, максимум +80%', () => {
    const run = createRun(seqRand([]), {})
    const e = stubEnemy(run, { hp: 60, affixes: [{ key: 'swift', lastAt: 0 }] })
    run.enemies.push(e)
    stepRun(run, 1)
    expect(e.speed).toBeCloseTo(0.5, 10)   // полное HP — без бонуса

    e.hp = 30
    stepRun(run, 1)
    expect(e.speed).toBeCloseTo(0.5 * (1 + AFFIX.swift.maxBonus * 0.5), 10)
  })
})

describe('Огненный', () => {
  it('взрыв при смерти бьёт игрока рядом', () => {
    const run = createRun(seqRand([]), {})
    const p = run.player
    const e = stubEnemy(run, { x: p.x, y: p.y, affixes: [{ key: 'fire', lastAt: 0 }] })
    run.enemies.push(e)
    damageEnemy(run, e, 100)
    expect(p.hp).toBe(100 - AFFIX.fire.damage)
  })

  it('игрок вне радиуса взрыва не получает урона', () => {
    const run = createRun(seqRand([]), {})
    const p = run.player
    const e = stubEnemy(run, {
      x: p.x + AFFIX.fire.radius + 1, y: p.y,
      affixes: [{ key: 'fire', lastAt: 0 }],
    })
    run.enemies.push(e)
    damageEnemy(run, e, 100)
    expect(p.hp).toBe(100)
  })
})
