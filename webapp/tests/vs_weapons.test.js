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
    weapons: {}, passives: {}, owned: ['magic_bullet', 'ring_of_fire', 'axe', 'scythe', 'knives', 'lightning_ball', 'laser_beam', 'spike_ring', 'frost_aura', 'railgun'],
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
    expect(WEAPONS.ring_of_fire).toMatchObject({ maxLevel: 5, level1: { damage: 2, cooldown: 800, radius: 50 } })
    expect(WEAPONS.laser_beam).toMatchObject({
      maxLevel: 10, level1: { damage: 3, cooldown: 2200, count: 1, length: 75, width: 6, sweepMs: 3000, gateMs: 500 },
    })
    expect(WEAPONS.lightning_ball).toMatchObject({
      maxLevel: 5, level1: { damage: 2, cooldown: 800, count: 1, maxCount: 1, speed: 3, radius: 10, pulseMs: 500, pulseRadius: 60 },
    })
    expect(WEAPONS.scythe).toMatchObject({ maxLevel: 6, level1: { damage: 6, cooldown: 1200, range: 80, angle: 60, swingMs: 300 } })
    expect(WEAPONS.spike_ring).toMatchObject({
      maxLevel: 5, level1: { damage: 4, cooldown: 800, count: 2, orbit: 60, spikeRadius: 7, rotationMs: 2500, hitInterval: 800 },
    })
    expect(WEAPONS.frost_aura).toMatchObject({
      maxLevel: 5, level1: { damage: 3, cooldown: 800, slowRadius: 90, slowFactor: 0.6, slowMs: 1000, zoneRadius: 24, zoneLifetimeMs: 2000, spawnMs: 1200, maxZones: 2 },
    })
    expect(WEAPONS.railgun).toMatchObject({
      maxLevel: 5, level1: { damage: 12, cooldown: 2500, count: 1, length: 600, width: 6, beamMs: 200 },
    })
  })

  it('уравнение урона §4 действует и на новое оружие', () => {
    expect(weaponDamage(WEAPONS.ring_of_fire.level1, { baseDamage: 2.5, damageMultiplier: 1 })).toBe(3)
    expect(weaponDamage(WEAPONS.scythe.level1, { baseDamage: 2.5, damageMultiplier: 1 })).toBe(7)
  })
})

describe('Прокачка §14.2', () => {
  it('аура: +2 урона, +8 радиуса, откат не растёт', () => {
    const p = freshPlayer()
    for (let i = 0; i < 5; i++) applyUpgrade(p, 'ring_of_fire')
    expect(p.weapons.ring_of_fire).toMatchObject({ level: 5, damage: 10, radius: 82, cooldown: 800 })
  })

  it('лазер: +1 урона, −30 мс (пол 1800), +1 длины; каждый 3-й +1 ширины, луч всегда один', () => {
    const p = freshPlayer()
    for (let i = 0; i < 10; i++) applyUpgrade(p, 'laser_beam')
    expect(p.weapons.laser_beam).toMatchObject({ level: 10, damage: 12, cooldown: 1930, length: 84, width: 9, count: 1 })
    const w = { level: 1, ...WEAPONS.laser_beam.level1 }
    w.level = 2; WEAPONS.laser_beam.levelUp(w)
    w.level = 3; WEAPONS.laser_beam.levelUp(w)
    expect(w.width).toBe(7)   // уровень 3
    expect(w.count).toBe(1)
  })

  it('шаровая молния: шаров всегда 1, +1 урона, −50 мс (пол 700); чётный +10 радиуса пульса', () => {
    const p = freshPlayer()
    for (let i = 0; i < 5; i++) applyUpgrade(p, 'lightning_ball')
    expect(p.weapons.lightning_ball).toMatchObject({
      level: 5, damage: 6, cooldown: 700, count: 1, pulseRadius: 80,
    })
  })

  it('коса: +1 урона, −30 мс (пол 700), +10 дальности; чётный +20° с потолком 360', () => {
    const p = freshPlayer()
    for (let i = 0; i < 6; i++) applyUpgrade(p, 'scythe')
    expect(p.weapons.scythe).toMatchObject({ level: 6, damage: 11, cooldown: 1050, range: 130, angle: 120 })
    const w = { level: 30, ...WEAPONS.scythe.level1, angle: 350 }
    WEAPONS.scythe.levelUp(w)
    expect(w.angle).toBe(360)
    WEAPONS.scythe.levelUp(w)
    expect(w.angle).toBe(360)
  })

  it('шипы: +2 урона, +1 шип; чётный уровень — +5 орбиты', () => {
    const p = freshPlayer()
    for (let i = 0; i < 5; i++) applyUpgrade(p, 'spike_ring')
    expect(p.weapons.spike_ring).toMatchObject({ level: 5, damage: 12, count: 6, orbit: 70 })
  })

  it('позёмка: +1 урона зоны, +10 радиуса поля; чётный — +1 зона', () => {
    const p = freshPlayer()
    for (let i = 0; i < 5; i++) applyUpgrade(p, 'frost_aura')
    expect(p.weapons.frost_aura).toMatchObject({ level: 5, damage: 7, slowRadius: 130, maxZones: 4 })
  })

  it('рельсотрон: +4 урона; каждый 3-й — +1 ширины', () => {
    const p = freshPlayer()
    for (let i = 0; i < 5; i++) applyUpgrade(p, 'railgun')
    expect(p.weapons.railgun).toMatchObject({ level: 5, damage: 28, width: 7 })
  })
})

describe('Подписи карт §14.3', () => {
  it('новые оружия в пуле с именами', () => {
    for (const key of ['ring_of_fire', 'laser_beam', 'lightning_ball', 'scythe', 'spike_ring', 'frost_aura', 'railgun']) {
      expect(UPGRADE_BY_KEY[key]).toMatchObject({ kind: 'weapon' })
      expect(WEAPONS[key].name.length).toBeGreaterThan(0)
    }
    expect(UPGRADES.filter((u) => u.kind === 'weapon')).toHaveLength(10)
  })

  it('дельты по уровням', () => {
    expect(weaponDelta('ring_of_fire', 0)).toBe('урон 2 · откат 800 мс')
    expect(weaponDelta('ring_of_fire', 1)).toBe('+2 урона · +8 радиуса')
    expect(weaponDelta('laser_beam', 1)).toBe('+1 урона · +1 длины · −30 мс')
    expect(weaponDelta('laser_beam', 2)).toBe('+1 урона · +1 длины · +1 ширины · −30 мс')
    expect(weaponDelta('laser_beam', 4)).toBe('+1 урона · +1 длины · −30 мс')
    expect(weaponDelta('lightning_ball', 0)).toBe('урон 2 · откат 800 мс')
    expect(weaponDelta('lightning_ball', 1)).toBe('+1 урона · +10 радиуса · −50 мс')
    expect(weaponDelta('scythe', 1)).toBe('+1 урона · +10 пкс · +20° · −30 мс')
    expect(weaponDelta('spike_ring', 0)).toBe('урон 4 · откат 800 мс')
    expect(weaponDelta('spike_ring', 1)).toBe('+2 урона · +1 шип · +5 орбиты')
    expect(weaponDelta('spike_ring', 2)).toBe('+2 урона · +1 шип')
    expect(weaponDelta('frost_aura', 0)).toBe('урон 3 · откат 800 мс')
    expect(weaponDelta('frost_aura', 1)).toBe('+1 урона · +10 радиуса · +1 зоны')
    expect(weaponDelta('frost_aura', 2)).toBe('+1 урона · +10 радиуса')
    expect(weaponDelta('railgun', 0)).toBe('урон 12 · откат 2500 мс')
    expect(weaponDelta('railgun', 1)).toBe('+4 урона')
    expect(weaponDelta('railgun', 2)).toBe('+4 урона · +1 ширины')
  })

  it('свежему игроку доступны 10 оружий и все пассивки', () => {
    const avail = availableUpgrades(freshPlayer())
    expect(avail).toHaveLength(10 + UPGRADES.filter((u) => u.kind === 'passive').length)
    for (const key of ['ring_of_fire', 'laser_beam', 'lightning_ball', 'scythe', 'spike_ring', 'frost_aura', 'railgun']) expect(avail).toContain(key)
  })

  it('слоты: незанятое оружие предлагается, пока слотов меньше 6', () => {
    const p = freshPlayer()
    for (const key of ['knives', 'magic_bullet', 'axe', 'ring_of_fire', 'laser_beam', 'lightning_ball']) applyUpgrade(p, key)
    expect(availableUpgrades(p)).not.toContain('scythe')
    const q = freshPlayer()
    for (const key of ['knives', 'magic_bullet', 'axe', 'ring_of_fire', 'laser_beam']) applyUpgrade(q, key)
    expect(availableUpgrades(q)).toContain('scythe')
  })

  it('некупленное стартовое оружие в пуле не появляется (§15.5)', () => {
    const p = freshPlayer()
    p.owned = ['magic_bullet']
    const avail = availableUpgrades(p)
    expect(avail).toContain('magic_bullet')
    for (const key of ['ring_of_fire', 'axe', 'scythe', 'knives', 'lightning_ball', 'laser_beam', 'spike_ring', 'frost_aura', 'railgun']) {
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

describe('Кольцо пламени в забеге', () => {
  it('урон партией раз в 800 мс, только в радиусе', () => {
    const run = bareRun(seqRand([]))
    const w = give(run, 'ring_of_fire')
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
    const w = give(run, 'ring_of_fire')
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
  it('пульс: урон всем рядом, не гаснет об врагов, повтор по кулдауну', () => {
    const run = bareRun(seqRand([]))
    const w = give(run, 'lightning_ball')
    w.count = 1
    const p = run.player
    const a = enemyAt(run, p.x + 30, p.y)
    const b = enemyAt(run, p.x + 50, p.y)
    const far = enemyAt(run, p.x + 200, p.y)
    const dmg = weaponDamage(w, p)
    stepRun(run, 1)   // первый пульс - сразу при появлении шара
    expect(9999 - a.hp).toBe(dmg)
    expect(9999 - b.hp).toBe(dmg)
    expect(far.hp).toBe(9999)
    expect(run.projectiles).toHaveLength(1)   // шар жив - не гаснет об врагов
    expect(run.arcs).toHaveLength(2)          // дуга к каждому задетому
    stepRun(run, 29)   // t ≈ 500 мс - кулдаун пульса ещё не истёк
    expect(run.arcs).toHaveLength(0)          // вспышки погасли через 3 кадра
    expect(9999 - a.hp).toBe(dmg)
    stepRun(run, 2)    // t ≈ 533 мс - второй пульс
    expect(9999 - a.hp).toBe(2 * dmg)
    expect(run.projectiles).toHaveLength(1)
  })

  it('шар гаснет на максимальной дистанции', () => {
    const run = bareRun(seqRand([]))
    give(run, 'lightning_ball')
    stepRun(run, 100)   // 300 пкс / 3 пкс за кадр = 100 кадров
    expect(run.projectiles).toHaveLength(0)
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
    expect(9999 - run.enemies[0].hp).toBe(7)
    expect(ENEMY_HALF_SIZE_MARGIN).toBe(24)
  })
})

describe('Шипастое кольцо в забеге', () => {
  it('контактный урон шипом: два прохода за оборот при 2 шипах', () => {
    const run = bareRun(seqRand([]))
    const w = give(run, 'spike_ring')
    const p = run.player
    const e = enemyAt(run, p.x + 60, p.y)   // орбита 60 — восточная точка
    stepRun(run, 1)
    const dmg = weaponDamage(w, p)
    expect(9999 - e.hp).toBe(dmg)           // восточный шип в первом кадре
    stepRun(run, 71)    // t ≈ 1200 — второй шип (западный) проходит восток
    expect(9999 - e.hp).toBe(2 * dmg)
    stepRun(run, 130)   // t ≈ 2500 — восточный шип на новом обороте
    expect(9999 - e.hp).toBe(3 * dmg)
  })

  it('боезапас добавляет шипы', () => {
    const run = bareRun(seqRand([]))
    const w = give(run, 'spike_ring')
    run.player.bonusProjectiles = 2
    // шипов 4: в первых кадрах — восточный и южный
    const east = enemyAt(run, run.player.x + 60, run.player.y)
    const south = enemyAt(run, run.player.x, run.player.y + 60)
    stepRun(run, 1)
    expect(9999 - east.hp).toBe(weaponDamage(w, run.player))
    expect(9999 - south.hp).toBe(weaponDamage(w, run.player))
  })
})

describe('Позёмка в забеге', () => {
  it('враг в поле получает статус SLOW', () => {
    const run = bareRun(seqRand([]))
    give(run, 'frost_aura')
    const p = run.player
    const e = enemyAt(run, p.x + 50, p.y)
    stepRun(run, 1)
    expect(e.effects.SLOW).toBeTruthy()
    expect(e.effects.SLOW.damagePerTick).toBe(0)
  })

  it('микро-зона бьёт тиком всех врагов в зоне', () => {
    const run = bareRun(seqRand([]))
    const w = give(run, 'frost_aura')
    const p = run.player
    const e = enemyAt(run, p.x + 30, p.y)
    const far = enemyAt(run, p.x + 200, p.y)
    w.zones = [{ x: p.x + 30, y: p.y, at: run.t, lastTick: -Infinity }]
    stepRun(run, 1)
    const dmg = weaponDamage(w, p)
    expect(9999 - e.hp).toBe(dmg)
    expect(far.hp).toBe(9999)
  })

  it('зона спавнится на враге в поле и бьёт сразу при спавне', () => {
    const run = bareRun(seqRand([0, 0]))
    const w = give(run, 'frost_aura')
    const p = run.player
    const e = enemyAt(run, p.x + 30, p.y)
    const far = enemyAt(run, p.x + 200, p.y)
    stepRun(run, 1)
    const dmg = weaponDamage(w, p)
    expect(9999 - e.hp).toBe(dmg)
    expect(far.hp).toBe(9999)
  })

  it('зона умирает по zoneLifetimeMs', () => {
    const run = bareRun(seqRand([]))
    const w = give(run, 'frost_aura')
    w.spawnMs = Infinity   // отключаем спавн новых зон
    w.zones = [{ x: run.player.x + 30, y: run.player.y, at: run.t, lastTick: run.t }]
    stepRun(run, 121)   // 2000 мс жизни зоны позади
    expect(w.zones).toHaveLength(0)
  })
})

describe('Рельсотрон в забеге', () => {
  it('луч бьёт всех на линии, мимо линии не попадает', () => {
    const run = bareRun(seqRand([]))
    const w = give(run, 'railgun')
    const p = run.player
    const onLine = enemyAt(run, p.x + 100, p.y)
    const behind = enemyAt(run, p.x + 250, p.y)
    const offLine = enemyAt(run, p.x + 160, p.y - 80)
    stepRun(run, 1)
    const dmg = weaponDamage(w, p)
    expect(9999 - onLine.hp).toBe(dmg)
    expect(9999 - behind.hp).toBe(dmg)   // пробивает всех на линии
    expect(offLine.hp).toBe(9999)
    expect(run.beams).toHaveLength(1)
    expect(run.beams[0]).toMatchObject({ length: 600 })
  })

  it('второй луч на последнем уровне — во второго ближайшего', () => {
    const run = bareRun(seqRand([]))
    const w = give(run, 'railgun', 5)
    const p = run.player
    const a = enemyAt(run, p.x + 100, p.y)
    const b = enemyAt(run, p.x, p.y - 100)
    stepRun(run, 1)
    const dmg = weaponDamage(w, p)
    expect(9999 - a.hp).toBe(dmg)
    expect(9999 - b.hp).toBe(dmg)
    expect(run.beams).toHaveLength(2)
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
