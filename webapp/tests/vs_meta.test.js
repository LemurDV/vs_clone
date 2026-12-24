/**
 * Итерация 2 «Выживача» (docs/design/vs_core_spec.md §12–§13):
 * зелье здоровья, тиры сложности, метадерево (цена, применение к забегу),
 * миграция сейв-блоба и строки эффектов карт прокачки.
 */
import { describe, it, expect } from 'vitest'
import {
  POTION, COIN_CHANCE, PLAYER_BASE, multipliersAt, tierMult, potionDrop, weaponDelta,
} from '../logic.js'
import {
  META_TREE, TREE_BY_ID, treeCost, treeFrom, applyMetaTree, migrateBlob, bankRunOp,
} from '../meta.js'
import { createRun, killEnemy, stepRun, runResult } from '../run.js'

// rand по очереди значений; когда очередь пуста — 0.99 (не крит, не монета, не зелье)
function seqRand(values) {
  const q = [...values]
  return () => (q.length ? q.shift() : 0.99)
}

function freshPlayer() {
  return {
    hp: 90, maxHp: 100, baseDamage: 2.5, critChance: 0, magnet: 50,
    hpRegen: 0, expBoost: 1, coinChance: COIN_CHANCE, weapons: {}, passives: {},
  }
}

describe('Тир сложности (spec §12)', () => {
  it('множители старта из таблицы сложностей', () => {
    expect(tierMult(1)).toEqual({ hp: 1, dmg: 1 })
    expect(tierMult(2)).toEqual({ hp: 1.3, dmg: 1.15 })
    expect(tierMult(3)).toEqual({ hp: 1.6, dmg: 1.3 })
    expect(tierMult(4)).toEqual({ hp: 2, dmg: 1.5 })
  })

  it('тир 1 — текущее поведение итерации 1', () => {
    expect(multipliersAt(0)).toEqual({ hp: 1, dmg: 1, xp: 1, speed: 1, tier: 1 })
  })

  it('стартовый тир фиксирован, минутный рост по его таблице', () => {
    const m = multipliersAt(0, 3)
    expect(m.tier).toBe(3)
    expect(m.hp).toBeCloseTo(1.6, 10)
    expect(m.dmg).toBeCloseTo(1.3, 10)
    const later = multipliersAt(120000, 3)
    expect(later.tier).toBe(3)
    expect(later.hp).toBeCloseTo(1.6 + 0.35 * 2, 10)
    expect(later.dmg).toBeCloseTo(1.3 + 0.18 * 2, 10)
  })

  it('забег на «Сложной» спавнит усиленных врагов', () => {
    const run = createRun(seqRand([0.1]), { tier: 3 })
    stepRun(run, 27)   // первый спавн на 400 мс; 0.1 → slime
    expect(run.enemies.length).toBe(1)
    expect(run.enemies[0].hp).toBe(Math.trunc(60 * 1.6))
    expect(run.enemies[0].dmg).toBe(Math.trunc(8 * 1.3))
  })
})

describe('Зелье здоровья (spec §12)', () => {
  it('шансы: обычные 10%, элита всегда', () => {
    expect(POTION.dropChance).toBe(0.1)
    expect(potionDrop(() => 0.05, false)).toBe(true)
    expect(potionDrop(() => 0.15, false)).toBe(false)
    expect(potionDrop(() => 0.999, true)).toBe(true)
  })

  it('убийство обычного врага: бросок монеты, затем бросок зелья', () => {
    const run = createRun(() => 0.99)
    run.rand = seqRand([0.9, 0.05])
    const e = { id: 1, type: 'slime', x: 10, y: 10, hp: 0, maxHp: 60, dmg: 8, xp: 2, speed: 0.5, size: 25, elite: false, minion: false, rarity: null }
    killEnemy(run, e)
    expect(run.coinsArr).toHaveLength(0)
    expect(run.potions).toHaveLength(1)
  })

  it('обычный враг без удачи зелья не роняет ничего', () => {
    const run = createRun(seqRand([]))
    run.rand = seqRand([0.9, 0.5])
    killEnemy(run, { id: 2, type: 'slime', x: 0, y: 0, hp: 0, maxHp: 60, dmg: 8, xp: 2, speed: 0.5, size: 25, elite: false, minion: false, rarity: null })
    expect(run.coinsArr).toHaveLength(0)
    expect(run.potions).toHaveLength(0)
  })

  it('элита роняет зелье всегда', () => {
    const run = createRun(seqRand([]))
    run.rand = seqRand([0.99])
    killEnemy(run, { id: 3, type: 'slime', x: 0, y: 0, hp: 0, maxHp: 60, dmg: 8, xp: 2, speed: 0.5, size: 35, elite: true, minion: false, rarity: 'rare' })
    expect(run.potions).toHaveLength(1)
  })

  it('подбор лечит 10 HP и всплывает «+10»', () => {
    const run = createRun(seqRand([]))
    const p = run.player
    p.hp = 50
    run.potions.push({ id: 7, x: p.x, y: p.y })
    stepRun(run, 1)
    expect(p.hp).toBe(60)
    expect(run.potions).toHaveLength(0)
    expect(run.pops).toHaveLength(1)
    expect(run.pops[0].text).toBe('+10')
  })

  it('магнит тянет зелье', () => {
    const run = createRun(seqRand([]))
    const p = run.player
    p.hp = 50
    run.potions.push({ id: 8, x: p.x + 40, y: p.y })
    stepRun(run, 30)
    expect(run.potions).toHaveLength(0)
    expect(p.hp).toBe(60)
  })
})

describe('Метадерево (spec §13)', () => {
  it('восемь апгрейдов с именем, максимумом и ценой', () => {
    expect(META_TREE.map((u) => u.id)).toEqual([
      'base_health', 'base_damage', 'crit_chance', 'magnet_radius',
      'hp_regen', 'coin_luck', 'exp_gain', 'gem_hunting',
    ])
    expect(TREE_BY_ID.base_health).toMatchObject({ name: 'Живучесть', max: 5, base: 50, growth: 25 })
    expect(TREE_BY_ID.coin_luck).toMatchObject({ name: 'Золотодобытчик', max: 5, base: 200, growth: 150 })
  })

  it('цена следующего уровня: base + growth × куплено', () => {
    expect(treeCost('base_health', 0)).toBe(50)
    expect(treeCost('base_health', 1)).toBe(75)
    expect(treeCost('base_health', 4)).toBe(150)
    expect(treeCost('crit_chance', 9)).toBe(775)
    expect(treeCost('base_damage', 0)).toBe(75)
  })

  it('применение к игроку перед забегом', () => {
    const p = applyMetaTree(freshPlayer(), {
      base_health: 1, base_damage: 2, crit_chance: 1, magnet_radius: 1,
      hp_regen: 1, coin_luck: 3, exp_gain: 2,
    })
    expect(p.maxHp).toBe(110)
    expect(p.hp).toBe(100)          // +10 HP и лечит
    expect(p.baseDamage).toBe(4.5)
    expect(p.critChance).toBeCloseTo(0.005, 10)
    expect(p.magnet).toBe(70)
    expect(p.hpRegen).toBe(1)
    expect(p.coinChance).toBeCloseTo(0.3, 10)
    expect(p.expBoost).toBeCloseTo(1.2, 10)
  })

  it('пустое дерево не меняет игрока', () => {
    const p = applyMetaTree(freshPlayer(), {})
    expect(p).toMatchObject({ maxHp: 100, hp: 90, baseDamage: 2.5, critChance: 0, magnet: 50, hpRegen: 0, expBoost: 1 })
  })

  it('забег стартует со статами дерева и шансом монеты', () => {
    const run = createRun(seqRand([]), { tree: { base_health: 2, base_damage: 1, coin_luck: 2 } })
    expect(run.player.maxHp).toBe(120)
    expect(run.player.hp).toBe(120)
    expect(run.player.baseDamage).toBe(3.5)
    expect(run.player.coinChance).toBeCloseTo(0.25, 10)
  })

  it('coin_luck повышает шанс монеты в бою', () => {
    const run = createRun(seqRand([]), { tree: { coin_luck: 2 } })
    run.rand = seqRand([0.16])
    killEnemy(run, { id: 4, type: 'slime', x: 0, y: 0, hp: 0, maxHp: 60, dmg: 8, xp: 2, speed: 0.5, size: 25, elite: false, minion: false, rarity: null })
    expect(run.coinsArr).toHaveLength(1)   // 0.16 < 0.25, но > базовых 0.15
  })
})

describe('Миграция блоба', () => {
  it('старый блоб {version, gold, runs} → новая форма', () => {
    expect(migrateBlob({ version: 1, gold: 30, runs: 2 })).toEqual({
      version: 5, gold: 30, runs: 2, tier: 1,
      tree: { base_health: 0, base_damage: 0, crit_chance: 0, magnet_radius: 0, hp_regen: 0, coin_luck: 0, exp_gain: 0, gem_hunting: 0 },
      owned_weapons: ['magic_bullet'],
      materials: { scraps_common: 0, scraps_rare: 0, scraps_epic: 0, scraps_legendary: 0 },
      gems: { fire: 0, toxic: 0, blood: 0, water: 0, wind: 0 },
      sockets: {}, inventory: [], equipped_items: {},
      auto_salvage: [],
    })
  })

  it('блоб итерации 1 {runs, coins}: coins → gold', () => {
    const b = migrateBlob({ runs: 3, coins: 40 })
    expect(b.gold).toBe(40)
    expect(b.runs).toBe(3)
    expect(b.tier).toBe(1)
  })

  it('дерево обрезается до максимума, тир вне 1–4 → 1, тир 4 принимается', () => {
    const b = migrateBlob({ gold: 5, runs: 0, tier: 7, tree: { base_health: 2, crit_chance: 99, unknown: 3 } })
    expect(b.tier).toBe(1)
    expect(migrateBlob({ tier: 4 }).tier).toBe(4)
    expect(b.tree.base_health).toBe(2)
    expect(b.tree.crit_chance).toBe(10)
    expect(Object.keys(b.tree)).toHaveLength(8)
  })

  it('пустой блоб — нули', () => {
    expect(migrateBlob(undefined)).toMatchObject({ version: 5, gold: 0, runs: 0, tier: 1 })
  })
})

describe('Банкинг забега в мету (main.py bank_run_results)', () => {
  const item = { uid: 5, slotId: 'body', rarity: 'blue', affixes: [{ statId: 'base_damage', value: 2 }] }

  it('золото и тряпки × множитель тира, самоцветы и предметы — как есть', () => {
    const blob = migrateBlob({ gold: 10, materials: { scraps_common: 1 }, gems: { fire: 2 } })
    bankRunOp(blob, {
      tier: 3,   // Сложная: ×1.5
      gold: 101,                       // → int(151.5) = 151
      materials: { scraps_common: 3, scraps_rare: 1 },   // → 4 (int(4.5)), 1
      gems: { fire: 2, water: 1 },
      items: [item],
    })
    expect(blob.gold).toBe(161)
    // в банке было 1, дроп 3 → 1 + int(4.5) = 5
    expect(blob.materials).toEqual({ scraps_common: 5, scraps_rare: 1, scraps_epic: 0, scraps_legendary: 0 })
    expect(blob.gems).toEqual({ fire: 4, toxic: 0, blood: 0, water: 1, wind: 0 })
    expect(blob.inventory).toEqual([item])
  })

  it('множитель по тирам: ×1 / ×1.25 / ×1.5 / ×2, обрезка до целого', () => {
    const gold = (tier, coins) => {
      const blob = migrateBlob({})
      bankRunOp(blob, { tier, gold: coins, materials: {}, gems: {}, items: [] })
      return blob.gold
    }
    expect(gold(1, 10)).toBe(10)
    expect(gold(2, 10)).toBe(12)     // int(12.5)
    expect(gold(3, 10)).toBe(15)
    expect(gold(4, 7)).toBe(14)
  })

  it('итог забега (runResult): тир и собранное, копии коллекций', () => {
    const run = createRun(seqRand([]), { tier: 4 })
    run.coinsCollected = 55
    run.materialsCollected.scraps_rare = 2
    run.gemsCollected.fire = 1
    run.itemsCollected.push(item)
    const result = runResult(run)
    expect(result).toEqual({
      tier: 4, gold: 55, materials: { scraps_rare: 2 }, gems: { fire: 1 }, items: [item],
    })
    expect(result.materials).not.toBe(run.materialsCollected)
    expect(result.items).not.toBe(run.itemsCollected)
  })
})

describe('Строки эффектов карт', () => {
  it('ножи по уровням: урон, нож каждые чётные, откат до пола 300', () => {
    expect(weaponDelta('knives', 0)).toBe('урон 3 · откат 600 мс')
    expect(weaponDelta('knives', 1)).toBe('+2 урона · +1 нож · −100 мс')
    expect(weaponDelta('knives', 2)).toBe('+2 урона · −100 мс')
    expect(weaponDelta('knives', 3)).toBe('+2 урона · +1 нож · −100 мс')
    expect(weaponDelta('knives', 4)).toBe('+2 урона')   // откат на полу 300
  })

  it('пуля и топор по своим правилам', () => {
    expect(weaponDelta('magic_bullet', 1)).toBe('+2 урона · +1 пуля · −30 мс')
    expect(weaponDelta('axe', 1)).toBe('+3 урона · +25 пкс · −100 мс')
  })

  it('у всех семи апгрейдов дерева непустая подпись эффекта', () => {
    for (const u of META_TREE) expect(u.delta.length).toBeGreaterThan(0)
  })
})
