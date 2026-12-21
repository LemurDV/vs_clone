/**
 * Итерация 3 «Выживача» (docs/design/vs_core_spec.md §14): аура, лазерный луч,
 * шаровая молния, коса — статы, прокачка, геометрия попаданий и правила пулов.
 */
import { describe, it, expect } from 'vitest'
import {
  WEAPONS, UPGRADES, UPGRADE_BY_KEY, ENEMY_HALF_SIZE_MARGIN, weaponDamage,
  availableUpgrades, applyUpgrade, weaponDelta, pointSegmentDist, angleDiffDeg, FRAME_MS,
} from '../logic.js'
import { createRun, stepRun } from '../run.js'

// rand: очередь значений, дальше 0.99 (не крит, не монета, не зелье)
function seqRand(values) {
  const q = [...values]
  return () => (q.length ? q.shift() : 0.99)
}

function freshPlayer() {
  return {
    hp: 90, maxHp: 100, baseDamage: 2.5, critChance: 0, critDamage: 1.5, magnet: 50,
    hpRegen: 0, expBoost: 1, coinChance: 0.15, speed: 2, level: 1,
    sizeMult: 1, cooldownMult: 1, bonusProjectiles: 0, damageMultiplier: 1,
    weapons: {}, passives: {}, owned: ['magic_bullet', 'aura', 'axe', 'scythe', 'knives', 'lightning_ball', 'laser_beam'],
  }
}

// Оружие вручную в забег: lastAt = -Infinity — стреляет с первого кадра
function give(run, key, level = 1) {
  const w = { key, level, ...WEAPONS[key].level1 }
  for (let i = 1; i < level; i++) { w.level += 1; WEAPONS[key].levelUp(w) }
  w.lastAt = -Infinity
  run.player.weapons[key] = w
  return w
}

function enemyAt(run, x, y, hp = 9999) {
  const e = {
    id: run.nextId++, type: 'slime', x, y, hp, maxHp: hp, dmg: 0, xp: 2, speed: 0,
    size: 25, elite: false, minion: false, aggro: true, atkAt: -Infinity, shootAt: -Infinity,
  }
  run.enemies.push(e)
  return e
}

// Забег без стартового magic_bullet — тестируем конкретное оружие в изоляции
function bareRun(...args) {
  const run = createRun(...args)
  delete run.player.weapons.magic_bullet
  return run
}

describe('Таблица оружия §14.1', () => {
  it('статы 1-го уровня и максимумы', () => {
    expect(WEAPONS.aura).toMatchObject({ maxLevel: 5, level1: { damage: 2, cooldown: 800, radius: 50 } })
    expect(WEAPONS.laser_beam).toMatchObject({
      maxLevel: 10, level1: { damage: 3, cooldown: 2200, count: 1, length: 75, width: 6, sweepMs: 3000, gateMs: 500 },
    })
    expect(WEAPONS.lightning_ball).toMatchObject({
      maxLevel: 5, level1: { damage: 2, cooldown: 800, count: 1, maxCount: 2, speed: 3, radius: 10, chainRange: 150, chainHops: 3 },
    })
    expect(WEAPONS.scythe).toMatchObject({ maxLevel: 6, level1: { damage: 5, cooldown: 1200, range: 80, angle: 60, swingMs: 300 } })
  })

  it('уравнение урона §4 действует и на новое оружие', () => {
    expect(weaponDamage(WEAPONS.aura.level1, { baseDamage: 2.5, damageMultiplier: 1 })).toBe(3)
    expect(weaponDamage(WEAPONS.scythe.level1, { baseDamage: 2.5, damageMultiplier: 1 })).toBe(6)
  })
})

describe('Прокачка §14.2', () => {
  it('аура: +2 урона, +8 радиуса, откат не растёт', () => {
    const p = freshPlayer()
    for (let i = 0; i < 5; i++) applyUpgrade(p, 'aura')
    expect(p.weapons.aura).toMatchObject({ level: 5, damage: 10, radius: 82, cooldown: 800 })
  })

  it('лазер: +1 урона, −30 мс (пол 1800), +1 длины; каждый 3-й +1 ширины, на 5 и 10 +1 луч', () => {
    const p = freshPlayer()
    for (let i = 0; i < 10; i++) applyUpgrade(p, 'laser_beam')
    expect(p.weapons.laser_beam).toMatchObject({ level: 10, damage: 12, cooldown: 1930, length: 84, width: 9, count: 3 })
    const w = { level: 1, ...WEAPONS.laser_beam.level1 }
    w.level = 2; WEAPONS.laser_beam.levelUp(w)
    w.level = 3; WEAPONS.laser_beam.levelUp(w)
    expect(w.width).toBe(7)   // уровень 3
    expect(w.count).toBe(1)
  })

  it('шаровая молния: +1 шар до потолка 2, +1 урона, −50 мс (пол 700); чётный +1 цепь, 5-й +30 радиуса цепи', () => {
    const p = freshPlayer()
    for (let i = 0; i < 5; i++) applyUpgrade(p, 'lightning_ball')
    expect(p.weapons.lightning_ball).toMatchObject({
      level: 5, damage: 6, cooldown: 700, count: 2, chainHops: 5, chainRange: 180,
    })
  })

  it('коса: +1 урона, −30 мс (пол 700), +10 дальности; чётный +20° с потолком 360', () => {
    const p = freshPlayer()
    for (let i = 0; i < 6; i++) applyUpgrade(p, 'scythe')
    expect(p.weapons.scythe).toMatchObject({ level: 6, damage: 10, cooldown: 1050, range: 130, angle: 120 })
    const w = { level: 30, ...WEAPONS.scythe.level1, angle: 350 }
    WEAPONS.scythe.levelUp(w)
    expect(w.angle).toBe(360)
    WEAPONS.scythe.levelUp(w)
    expect(w.angle).toBe(360)
  })
})

describe('Подписи карт §14.3', () => {
  it('новые оружия в пуле с именами', () => {
    for (const key of ['aura', 'laser_beam', 'lightning_ball', 'scythe']) {
      expect(UPGRADE_BY_KEY[key]).toMatchObject({ kind: 'weapon' })
      expect(WEAPONS[key].name.length).toBeGreaterThan(0)
    }
    expect(UPGRADES.filter((u) => u.kind === 'weapon')).toHaveLength(7)
  })

  it('дельты по уровням', () => {
    expect(weaponDelta('aura', 0)).toBe('урон 2 · откат 800 мс')
    expect(weaponDelta('aura', 1)).toBe('+2 урона · +8 радиуса')
    expect(weaponDelta('laser_beam', 1)).toBe('+1 урона · +1 длины · −30 мс')
    expect(weaponDelta('laser_beam', 2)).toBe('+1 урона · +1 длины · +1 ширины · −30 мс')
    expect(weaponDelta('laser_beam', 4)).toBe('+1 урона · +1 луч · +1 длины · −30 мс')
    expect(weaponDelta('lightning_ball', 0)).toBe('урон 2 · откат 800 мс')
    expect(weaponDelta('lightning_ball', 1)).toBe('+1 урона · +1 шар · +1 цепи · −50 мс')
    expect(weaponDelta('scythe', 1)).toBe('+1 урона · +10 пкс · +20° · −30 мс')
  })

  it('свежему игроку доступны 7 оружий и все пассивки', () => {
    const avail = availableUpgrades(freshPlayer())
    expect(avail).toHaveLength(7 + UPGRADES.filter((u) => u.kind === 'passive').length)
    for (const key of ['aura', 'laser_beam', 'lightning_ball', 'scythe']) expect(avail).toContain(key)
  })

  it('слоты: незанятое оружие предлагается, пока слотов меньше 6', () => {
    const p = freshPlayer()
    for (const key of ['knives', 'magic_bullet', 'axe', 'aura', 'laser_beam', 'lightning_ball']) applyUpgrade(p, key)
    expect(availableUpgrades(p)).not.toContain('scythe')
    const q = freshPlayer()
    for (const key of ['knives', 'magic_bullet', 'axe', 'aura', 'laser_beam']) applyUpgrade(q, key)
    expect(availableUpgrades(q)).toContain('scythe')
  })

  it('некупленное стартовое оружие в пуле не появляется (§15.5)', () => {
    const p = freshPlayer()
    p.owned = ['magic_bullet']
    const avail = availableUpgrades(p)
    expect(avail).toContain('magic_bullet')
    for (const key of ['aura', 'axe', 'scythe', 'knives', 'lightning_ball', 'laser_beam']) {
      expect(avail).not.toContain(key)
    }
  })
})

describe('Геометрия (чистые функции)', () => {
  it('точка-отрезок для луча', () => {
    expect(pointSegmentDist(0, 0, 0, 75, 60, 0)).toBe(0)
    expect(pointSegmentDist(0, 0, 0, 75, 60, 20)).toBe(20)
    expect(pointSegmentDist(0, 0, 0, 75, 100, 0)).toBe(25)   // за концом луча
    expect(pointSegmentDist(0, 0, 0, 75, -10, 0)).toBe(10)   // позади игрока
  })

  it('разница углов 0..180°', () => {
    expect(angleDiffDeg(0, 0)).toBe(0)
    expect(angleDiffDeg(0, 30)).toBe(30)
    expect(angleDiffDeg(0, 181)).toBe(179)
    expect(angleDiffDeg(350, 10)).toBe(20)
  })
})

describe('Аура в забеге', () => {
  it('урон партией раз в 800 мс, только в радиусе', () => {
    const run = bareRun(seqRand([]))
    const w = give(run, 'aura')
    const p = run.player
    const near = enemyAt(run, p.x + 40, p.y)
    const far = enemyAt(run, p.x + 60, p.y)
    stepRun(run, 1)   // первый тик
    const one = weaponDamage(w, p)
    expect(near.hp).toBe(9999 - one)
    expect(far.hp).toBe(9999)
    stepRun(run, 49)   // t ≈ 833 — второй тик, 800 мс прошло
    expect(near.hp).toBe(9999 - 2 * one)
    expect(far.hp).toBe(9999)
  })

  it('аура игнорирует боезапас и радиус растёт от прокачки', () => {
    const run = bareRun(seqRand([]))
    const w = give(run, 'aura')
    run.player.bonusProjectiles = 3
    run.player.sizeMult = 1.15
    const near = enemyAt(run, run.player.x + Math.trunc(50 * 1.15) - 1, run.player.y)
    stepRun(run, 1)
    expect(9999 - near.hp).toBe(weaponDamage(w, run.player))
  })
})

describe('Лазер в забеге', () => {
  it('залп создаётся без врагов, лучи = count + боезапас', () => {
    const run = bareRun(seqRand([]))
    const w = give(run, 'laser_beam')
    run.player.bonusProjectiles = 2
    stepRun(run, 1)
    expect(w.volley).toMatchObject({ beams: 3 })
    expect(w.lastAt).toBe(run.t)
  })

  it('ворота 500 мс: враг в широком луче получает урон не чаще', () => {
    const run = bareRun(seqRand([]))
    const w = give(run, 'laser_beam')
    w.width = 100   // широкий луч держит врага в коридоре дольше 500 мс
    const p = run.player
    const e = enemyAt(run, p.x + 60, p.y)
    stepRun(run, 1)
    expect(9999 - e.hp).toBe(weaponDamage(w, p))
    stepRun(run, 20)   // t ≈ 350 — ворота ещё закрыты
    expect(9999 - e.hp).toBe(weaponDamage(w, p))
    stepRun(run, 30)   // t ≈ 850 — ворота открылись, ровно один добор
    expect(9999 - e.hp).toBe(2 * weaponDamage(w, p))
  })

  it('вращение: луч доходит до врага сбоку за ~750 мс', () => {
    const run = bareRun(seqRand([]))
    const w = give(run, 'laser_beam')
    const p = run.player
    const e = enemyAt(run, p.x, p.y + 60)   // угол 90°, в пределах длины луча 75
    stepRun(run, 37)   // t ≈ 633 — луч ещё не дошёл
    expect(e.hp).toBe(9999)
    stepRun(run, 8)    // t ≈ 767 — прошёл угол 90°
    expect(9999 - e.hp).toBe(weaponDamage(w, p))
  })
})

describe('Шаровая молния в забеге', () => {
  it('всплеск и цепь: 70% за прыжок, стоп на уроне < 1, дальние не задеты', () => {
    const run = bareRun(seqRand([]))
    const w = give(run, 'lightning_ball')
    w.count = 1   // один шар, чтобы цепь шла от выбранной цели
    const p = run.player
    const a = enemyAt(run, p.x + 30, p.y)
    const b = enemyAt(run, p.x + 70, p.y)
    const c = enemyAt(run, p.x + 90, p.y + 5)
    const d = enemyAt(run, p.x + 110, p.y)
    const far = enemyAt(run, p.x + 500, p.y)
    stepRun(run, 6)   // шар летит 3 пкс/кадр, всплеск у цели на 6-м кадре
    expect(9999 - a.hp).toBe(weaponDamage(w, p))          // 3
    expect(9999 - b.hp).toBe(2)                            // int(3×0.7)
    expect(9999 - c.hp).toBe(1)                            // int(2×0.7)
    expect(d.hp).toBe(9999)                                // int(1×0.7)=0 < 1 — стоп
    expect(far.hp).toBe(9999)
    expect(run.arcs).toHaveLength(2)                       // вспышки цепи живут 3 кадра
    stepRun(run, 6)
    expect(run.arcs).toHaveLength(0)
  })

  it('прыжков не больше max_chain_targets', () => {
    const run = bareRun(seqRand([]))
    const w = give(run, 'lightning_ball')
    w.count = 1
    w.damage = 100   // урон с запасом, чтобы упереться в лимит прыжков
    const p = run.player
    const chain = [30, 70, 90, 110, 130].map((dx, i) => enemyAt(run, p.x + dx, p.y + (i > 1 ? 5 : 0)))
    stepRun(run, 12)
    const hits = chain.map((e) => 9999 - e.hp)
    expect(hits[0]).toBe(101)   // всплеск
    expect(hits.slice(1, 4)).toEqual([70, 49, 34])   // 3 прыжка — потолок
    expect(hits[4]).toBe(0)     // 4-й прыжок запрещён
  })
})

describe('Коса в забеге', () => {
  it('конус: дальность 80, половинный угол 30°, один всплеск на кадр атаки', () => {
    const run = bareRun(seqRand([]))
    const w = give(run, 'scythe')
    const p = run.player
    const hit = enemyAt(run, p.x + 50, p.y)
    const edge = enemyAt(run, p.x + 50, p.y + 25)    // ~26.6° — внутри
    const off = enemyAt(run, p.x, p.y + 60)          // 90° — мимо конуса
    const tooFar = enemyAt(run, p.x + 85, p.y)       // за дальностью
    const behind = enemyAt(run, p.x - 60, p.y)
    stepRun(run, 1)
    const dmg = weaponDamage(w, p)
    expect(9999 - hit.hp).toBe(dmg)
    expect(9999 - edge.hp).toBe(dmg)
    expect(off.hp).toBe(9999)
    expect(tooFar.hp).toBe(9999)
    expect(behind.hp).toBe(9999)
    expect(run.swings).toHaveLength(1)
    stepRun(run, 20)   // анимация 300 мс кончилась, откат 1200 мс не вышел
    expect(run.swings).toHaveLength(0)
    expect(9999 - hit.hp).toBe(dmg)
  })

  it('направление — на ближайшего врага поля, триггер по кандидатам в радиусе +24', () => {
    const run = bareRun(seqRand([]))
    give(run, 'scythe')
    const p = run.player
    enemyAt(run, p.x - 50, p.y)                 // ближайший — замах влево
    const other = enemyAt(run, p.x + 50, p.y)   // позади замаха
    stepRun(run, 1)
    expect(other.hp).toBe(9999)                 // конус влево, правый не задет
    expect(9999 - run.enemies[0].hp).toBe(6)
    expect(ENEMY_HALF_SIZE_MARGIN).toBe(24)
  })
})

describe('Стартовое оружие (game.py:128, weapons.py:62)', () => {
  it('createRun выдаёт magic_bullet сразу: уровень 1 и выстрел в первом кадре', () => {
    const run = createRun(seqRand([]))
    expect(run.player.weapons.magic_bullet).toMatchObject({ key: 'magic_bullet', level: 1 })
    enemyAt(run, run.player.x + 60, run.player.y)
    stepRun(run, 1)
    expect(run.projectiles.some((pr) => pr.weapon === 'magic_bullet')).toBe(true)
  })
})
