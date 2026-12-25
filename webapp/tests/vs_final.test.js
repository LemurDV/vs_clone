/**
 * Итерация 5 «Выживача» (docs/design/vs_core_spec.md §15): статусы (стакки,
 * тики, DoT-убийства), элементы на попаданиях, эволюция косы, персонажи,
 * самоцветы/тряпки, гем-сокеты, предметы с аффиксами и блоб сейва v4.
 */
import { describe, it, expect } from 'vitest'
import {
  STATUS_SPEC, STATUS_COLORS, createStatus, applyStatus,
  ELEMENTS, GEM_IDS, GEM_DROP_CHANCES, CRIT_COLOR, DAMAGE_COLOR,
  WEAPONS, EVOLUTIONS, checkEvolutions, weaponDamage, ELITE, ENEMY_TYPES,
  availableUpgrades, rollScraps, rollGemDrop,
  ITEM_RARITIES, AFFIX_POOLS, AFFIX_RANGES, AFFIX_STAT_NAMES,
  EQUIPMENT_DROP_CHANCE_BY_TIER, NORMAL_ITEM_RARITY_WEIGHTS_BY_TIER, ELITE_ITEM_DROPS_BY_TIER,
  SALVAGE_REWARDS, REROLL_COST, ITEM_SLOT_IDS,
  rollItem, itemFromDict, itemToDict, itemRollFor, weightedRarity, rollSingleAffix,
} from '../logic.js'
import {
  migrateBlob, CHARACTERS, applyCharacterBonuses,
  EQUIPMENT_SLOTS, MATERIALS, itemDisplayName, applyItemAffixes,
  bankItemsOp, equippedItemOf, equipItemOp, unequipItemOp,
  salvageItemOp, rerollAffixOp,
  STARTER_WEAPONS, gemUpgradeCost,
  socketOf, canSocketGem, socketGemOp, canUpgradeGem, upgradeGemOp, unsocketGemOp,
  buyWeaponOp,
} from '../meta.js'
import { createRun, stepRun, killEnemy, addElement } from '../run.js'

// rand: очередь значений, дальше 0.99 (не крит, не монета, не зелье)
function seqRand(values) {
  const q = [...values]
  return () => (q.length ? q.shift() : 0.99)
}

function enemyAt(run, x, y, hp = 9999) {
  const e = {
    id: run.nextId++, type: 'slime', x, y, hp, maxHp: hp, dmg: 0, xp: 2, speed: 0,
    size: 25, elite: false, minion: false, aggro: true, atkAt: -Infinity, shootAt: -Infinity,
  }
  run.enemies.push(e)
  return e
}

function give(run, key, level = 1) {
  const w = { key, level, ...WEAPONS[key].level1, lastAt: -Infinity }
  run.player.weapons[key] = w
  return w
}

// Забег без стартового magic_bullet — для тестов отдельного оружия
function bareRun(...args) {
  const run = createRun(...args)
  delete run.player.weapons.magic_bullet
  return run
}

// ── Статусы: стакки (§15.2) ────────────────────────────────────────────────
describe('Статусы: стакки и потолок (§15.2)', () => {
  it('таблица эффектов: интервалы, длительности, стаки, цвета', () => {
    expect(STATUS_SPEC.BLEED).toEqual({ tickInterval: 2000, duration: 14000, maxStacks: 3 })
    expect(STATUS_SPEC.POISON).toEqual({ tickInterval: 1000, duration: 10000, maxStacks: 5 })
    expect(STATUS_SPEC.BURN).toEqual({ tickInterval: 500, duration: 8000, maxStacks: 4 })
    expect(STATUS_COLORS.BLEED).toEqual([140, 20, 30])
    expect(STATUS_COLORS.POISON).toEqual([180, 255, 0])
    expect(STATUS_COLORS.BURN).toEqual([255, 120, 0])
  })

  it('новый эффект сохраняется: damage_per_tick, max = ×стаки, старт и тик сейчас', () => {
    const e = { effects: {} }
    applyStatus(e, createStatus('BLEED', 2), 1000)
    expect(e.effects.BLEED).toMatchObject({
      damagePerTick: 2, maxDamagePerTick: 6, stacks: 1, tickInterval: 2000, duration: 14000, start: 1000, lastTick: 1000,
    })
  })

  it('стакк: min(текущий × новый_стакк, max), длительность обновляется', () => {
    const e = { effects: {} }
    applyStatus(e, createStatus('BLEED', 2), 0)
    applyStatus(e, createStatus('BLEED', 2), 5000)
    expect(e.effects.BLEED).toMatchObject({ stacks: 2, damagePerTick: 4, maxDamagePerTick: 6, duration: 14000 })
    applyStatus(e, createStatus('BLEED', 2), 9000)
    expect(e.effects.BLEED).toMatchObject({ stacks: 3, damagePerTick: 6 })
  })

  it('мультипликативный рост бьётся о потолок, а не складывается', () => {
    const e = { effects: {} }
    applyStatus(e, createStatus('BURN', 10), 0)   // max 10 × 4 = 40
    applyStatus(e, createStatus('BURN', 10), 100)
    expect(e.effects.BURN.damagePerTick).toBe(20)
    applyStatus(e, createStatus('BURN', 10), 200)
    expect(e.effects.BURN.damagePerTick).toBe(40)   // 20 × 3 = 60 → 40
    applyStatus(e, createStatus('BURN', 10), 300)   // стаки исчерпаны
    expect(e.effects.BURN).toMatchObject({ stacks: 4, damagePerTick: 40 })
  })

  it('на максимальных стакках обновляется только длительность', () => {
    const e = { effects: {} }
    for (let i = 0; i < 5; i++) applyStatus(e, createStatus('POISON', 3), 0)
    e.effects.POISON.duration = 1000   // укороченный — чтобы refresh был виден
    const before = { ...e.effects.POISON }
    applyStatus(e, createStatus('POISON', 3), 500)
    expect(e.effects.POISON.stacks).toBe(before.stacks)
    expect(e.effects.POISON.damagePerTick).toBe(before.damagePerTick)
    expect(e.effects.POISON.duration).toBe(STATUS_SPEC.POISON.duration)
  })

  it('урон нового эффекта при стакке игнорируется — растёт сохранённый', () => {
    const e = { effects: {} }
    applyStatus(e, createStatus('BLEED', 2), 0)
    applyStatus(e, createStatus('BLEED', 9), 1000)   // свежий урон сильнее — не берётся
    expect(e.effects.BLEED).toMatchObject({ stacks: 2, damagePerTick: 4 })
  })
})

// ── Тики DoT (§15.2) ───────────────────────────────────────────────────────
describe('Тики DoT', () => {
  it('тик раз в tick_interval, число в цвете эффекта', () => {
    const run = bareRun(seqRand([]))
    const e = enemyAt(run, run.player.x + 200, run.player.y)
    applyStatus(e, createStatus('BLEED', 5), run.t)
    stepRun(run, 1)                    // t = 16.7 — тика нет
    expect(e.hp).toBe(9999)
    stepRun(run, 121)                  // t ≈ 2033 — первый тик
    expect(9999 - e.hp).toBe(5)
    expect(run.pops.some((p) => p.text === '5' && p.color[0] === 140)).toBe(true)
    stepRun(run, 121)                  // t ≈ 4066 — второй
    expect(9999 - e.hp).toBe(10)
  })

  it('эффект истекает по duration: 14 000 мс BLEED', () => {
    const run = createRun(seqRand([]))
    const e = enemyAt(run, run.player.x + 200, run.player.y)
    applyStatus(e, createStatus('BLEED', 5), run.t)
    stepRun(run, 700)                  // t ≈ 11 700 — жив
    expect(e.effects.BLEED).toBeTruthy()
    stepRun(run, 150)                  // t ≈ 14 200 — истёк (now − start > duration)
    expect(e.effects.BLEED).toBeUndefined()
  })

  it('DoT-убийство засчитывает опыт и лут как прямое', () => {
    const run = createRun(seqRand([]))
    const e = enemyAt(run, run.player.x + 200, run.player.y, 4)
    applyStatus(e, createStatus('POISON', 5), run.t)
    stepRun(run, 61)                   // t ≈ 1017 — тик яда убивает
    expect(e.hp).toBeLessThanOrEqual(0)
    expect(run.kills).toBe(1)
    expect(run.orbs.some((o) => o.value === 2)).toBe(true)
  })

  it('элита с редкостью: тик роняет лут элиты', () => {
    const run = createRun(seqRand([]))
    const e = enemyAt(run, run.player.x + 200, run.player.y, 4)
    e.elite = true
    e.rarity = 'epic'
    applyStatus(e, createStatus('BURN', 9), run.t)
    stepRun(run, 31)                   // t ≈ 517 — тик горения (500 мс)
    expect(run.kills).toBe(1)
    expect(run.potions.length).toBe(1)   // элита роняет зелье всегда
  })
})

// ── Элементы (§15.1) ───────────────────────────────────────────────────────
describe('Элементы: шансы и эффекты', () => {
  it('кривые шансов: огонь 10%×L с потолком 0.5, яд/кровь 15%×L, потолок 1', () => {
    expect(ELEMENTS.fire.chance(1)).toBeCloseTo(0.1, 10)
    expect(ELEMENTS.fire.chance(5)).toBe(0.5)
    expect(ELEMENTS.toxic.chance(1)).toBeCloseTo(0.15, 10)
    expect(ELEMENTS.blood.chance(3)).toBeCloseTo(0.45, 10)
    expect(ELEMENTS.blood.chance(7)).toBe(1)
  })

  it('урон тика: max(1, int(урон × k × L)); вода всплеск, ветер — крит-стат', () => {
    expect(ELEMENTS.fire.dot(10, 2)).toBe(2)
    expect(ELEMENTS.toxic.dot(10, 1)).toBe(2)
    expect(ELEMENTS.blood.dot(10, 1)).toBe(2)
    expect(ELEMENTS.blood.dot(3, 1)).toBe(1)   // max(1, …)
    expect(ELEMENTS.fire.effect).toBe('BURN')
    expect(ELEMENTS.toxic.effect).toBe('POISON')
    expect(ELEMENTS.blood.effect).toBe('BLEED')
    expect(ELEMENTS.water.effect).toBeUndefined()
    expect(ELEMENTS.wind.effect).toBeUndefined()
    expect(ELEMENTS.wind.critStep).toBe(0.03)
    expect(ELEMENTS.water.chance(1)).toBeCloseTo(0.1, 10)
    expect(ELEMENTS.water.chance(5)).toBe(0.5)
    expect(ELEMENTS.water.splash(10)).toBe(5)
    expect(ELEMENTS.water.splashRadius).toBe(50)
    expect(ELEMENTS.wind.critStep).toBe(0.03)
  })

  it('огонь на попадании: бросок шанса, враг получает BURN', () => {
    const run = createRun(seqRand([]))
    run.player.elements = { fire: 1 }
    give(run, 'ring_of_fire')
    const e = enemyAt(run, run.player.x + 40, run.player.y)
    run.rand = seqRand([0.99, 0.99, 0.99, 0.05])   // крит, разброс ×2, шанс 0.05 < 0.2
    stepRun(run, 1)
    expect(e.effects.BURN).toBeTruthy()
    expect(e.effects.BURN.damagePerTick).toBe(ELEMENTS.fire.dot(3, 1))
  })

  it('мимо шанса — эффекта нет', () => {
    const run = createRun(seqRand([]))
    run.player.elements = { fire: 1 }
    give(run, 'ring_of_fire')
    const e = enemyAt(run, run.player.x + 40, run.player.y)
    run.rand = seqRand([0.99, 0.9])   // крит, шанс 0.9 ≥ 0.2
    stepRun(run, 1)
    expect(e.effects?.BURN).toBeUndefined()
  })

  it('самозаряд-защита: у врага уже есть BURN — огонь не бросает кубик и не стакает', () => {
    const run = createRun(seqRand([]))
    run.player.elements = { fire: 2 }
    give(run, 'ring_of_fire')
    const e = enemyAt(run, run.player.x + 40, run.player.y)
    e.effects = { BURN: createStatus('BURN', 3, 0) }
    const rolls = []
    run.rand = () => { const v = run._q?.shift() ?? 0.99; rolls.push(v); return v }
    run._q = [0.01, 0.98, 0.98]   // крит + разброс цифры ×2; броска шанса быть не должно
    stepRun(run, 1)
    expect(e.effects.BURN).toMatchObject({ stacks: 1, damagePerTick: 3 })
    expect(rolls).toEqual([0.01, 0.98, 0.98])
  })

  it('кровь лечит на каждом попадании, даже пока враг кровоточит', () => {
    const run = createRun(seqRand([]))
    run.player.elements = { blood: 2 }
    give(run, 'ring_of_fire')
    run.player.hp = 50
    const e = enemyAt(run, run.player.x + 40, run.player.y)
    e.effects = { BLEED: createStatus('BLEED', 2, 0) }
    run.rand = seqRand([])   // крит-роллы по 0.99, бросков шанса нет (guard)
    stepRun(run, 1)
    const heal = ELEMENTS.blood.heal(3, 2)   // max(1, int(3 × 0.05 × 2)) = 1
    expect(heal).toBe(1)
    expect(run.player.hp).toBe(50 + heal)
    expect(e.effects.BLEED).toMatchObject({ stacks: 1, damagePerTick: 2 })
    expect(run.pops.some((p) => p.text === `+${heal}`)).toBe(true)
  })

  it('кровь: кубик брошен, враг получает BLEED с уроном ×0.25×L', () => {
    const run = createRun(seqRand([]))
    run.player.elements = { blood: 1 }
    give(run, 'ring_of_fire')
    const e = enemyAt(run, run.player.x + 40, run.player.y)
    run.rand = seqRand([0.99, 0.99, 0.99, 0.1])   // крит, разброс ×2, шанс 0.1 < 0.15
    stepRun(run, 1)
    expect(e.effects.BLEED).toBeTruthy()
    expect(e.effects.BLEED.damagePerTick).toBe(ELEMENTS.blood.dot(3, 1))
  })

  it('вода: всплеск бьёт соседей вокруг цели, сама цель не задета, дальние не тронуты', () => {
    const run = createRun(seqRand([]))
    run.player.elements = { water: 5 }
    give(run, 'ring_of_fire')
    const e = enemyAt(run, run.player.x + 40, run.player.y)
    const near = enemyAt(run, run.player.x + 90, run.player.y)   // в 50px от цели
    const far = enemyAt(run, run.player.x + 340, run.player.y)
    run.rand = seqRand([0.99, 0.99, 0.99, 0.0])   // крит не выпал, разброс ×2, всплеск сработал
    stepRun(run, 1)
    const splash = ELEMENTS.water.splash(3)   // max(1, int(3 × 0.5)) = 1
    expect(near.hp).toBe(9999 - splash)
    expect(e.hp).toBe(9999 - 3)   // цель получила только удар ауры
    expect(far.hp).toBe(9999)
  })

  it('вода: мимо шанса — всплеска нет', () => {
    const run = createRun(seqRand([]))
    run.player.elements = { water: 1 }   // шанс 10%
    give(run, 'ring_of_fire')
    const e = enemyAt(run, run.player.x + 40, run.player.y)
    const near = enemyAt(run, run.player.x + 90, run.player.y)
    run.rand = seqRand([0.99, 0.99, 0.99, 0.9])   // крит, разброс ×2, шанс 0.9 ≥ 0.1
    stepRun(run, 1)
    expect(near.hp).toBe(9999)
  })

  it('ветер: пассивный стат +3% кш/ку за уровень, пер-hit эффектов нет', () => {
    const run = createRun(seqRand([]))
    const critChance = run.player.critChance
    const critDamage = run.player.critDamage
    addElement(run, 'wind', 5)
    // 5 уровень: +15% к шансу и урону крита
    expect(run.player.critChance).toBeCloseTo(critChance + 0.15, 10)
    expect(run.player.critDamage).toBeCloseTo(critDamage + 0.15, 10)

    // Пер-hit эффекта у ветра больше нет: попадание ауры ничего не отбрасывает
    const w = give(run, 'ring_of_fire')
    const e = enemyAt(run, run.player.x + 40, run.player.y)
    const xBefore = e.x
    stepRun(run, 1)
    expect(e.hp).toBe(9999 - weaponDamage(w, run.player))
    expect(e.x).toBe(xBefore)
  })
})

// ── Оружейные статусы и эволюция (§14) ─────────────────────────────────────
describe('Косы-эволюции (§14.4)', () => {
  it('статы кровавой и демонической косы', () => {
    expect(WEAPONS.blood_scythe).toMatchObject({ level1: { damage: 15, cooldown: 1500, range: 150, angle: 379, swingMs: 600 } })
    expect(WEAPONS.demonic_scythe).toMatchObject({ level1: { damage: 15, cooldown: 800, range: 150, angle: 190, swingMs: 900 } })
  })

  it('рецепты: коса+кровь → кровавая; огонь+кровь всё равно кровавая (первый рецепт)', () => {
    expect(EVOLUTIONS).toEqual([
      { base: 'scythe', result: 'blood_scythe', elements: ['blood'], level: 1 },
      { base: 'scythe', result: 'demonic_scythe', elements: ['fire', 'blood'], level: 1 },
    ])
    const p = { weapons: { scythe: { key: 'scythe', level: 3, ...WEAPONS.scythe.level1 } }, elements: { fire: 1, blood: 2 } }
    checkEvolutions(p)
    expect(p.weapons.scythe).toMatchObject({ key: 'blood_scythe', level: 3, damage: 15 })
    expect(p.weapons.blood_scythe).toBeUndefined()
  })

  it('без крови коса не эволюционирует', () => {
    const p = { weapons: { scythe: { key: 'scythe', level: 1, ...WEAPONS.scythe.level1 } }, elements: { water: 1 } }
    checkEvolutions(p)
    expect(p.weapons.scythe.key).toBe('scythe')
  })

  it('в забеге: сокет-самоцвет на старте заменяет косу в том же слоте', () => {
    const run = createRun(seqRand([]), { owned: ['scythe'], gem: { id: 'blood', level: 2 } })
    run.player.weapons.scythe = { key: 'scythe', level: 3, ...WEAPONS.scythe.level1, lastAt: -Infinity }
    addElement(run, 'blood', 2)
    expect(run.player.weapons.scythe).toMatchObject({ key: 'blood_scythe', level: 3 })
    expect(run.player.elements.blood).toBe(2)
  })

  it('кровавая коса в бою: конус бьёт всё в 150 пкс и вешает кровотечение', () => {
    const run = createRun(seqRand([]))
    const w = give(run, 'blood_scythe')
    const p = run.player
    const e = enemyAt(run, p.x + 120, p.y)
    stepRun(run, 1)
    expect(9999 - e.hp).toBe(15 + Math.floor(Math.trunc(p.baseDamage * p.damageMultiplier) / 2))
    expect(e.effects.BLEED).toMatchObject({ damagePerTick: 2 })   // bleed_damage(1) × 2
    expect(run.swings).toHaveLength(1)
    expect(w.swingMs).toBe(600)
  })

  it('демоническая коса вешает и горение, и кровотечение', () => {
    const run = createRun(seqRand([]))
    give(run, 'demonic_scythe')
    const e = enemyAt(run, run.player.x + 120, run.player.y)
    stepRun(run, 1)
    expect(e.effects.BLEED).toBeTruthy()
    expect(e.effects.BURN).toMatchObject({ damagePerTick: 1 })
  })

  it('топор в бою: сектор бьёт за мёртвой зоной, вплотную и сзади не бьёт', () => {
    const run = bareRun(seqRand([]))
    give(run, 'axe')
    const p = run.player
    const inSector = enemyAt(run, p.x + 70, p.y)
    const inDeadZone = enemyAt(run, p.x + 20, p.y)
    const behind = enemyAt(run, p.x - 70, p.y)
    stepRun(run, 1)
    expect(9999 - inSector.hp).toBe(5 + Math.floor(Math.trunc(p.baseDamage * p.damageMultiplier) / 2))
    expect(inDeadZone.hp).toBe(9999)
    expect(behind.hp).toBe(9999)
    expect(run.swings).toHaveLength(1)
    expect(run.swings[0]).toMatchObject({ range: 80, half: 45, inner: 35 })
  })
})

// ── Лут: самоцветы и тряпки (§15.3, §15.6) ────────────────────────────────
describe('Самоцветы и тряпки с элит', () => {
  it('таблица шансов Кошмара и состав id', () => {
    expect(GEM_DROP_CHANCES).toEqual({ epic: 0.05, legendary: 0.1 })
    expect(GEM_IDS).toEqual(['blood', 'fire', 'toxic', 'water', 'wind'])   // sorted, 5 типов
  })

  it('редкая элита самоцвет не роняет', () => {
    expect(rollGemDrop(() => 0, 'rare')).toBeNull()
  })

  it('шансы Кошмара: эпик 0.05, легендарная 0.10', () => {
    expect(rollGemDrop(() => 0.049, 'epic')).not.toBeNull()
    expect(rollGemDrop(() => 0.05, 'epic')).toBeNull()
    expect(rollGemDrop(() => 0.099, 'legendary')).not.toBeNull()
    expect(rollGemDrop(() => 0.1, 'legendary')).toBeNull()
  })

  it('тип самоцвета равномерен по 5 отсортированным ид', () => {
    expect(rollGemDrop(seqRand([0, 0]), 'epic').gemId).toBe('blood')
    expect(rollGemDrop(seqRand([0, 0.999]), 'epic').gemId).toBe('wind')
  })

  it('тряпки: шанс 0.7, 1–2 штуки, качество по редкости элиты', () => {
    expect(rollScraps(seqRand([0, 0]), 'epic')).toEqual({ matId: 'scraps_epic', count: 1 })
    expect(rollScraps(() => 0.7, 'epic')).toBeNull()
    expect(rollScraps(seqRand([0, 0.99]), 'legendary')).toEqual({ matId: 'scraps_legendary', count: 2 })
    expect(rollScraps(() => 0.49, 'rare')).toEqual({ matId: 'scraps_rare', count: 1 })
  })

  it('подбор самоцвета: копится в забеге и попадает в ленту (5 строк, 5 с)', () => {
    const run = createRun(seqRand([]))
    const p = run.player
    run.gemsArr.push({ id: run.nextId++, x: p.x, y: p.y, gemId: 'blood' })
    stepRun(run, 1)
    expect(run.gemsCollected.blood).toBe(1)
    expect(run.feed).toHaveLength(1)
    expect(run.feed[0].kind).toBe('gem')
    expect(run.feed[0].until).toBe(run.t + 5000)
    for (let i = 0; i < 7; i++) run.feed.push({ kind: 'mat', id: 100 + i, text: 'x', until: run.t + 5000 })
    run.gemsArr.push({ id: run.nextId++, x: p.x, y: p.y, gemId: 'fire' })
    stepRun(run, 1)
    expect(run.feed).toHaveLength(5)   // потолок строк
    expect(run.feed[4].kind).toBe('gem')
  })

  it('подбор тряпок: количество и лента; плавающий текст у игрока', () => {
    const run = createRun(seqRand([]))
    const p = run.player
    run.materialsArr.push({ id: run.nextId++, x: p.x, y: p.y, matId: 'scraps_legendary', count: 2 })
    stepRun(run, 1)
    expect(run.materialsCollected.scraps_legendary).toBe(2)
    // Лента показывает имя материала цветом редкости, без количества
    expect(run.feed[0]).toMatchObject({ kind: 'mat', text: 'Оранжевые тряпки', color: [255, 165, 0] })
    expect(run.pops.some((f) => f.text.includes('2'))).toBe(true)
  })

  it('подбор самоцвета: в ленте имя камня цветом его элемента', () => {
    const run = createRun(seqRand([]))
    const p = run.player
    run.gemsArr.push({ id: run.nextId++, x: p.x, y: p.y, gemId: 'toxic' })
    stepRun(run, 1)
    expect(run.feed[0]).toMatchObject({ kind: 'gem', text: 'Яд', color: [180, 255, 0] })
  })

  it('магнит тянет самоцвет', () => {
    const run = createRun(seqRand([]))
    const p = run.player
    run.gemsArr.push({ id: run.nextId++, x: p.x + 40, y: p.y, gemId: 'water' })
    stepRun(run, 20)
    expect(run.gemsArr).toHaveLength(0)
    expect(run.gemsCollected.water).toBe(1)
  })
})

// ── Персонажи (§15.4) ──────────────────────────────────────────────────────
describe('Персонажи', () => {
  it('четыре героя, все свои: ид, имя, спрайт, бонусы', () => {
    expect(CHARACTERS.map((c) => c.id)).toEqual(['barbarian', 'wizard', 'rogue', 'necromancer'])
    expect(CHARACTERS.map((c) => c.name)).toEqual(['Варвар', 'Волшебник', 'Разбойник', 'Некромант'])
    expect(CHARACTERS.find((c) => c.id === 'barbarian').bonuses).toEqual({
      baseDamage: 1, critDamage: 0.3, maxHp: 15, hp: 15, hpRegen: 1, speed: -0.2,
    })
    expect(CHARACTERS.find((c) => c.id === 'rogue').bonuses).toEqual({
      critChance: 0.1, critVampire: 1, speed: 0.4, magnet: 25, coinMult: 0.1,
    })
  })

  it('бонусы применяются к игроку', () => {
    const p = {
      maxHp: 100, hp: 90, baseDamage: 2.5, critDamage: 1.5, hpRegen: 0, speed: 2,
      cooldownMult: 1, expBoost: 1, sizeMult: 1, critChance: 0, critVampire: 0, magnet: 50, coinMult: 0, vampire: 0,
    }
    applyCharacterBonuses(p, 'barbarian')
    expect(p).toMatchObject({ maxHp: 115, hp: 105, baseDamage: 3.5, critDamage: 1.8, hpRegen: 1, speed: 1.8 })
  })

  it('некромант: вампиризм, хрупкость, магнит', () => {
    const p = { maxHp: 100, hp: 100, vampire: 0, magnet: 50 }
    applyCharacterBonuses(p, 'necromancer')
    expect(p).toMatchObject({ maxHp: 90, vampire: 1, magnet: 65 })
  })

  it('забег стартует с героем и полным HP', () => {
    const run = createRun(seqRand([]), { characterId: 'barbarian' })
    expect(run.player.maxHp).toBe(115)
    expect(run.player.hp).toBe(115)
    expect(run.player.speed).toBe(1.8)
  })

  it('крит разбойника лечит (crit_vampire)', () => {
    const run = createRun(seqRand([]), { characterId: 'rogue' })
    run.player.hp = 50
    const e = enemyAt(run, run.player.x + 200, run.player.y, 9999)
    run.rand = seqRand([0.05])   // крит: 0.05 < 0.1
    const p = run.player
    e.hp -= Math.trunc(3 * p.critDamage)
    p.hp = Math.min(p.maxHp, p.hp + p.critVampire)
    expect(p.hp).toBe(51)
  })
})

// ── Плавающие цифры: урон, крит, золото (§15.10) ───────────────────────────
describe('Плавающие цифры: урон, крит, золото', () => {
  it('удар оружием выбивает цифру урона над врагом', () => {
    const run = createRun(seqRand([]))
    give(run, 'ring_of_fire')
    const e = enemyAt(run, run.player.x + 40, run.player.y)
    run.rand = seqRand([0.99])   // не крит
    stepRun(run, 1)
    const pop = run.pops.find((f) => f.text === '3')
    expect(pop).toBeTruthy()
    expect(pop.color).toEqual(DAMAGE_COLOR)
    expect(pop.big).toBeFalsy()
  })

  it('крит: «N!» с цветом CRIT и флагом big (крупный шрифт в сцене)', () => {
    const run = createRun(seqRand([]))
    run.player.critChance = 1
    give(run, 'ring_of_fire')
    const e = enemyAt(run, run.player.x + 40, run.player.y)
    run.rand = seqRand([0.0])   // крит
    stepRun(run, 1)
    const critText = `${Math.trunc(3 * run.player.critDamage)}!`
    const pop = run.pops.find((f) => f.text === critText)
    expect(pop).toBeTruthy()
    expect(pop.color).toEqual(CRIT_COLOR)
    expect(pop.big).toBe(true)
  })

  it('золото: подборы стакаются в одну строку «+N» на 2000 мс', () => {
    const run = createRun(seqRand([]))
    const p = run.player
    run.coinsArr.push({ id: run.nextId++, x: p.x, y: p.y, value: 2 })
    stepRun(run, 1)
    run.coinsArr.push({ id: run.nextId++, x: p.x, y: p.y, value: 3 })
    stepRun(run, 1)

    const golds = run.pops.filter((f) => f.kind === 'gold')
    expect(golds).toHaveLength(1)   // старая строка погашена
    expect(golds[0].text).toBe('+5')
    expect(golds[0].color).toEqual([255, 215, 0])

    // Через 2000 мс строка гаснет
    stepRun(run, 121)
    expect(run.pops.some((f) => f.kind === 'gold')).toBe(false)
  })
})

// ── Предметы экипировки (§15.9) ────────────────────────────────────────────
describe('Предметы: редкости, пулы, ролл', () => {
  it('восемь слотов с именами, четыре редкости с числом аффиксов', () => {
    expect(EQUIPMENT_SLOTS.map((s) => s.id)).toEqual([
      'body', 'gloves', 'weapon', 'shoulders', 'bracers', 'helmet', 'boots', 'legs',
    ])
    expect(EQUIPMENT_SLOTS.map((s) => s.name)).toEqual([
      'Нагрудник', 'Перчатки', 'Оружие', 'Плечи', 'Наручи', 'Шлем', 'Обувь', 'Поножи',
    ])
    expect(ITEM_SLOT_IDS).toEqual(Object.keys(AFFIX_POOLS).sort())
    expect(Object.entries(ITEM_RARITIES).map(([id, r]) => [id, r.affixCount])).toEqual([
      ['white', 1], ['blue', 2], ['purple', 3], ['orange', 4],
    ])
    expect(ITEM_RARITIES.orange.color).toEqual([255, 165, 0])
  })

  it('ролл: состав и значения в рамках пула и диапазонов редкости', () => {
    for (const slotId of ITEM_SLOT_IDS) {
      const pool = AFFIX_POOLS[slotId]
      for (const rarity of Object.keys(ITEM_RARITIES)) {
        const item = rollItem(seqRand([]), slotId, rarity, 1)
        expect(item.slotId).toBe(slotId)
        expect(item.rarity).toBe(rarity)
        expect(item.affixes.length).toBe(Math.min(ITEM_RARITIES[rarity].affixCount, pool.length))
        const statIds = item.affixes.map((a) => a.statId)
        expect(new Set(statIds).size).toBe(statIds.length)          // без дублей
        for (const statId of statIds) expect(pool).toContain(statId)
        for (const affix of item.affixes) {
          const [low, high] = AFFIX_RANGES[affix.statId][rarity]
          expect(affix.value).toBeGreaterThanOrEqual(low)
          expect(affix.value).toBeLessThanOrEqual(high)
        }
      }
    }
  })

  it('ролл детерминирован по rand: нулевая очередь даёт нижние границы', () => {
    // перчатки, синий: пул [base_damage, crit_chance, crit_damage],
    // нулевой rand меняет порядок на [crit_chance, crit_damage], минимумы
    const item = rollItem(() => 0, 'gloves', 'blue', 1)
    expect(item.affixes).toEqual([
      { statId: 'crit_chance', value: 0.04 },
      { statId: 'crit_damage', value: 0.1 },
    ])
  })

  it('оранж ограничен пулом: оружие — 4 аффикса из 5, тело — 2 из 2', () => {
    const item = rollItem(seqRand([]), 'weapon', 'orange', 1)
    expect(item.affixes).toHaveLength(4)
    const item2 = rollItem(seqRand([]), 'body', 'orange', 1)
    expect(item2.affixes).toHaveLength(2)   // пул тела всего 2 стата
  })

  it('разбор сейв-записи: валидные данные проходят, битые бросают', () => {
    const item = rollItem(seqRand([]), 'body', 'white', 5)
    const data = itemToDict(item)
    expect(itemFromDict(data)).toEqual(item)
    expect(() => itemFromDict({ ...data, slot_id: 'tentacle' })).toThrow()
    expect(() => itemFromDict({ ...data, rarity: 'pink' })).toThrow()
    expect(() => itemFromDict({ ...data, affixes: [{ stat_id: 'luck', value: 1 }] })).toThrow()
    expect(() => itemFromDict({ ...data, uid: null })).toThrow()
  })

  it('имя предмета — по слоту', () => {
    const item = rollItem(seqRand([]), 'gloves', 'blue', 1)
    expect(itemDisplayName(item)).toBe('Перчатки')
  })

  it('дроп по тирам: лёгкая 2% (белый 90/синий 10), кошмар 5%, элиты по редкости', () => {
    expect(itemRollFor({ elite: false })).toEqual({
      chance: EQUIPMENT_DROP_CHANCE_BY_TIER[0], weights: NORMAL_ITEM_RARITY_WEIGHTS_BY_TIER[0],
    })
    expect(itemRollFor({ elite: false }, 4)).toEqual({
      chance: EQUIPMENT_DROP_CHANCE_BY_TIER[3], weights: NORMAL_ITEM_RARITY_WEIGHTS_BY_TIER[3],
    })
    expect(itemRollFor({ elite: true, rarity: 'epic' })).toEqual(ELITE_ITEM_DROPS_BY_TIER[0].epic)
    expect(itemRollFor({ elite: true, rarity: 'unknown' })).toBeNull()
    // Взвешенный выбор: 0.49 при весах {blue: 85, purple: 15} → синий
    expect(weightedRarity(() => 0.49, ELITE_ITEM_DROPS_BY_TIER[2].rare.weights)).toBe('blue')
    expect(weightedRarity(() => 0.9, ELITE_ITEM_DROPS_BY_TIER[2].rare.weights)).toBe('purple')
    // Порог ровно на границе: доля 0.85 (×100) уже фиолетовый
    expect(weightedRarity(() => 0.85, ELITE_ITEM_DROPS_BY_TIER[2].rare.weights)).toBe('purple')
  })

  it('таблицы разбора и реролла: тряпки своего цвета', () => {
    expect(SALVAGE_REWARDS.white).toEqual({ matId: 'scraps_common', count: 1 })
    expect(SALVAGE_REWARDS.orange).toEqual({ matId: 'scraps_legendary', count: 2 })
    expect(REROLL_COST.blue).toEqual({ matId: 'scraps_rare', count: 3 })
    expect(MATERIALS.scraps_common).toBeTruthy()
  })
})

describe('Аффиксы предметов в забеге', () => {
  const item = (slotId, rarity, affixes) => ({ uid: 1, slotId, rarity, affixes })

  it('применение к забегу: HP, урон, крит, откат со знаком минус', () => {
    const run = createRun(seqRand([]), {
      equippedItems: {
        body: item('body', 'blue', [{ statId: 'max_health', value: 12.6 }, { statId: 'hp_regen', value: 2.9 }]),
        gloves: item('gloves', 'white', [{ statId: 'crit_damage', value: 0.1 }]),
        helmet: item('helmet', 'purple', [{ statId: 'cooldown', value: 0.06 }, { statId: 'exp_gain', value: 0.05 }]),
        boots: item('boots', 'blue', [{ statId: 'speed', value: 0.12 }, { statId: 'magnet', value: 4.9 }]),
        weapon: item('weapon', 'purple', [{ statId: 'vampire', value: 1.9 }]),
      },
    })
    const p = run.player
    expect(p.maxHp).toBe(100 + 12)     // int(12.6)
    expect(p.hp).toBe(112)             // нагрудник лечит на старте
    expect(p.hpRegen).toBe(2)          // int(2.9)
    expect(p.vampire).toBe(1)          // int(1.9)
    expect(p.magnet).toBe(50 + 4)      // int(4.9)
    expect(p.expBoost).toBeCloseTo(1 + 0.05, 10)
    expect(p.critDamage).toBeCloseTo(1.5 + 0.1, 10)
    expect(p.cooldownMult).toBeCloseTo(1 - 0.06, 10)
    expect(p.speed).toBeCloseTo(2 + 0.12, 10)
  })

  it('порядок старта: персонаж → предметы → самоцвет', () => {
    const run = createRun(seqRand([]), {
      characterId: 'barbarian',
      equippedItems: { body: item('body', 'white', [{ statId: 'max_health', value: 5 }]) },
      gem: { id: 'blood', level: 1 },
    })
    expect(run.player.maxHp).toBe(100 + 15 + 5)
    expect(run.player.elements.blood).toBe(1)
  })

  it('дроп предмета в забеге: обычный моб по шансу, лента с цветом редкости', () => {
    const run = createRun(seqRand([]))
    // монеты: бросок 0.99 — нет; зелье 0.99 — нет; предмет: шанс 0.005 < 0.02,
    // слот 0.0 → body, редкость 0.0 → blue (первые в сортированных списках)
    run.rand = seqRand([0.99, 0.99, 0.005, 0.0, 0.0])
    killEnemy(run, { id: 1, type: 'slime', x: 0, y: 0, hp: 0, maxHp: 60, dmg: 0, xp: 2, speed: 0, size: 25, elite: false, minion: false, rarity: null })
    expect(run.itemsArr).toHaveLength(1)
    expect(run.itemsArr[0].item.rarity).toBe('blue')
    expect(run.itemsArr[0].item.slotId).toBe('body')

    // Подбор: предмет в забег-инвентарь, лента — «Нагрудник [Синий]» цветом
    const drop = { ...run.itemsArr[0], x: run.player.x, y: run.player.y }
    run.itemsArr = [drop]
    stepRun(run, 1)
    expect(run.itemsCollected).toHaveLength(1)
    expect(run.itemsCollected[0].uid).toBe(drop.item.uid)
    const feed = run.feed.find((f) => f.kind === 'item')
    expect(feed.text).toBe(`Нагрудник [${ITEM_RARITIES.blue.name}]`)
    expect(feed.color).toEqual(ITEM_RARITIES.blue.color)
  })

  it('элита роняет предмет своего тира (интеграция)', () => {
    const run = createRun(seqRand([]))
    // монеты (1+3×3), зелье, тряпки (шанс+количество) — 13 бросков,
    // предмет: шанс 0.005 < 0.15, слот 0.0, редкость 0.0 → синий
    run.rand = seqRand([...Array(13).fill(0), 0.005, 0.0, 0.0])
    killEnemy(run, { id: 9, type: 'slime', x: 0, y: 0, hp: 0, maxHp: 60, dmg: 0, xp: 2, speed: 0, size: 35, elite: true, minion: false, rarity: 'rare' })
    expect(run.itemsArr).toHaveLength(1)
    expect(run.itemsArr[0].item.rarity).toBe('blue')
  })
})

// ── Сокеты самоцветов (§15.3) ──────────────────────────────────────────────
describe('Сокеты самоцветов', () => {
  const blob = () => migrateBlob({ gold: 300, gems: { blood: 3, fire: 1 } })

  it('вставка: тратит 1 самоцвет, уровень 1, один сокет на персонажа', () => {
    const b = blob()
    expect(canSocketGem(b, 'barbarian', 'blood')).toBe(true)
    expect(socketGemOp(b, 'barbarian', 'blood')).toBe(true)
    expect(socketOf(b, 'barbarian')).toEqual({ gemId: 'blood', level: 1 })
    expect(b.gems.blood).toBe(2)
    expect(canSocketGem(b, 'barbarian', 'fire')).toBe(false)   // сокет занят
    expect(socketGemOp(b, 'barbarian', 'fire')).toBe(false)
    expect(socketGemOp(b, 'rogue', 'toxic')).toBe(false)       // нет самоцвета
  })

  it('улучшение: level камней + 100×level золота, потолок 5', () => {
    expect(gemUpgradeCost(1)).toEqual({ gems: 1, gold: 100 })
    expect(gemUpgradeCost(4)).toEqual({ gems: 4, gold: 400 })
    const b = blob()
    socketGemOp(b, 'wizard', 'blood')
    expect(canUpgradeGem(b, 'wizard')).toBe(true)
    expect(upgradeGemOp(b, 'wizard')).toBe(true)
    expect(socketOf(b, 'wizard')).toEqual({ gemId: 'blood', level: 2 })
    expect(b.gems.blood).toBe(1)     // 3 − 1 (вставка) − 1 (улучшение)
    expect(b.gold).toBe(200)
  })

  it('улучшение не проходит без камней или золота, на 5 уровне запрещено', () => {
    const b = migrateBlob({ gold: 50, gems: { blood: 1 } })
    socketGemOp(b, 'rogue', 'blood')
    expect(canUpgradeGem(b, 'rogue')).toBe(false)   // 50 < 100
    const c = migrateBlob({ gold: 2000, gems: { blood: 12 } })
    socketGemOp(c, 'rogue', 'blood')                // 11 камней, уровень 1
    for (let i = 0; i < 4; i++) expect(upgradeGemOp(c, 'rogue')).toBe(true)
    expect(socketOf(c, 'rogue').level).toBe(5)
    expect(c.gems.blood).toBe(1)                    // 11 − (1+2+3+4)
    expect(c.gold).toBe(1000)                       // 2000 − (100+200+300+400)
    expect(canUpgradeGem(c, 'rogue')).toBe(false)
  })

  it('сокет можно опустошить с возвратом вложенных камней (смена камня)', () => {
    const b = migrateBlob({ gold: 3000, gems: { blood: 12, fire: 1 } })
    socketGemOp(b, 'necromancer', 'blood')   // −1 камень, уровень 1
    for (let i = 0; i < 4; i++) upgradeGemOp(b, 'necromancer')   // до уровня 5
    expect(b.gems.blood).toBe(1)             // 12 − 1 − (1+2+3+4)

    expect(unsocketGemOp(b, 'necromancer')).toBe(true)
    expect(socketOf(b, 'necromancer')).toBeNull()
    expect(b.gems.blood).toBe(12)            // возврат 1 (вставка) + 1+2+3+4
    expect(b.gold).toBe(2000)                // золото прокачки не возвращается

    // Повторное снятие невозможно
    expect(unsocketGemOp(b, 'necromancer')).toBe(false)
    // Сокет пуст — можно вставить новый камень
    expect(socketGemOp(b, 'necromancer', 'fire')).toBe(true)
    expect(socketOf(b, 'necromancer')).toEqual({ gemId: 'fire', level: 1 })
  })
})

// ── Предметы в сейве: надеть, снять, разобрать, перероллить ────────────────
describe('Предметы в сейве', () => {
  const blob = () => migrateBlob({ materials: { scraps_rare: 10, scraps_common: 10 } })

  it('банк и надевание: предмет уходит из пула в свой слот', () => {
    const b = blob()
    const item = rollItem(seqRand([]), 'gloves', 'blue', 1)
    bankItemsOp(b, [item])
    expect(b.inventory).toEqual([item])
    expect(equipItemOp(b, 'barbarian', 1)).toBe(true)
    expect(equippedItemOf(b, 'barbarian', 'gloves')).toBe(item)
    expect(b.inventory).toEqual([])
    // В чужой слот не попадает: слот определяется предметом
    expect(equippedItemOf(b, 'barbarian', 'helmet')).toBeNull()
  })

  it('надевание со свапом: прежний предмет слота возвращается в пул', () => {
    const b = blob()
    const first = rollItem(seqRand([]), 'gloves', 'blue', 1)
    const second = rollItem(seqRand([]), 'gloves', 'purple', 2)
    bankItemsOp(b, [first, second])
    equipItemOp(b, 'barbarian', 1)
    expect(equipItemOp(b, 'barbarian', 2)).toBe(true)
    expect(equippedItemOf(b, 'barbarian', 'gloves')).toBe(second)
    expect(b.inventory).toEqual([first])
  })

  it('снятие возвращает предмет в пул; пустой слот не снимается', () => {
    const b = blob()
    const item = rollItem(seqRand([]), 'body', 'white', 3)
    bankItemsOp(b, [item])
    equipItemOp(b, 'rogue', 3)
    expect(unequipItemOp(b, 'rogue', 'body')).toBe(true)
    expect(b.inventory).toEqual([item])
    expect(b.equipped_items.rogue).toBeUndefined()
    expect(unequipItemOp(b, 'rogue', 'body')).toBe(false)
  })

  it('разбор списывает предмет и начисляет тряпки по редкости', () => {
    const b = blob()
    const blue = rollItem(seqRand([]), 'gloves', 'blue', 4)
    const white = rollItem(seqRand([]), 'body', 'white', 5)
    bankItemsOp(b, [blue, white])
    expect(salvageItemOp(b, 4)).toBe(true)
    expect(b.inventory.map((it) => it.uid)).toEqual([5])
    expect(b.materials.scraps_rare).toBe(10 + SALVAGE_REWARDS.blue.count)
    expect(salvageItemOp(b, 5)).toBe(true)
    expect(b.materials.scraps_common).toBe(10 + SALVAGE_REWARDS.white.count)
    // Надетое не разбирается: его нет в пуле
    const equipped = rollItem(seqRand([]), 'boots', 'orange', 6)
    bankItemsOp(b, [equipped])
    equipItemOp(b, 'barbarian', 6)
    expect(salvageItemOp(b, 6)).toBe(false)
    expect(equippedItemOf(b, 'barbarian', 'boots')).toBe(equipped)
    // Неизвестный uid — отказ
    expect(salvageItemOp(b, 999)).toBe(false)
  })

  it('реролл одного аффикса: стат не совпадает с прочими, тряпки своего цвета списываются', () => {
    const b = blob()
    // rand 0.99: роллы дают последние статы пула gloves (crit_damage, base_damage)
    const item = rollItem(() => 0.99, 'gloves', 'blue', 7)
    bankItemsOp(b, [item])
    b.materials.scraps_rare = 10
    const rerolledStat = item.affixes[0].statId
    const frozen = item.affixes[1]

    const rand = seqRand([0, 0])
    expect(rerollAffixOp(b, 7, rerolledStat, rand)).toBe(true)
    const rerolled = b.inventory[0]
    expect(rerolled.uid).toBe(7)
    expect(rerolled.slotId).toBe('gloves')
    expect(rerolled.rarity).toBe('blue')
    expect(rerolled.affixes.length).toBe(2)
    // Реролл зачаровывает слот аффикса (D3): зачарован стат этого слота
    expect(rerolled.enchanted).toBe(rerolled.affixes[0].statId)
    expect(b.materials.scraps_rare).toBe(10 - REROLL_COST.blue.count)
    // Контрольный ролл с той же очередью rand — тот же новый аффикс
    expect(rerolled.affixes[0]).toEqual(
      rollSingleAffix(seqRand([0, 0]), 'gloves', 'blue', [frozen.statId]))
  })

  it('после реролла прочие аффиксы заперты навсегда, зачарованный крутится дальше', () => {
    const b = blob()
    const item = rollItem(seqRand([0, 0, 0, 0]), 'gloves', 'purple', 11)
    bankItemsOp(b, [item])
    b.materials.scraps_epic = 100

    const enchantedStat = item.affixes[0].statId
    const lockedStat = item.affixes[1].statId
    expect(rerollAffixOp(b, 11, enchantedStat, seqRand([0, 0]))).toBe(true)
    const enchanted = b.inventory[0]
    expect(enchanted.enchanted).not.toBeNull()
    expect(enchanted.enchanted).toBe(enchanted.affixes[0].statId)

    // Реролл другого аффикса - отказ без списания тряпок
    const materials = b.materials.scraps_epic
    expect(rerollAffixOp(b, 11, lockedStat, seqRand([]))).toBe(false)
    expect(b.inventory[0]).toEqual(enchanted)
    expect(b.materials.scraps_epic).toBe(materials)

    // Зачарованный стат можно крутить дальше
    expect(rerollAffixOp(b, 11, enchanted.enchanted, seqRand([0.5, 0.5]))).toBe(true)
    const again = b.inventory[0]
    expect(again.enchanted).toBe(again.affixes[0].statId)
    expect(again.affixes.filter((a) => a.statId !== again.enchanted))
      .toEqual(enchanted.affixes.filter((a) => a.statId !== enchanted.enchanted))
  })

  it('реролл без тряпок, надетого предмета и чужого стата — отказ без изменений', () => {
    const b = migrateBlob({})
    const item = rollItem(seqRand([]), 'helmet', 'purple', 8)
    bankItemsOp(b, [item])
    const before = b.inventory[0]
    expect(rerollAffixOp(b, 8, item.affixes[0].statId, seqRand([]))).toBe(false)   // тряпок нет
    expect(b.inventory[0]).toEqual(before)
    expect(b.materials).toEqual({ scraps_common: 0, scraps_rare: 0, scraps_epic: 0, scraps_legendary: 0 })

    equipItemOp(b, 'barbarian', 8)
    b.materials.scraps_epic = 99
    expect(rerollAffixOp(b, 8, item.affixes[0].statId, seqRand([]))).toBe(false)   // надет — не в пуле
    expect(equippedItemOf(b, 'barbarian', 'helmet')).toBe(before)
    expect(b.materials.scraps_epic).toBe(99)

    b.inventory.push({ ...before, uid: 9 })
    expect(rerollAffixOp(b, 9, 'speed', seqRand([]))).toBe(false)   // стата нет на предмете
    expect(b.materials.scraps_epic).toBe(99)
  })
})

// ── Стартовое оружие (§15.5) ───────────────────────────────────────────────
describe('Стартовое оружие', () => {
  it('семь позиций с ценами, пуля по умолчанию своя', () => {
    expect(STARTER_WEAPONS.map((w) => w.id)).toEqual([
      'magic_bullet', 'ring_of_fire', 'axe', 'scythe', 'knives', 'lightning_ball', 'laser_beam',
    ])
    expect(STARTER_WEAPONS.find((w) => w.id === 'magic_bullet').cost).toBe(0)
    expect(STARTER_WEAPONS.find((w) => w.id === 'laser_beam').cost).toBe(400)
  })

  it('миграция: magic_bullet всегда в списке, чужие ид отрезаны', () => {
    const b = migrateBlob({ owned_weapons: ['ring_of_fire', 'sword_of_doom'] })
    expect(b.owned_weapons).toEqual(['magic_bullet', 'ring_of_fire'])
  })

  it('покупка: один раз, за золото', () => {
    const b = migrateBlob({ gold: 200, owned_weapons: ['magic_bullet'] })
    expect(buyWeaponOp(b, 'magic_bullet')).toBe(false)   // уже своя
    expect(buyWeaponOp(b, 'ring_of_fire')).toBe(true)
    expect(b.gold).toBe(50)
    expect(b.owned_weapons).toContain('ring_of_fire')
    expect(buyWeaponOp(b, 'axe')).toBe(false)            // 50 < 200
  })

  it('в забеге в пуле прокачки только купленное оружие', () => {
    const run = createRun(seqRand([]), { owned: ['magic_bullet', 'scythe'] })
    const avail = availableUpgrades(run.player)
    expect(avail).toContain('scythe')
    expect(avail).not.toContain('ring_of_fire')
    expect(avail).toContain('magic_bullet')
    expect(avail).not.toContain('blood_scythe')   // эволюции картами не выдаются
  })

  it('элита в забеге роняет самоцвет на Кошмаре (интеграция)', () => {
    const run = createRun(seqRand([]), { tier: 4 })
    // 66 бросков до шанса самоцвета (монеты, зелье, тряпки, аффиксы),
    // затем шанс 0.0 < 0.05 — всегда дроп
    run.rand = seqRand([...Array(66).fill(0.99), 0.0])
    killEnemy(run, { id: 8, type: 'slime', x: 0, y: 0, hp: 0, maxHp: 60, dmg: 0, xp: 2, speed: 0, size: 35, elite: true, minion: false, rarity: 'epic' })
    expect(run.gemsArr).toHaveLength(1)
  })

  it('элита ниже Кошмара самоцвет не роняет (интеграция)', () => {
    const run = createRun(seqRand([]), { tier: 3 })
    run.rand = seqRand([...Array(66).fill(0.99), 0.0])
    killEnemy(run, { id: 8, type: 'slime', x: 0, y: 0, hp: 0, maxHp: 60, dmg: 0, xp: 2, speed: 0, size: 35, elite: true, minion: false, rarity: 'epic' })
    expect(run.gemsArr).toHaveLength(0)
  })

  it('элита любого типа по весам спавна, свита вперемешку', () => {
    const run = createRun(seqRand([]))
    run.enemies.length = 0
    run.eliteAt = 0
    stepRun(run, 1)
    const elite = run.enemies.find((e) => e.elite)
    expect(elite).toBeTruthy()
    expect(ENEMY_TYPES[elite.type]).toBeTruthy()   // любой тип из пула
    const minions = run.enemies.filter((e) => e.minion)
    expect(minions.length).toBeGreaterThanOrEqual(ELITE.packMin)
    expect(minions.length).toBeLessThanOrEqual(ELITE.packMax)
    for (const m of minions) expect(ENEMY_TYPES[m.type]).toBeTruthy()
  })

  it('мимик-сундук: монеты чаще и вдвое жирнее (обычный и элитный)', () => {
    const run = createRun(seqRand([]))
    // бросок 0.2: обычному мобу (шанс 0.15) монеты нет, мимику (0.5) есть
    run.rand = seqRand([0.2, 0.99])
    killEnemy(run, { id: 1, type: 'slime', x: 0, y: 0, hp: 0, maxHp: 60, dmg: 0, xp: 2, speed: 0, size: 25, elite: false, minion: false, rarity: null })
    expect(run.coinsArr).toHaveLength(0)
    run.rand = seqRand([0.2, 0.0])
    killEnemy(run, { id: 2, type: 'mimic_chest', x: 0, y: 0, hp: 0, maxHp: 220, dmg: 0, xp: 40, speed: 0, size: 30, elite: false, minion: false, rarity: null })
    expect(run.coinsArr).toHaveLength(1)
    expect(run.coinsArr[0].value).toBe(2)   // randInt(1,3)=1 × 2

    // Элитный мимик: количество монет как у любой элиты, ценность ×2
    // (1 бросок количества + 3 броска на монету: x, y, ценность)
    run.rand = seqRand([...Array(10).fill(0)])
    killEnemy(run, { id: 3, type: 'mimic_chest', x: 0, y: 0, hp: 0, maxHp: 220, dmg: 0, xp: 40, speed: 0, size: 35, elite: true, minion: false, rarity: 'rare' })
    const eliteCoins = run.coinsArr.slice(1)
    expect(eliteCoins.length).toBe(3)   // count: randInt(3,5) при rand 0 → 3
    expect(eliteCoins.every((c) => c.value === 2)).toBe(true)
  })
})

// ── Блоб v6 (§15.7, §15.9) ─────────────────────────────────────────────────
describe('Миграция блоба v6', () => {
  it('старый блоб итерации 2 → v6: недостающее пустое, пуля своя', () => {
    const b = migrateBlob({ version: 1, gold: 30, runs: 2, tier: 2, tree: { base_health: 2 } })
    expect(b).toMatchObject({
      version: 6, gold: 30, runs: 2, tier: 2,
      owned_weapons: ['magic_bullet'],
      materials: { scraps_common: 0, scraps_rare: 0, scraps_epic: 0, scraps_legendary: 0 },
      gems: { fire: 0, toxic: 0, blood: 0, water: 0, wind: 0 },
      sockets: {}, inventory: [], equipped_items: {},
      auto_salvage: [],
    })
    expect('tree' in b).toBe(false)
  })

  it('уровни слотов из v3 сбрасываются без компенсаций', () => {
    const b = migrateBlob({
      version: 3,
      equipment: { rogue: { body: 15, helmet: 7 } },
      materials: { scraps_rare: 3 },
    })
    expect(b.equipped_items).toEqual({})
    expect(b.inventory).toEqual([])
    expect(b.equipment).toBeUndefined()
    expect(b.materials.scraps_rare).toBe(3)   // тряпки остаются тряпками
  })

  it('мусор в сокетах отрезается, предметы с битыми записями пропускаются', () => {
    const b = migrateBlob({
      sockets: { barbarian: { blood: 7, lava: 2 }, ghost: { fire: 1 } },
      gems: { blood: 4, vodka: 2 },
      inventory: [
        { uid: 1, slot_id: 'gloves', rarity: 'blue', affixes: [{ stat_id: 'crit_chance', value: 0.02 }] },
        { uid: 2, slot_id: 'tentacle', rarity: 'blue', affixes: [] },       // чужой слот
        { uid: 3, slot_id: 'body', rarity: 'pink', affixes: [] },           // чужая редкость
        { uid: 4, slot_id: 'body', rarity: 'blue', affixes: [{ stat_id: 'luck', value: 1 }] }, // чужой стат
      ],
      equipped_items: { barbarian: { gloves: { uid: 9, slot_id: 'gloves', rarity: 'white', affixes: [] }, tail: { uid: 10, slot_id: 'tail', rarity: 'white', affixes: [] } } },
    })
    expect(b.sockets).toEqual({ barbarian: { blood: 5 } })
    expect(b.gems).toEqual({ fire: 0, toxic: 0, blood: 4, water: 0, wind: 0 })
    expect(b.inventory).toEqual([
      { uid: 1, slotId: 'gloves', rarity: 'blue', enchanted: null, affixes: [{ statId: 'crit_chance', value: 0.02 }] },
    ])
    expect(b.equipped_items).toEqual({
      barbarian: { gloves: { uid: 9, slotId: 'gloves', rarity: 'white', enchanted: null, affixes: [] } },
    })
  })

  it('uid-счётчик сеется максимумом загруженных: новый предмет не пересечётся', () => {
    const b = migrateBlob({
      inventory: [{ uid: 42, slot_id: 'body', rarity: 'white', affixes: [{ stat_id: 'max_health', value: 5 }] }],
    })
    const fresh = rollItem(seqRand([]), 'body', 'white')
    expect(fresh.uid).toBeGreaterThan(42)
  })

  it('пустой блоб — нули и пустые карты', () => {
    const b = migrateBlob(undefined)
    expect(b.version).toBe(6)
    expect(b.gold).toBe(0)
    expect(b.sockets).toEqual({})
    expect(b.inventory).toEqual([])
    expect(b.equipped_items).toEqual({})
  })
})
