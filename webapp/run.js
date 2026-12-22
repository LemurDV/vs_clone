// Headless машина забега «Выживача»: чистое состояние + stepRun по кадрам.
// Детерминизм: весь случай — через внедрённый rand() (см. tests/frontend/vs_logic.test.js).
// Рендер берёт состояние как есть (scene.js), HUD — VsView.

import {
  FRAME_MS, PLAYER_BASE, ENEMY_RADIUS, ENEMY_TYPES, SPAWN, ELITE, RARITIES,
  RANGED, MAGNET_SPEED, COIN_CHANCE, POTION, WEAPONS, ENEMY_HALF_SIZE_MARGIN,
  multipliersAt, spawnStats, randInt, pickRarity, potionDrop, weaponDamage, xpLevelUp,
  rollChoices, applyUpgrade, pointSegmentDist, angleDiffDeg,
  STATUS_COLORS, createStatus, applyStatus, ELEMENTS, rollScraps, rollGemDrop, checkEvolutions,
  CRIT_COLOR, CRIT_SPREAD, DAMAGE_SPREAD, DAMAGE_COLOR, GEM_COLORS,
  ITEM_RARITIES, ITEM_SLOT_IDS, itemRollFor, rollItem, weightedRarity,
} from './logic.js?v=7'
import {
  applyMetaTree, applyCharacterBonuses, applyItemAffixes, itemDisplayName,
  GEM_NAMES, MATERIALS,
} from './meta.js?v=5'

const OVERLAP_PLAYER_ORB = { x: (PLAYER_BASE.spriteW + 20) / 2, y: (PLAYER_BASE.spriteH + 20) / 2 }
const OVERLAP_PLAYER_COIN = { x: (PLAYER_BASE.spriteW + 10) / 2, y: (PLAYER_BASE.spriteH + 10) / 2 }
const OVERLAP_PLAYER_POTION = { x: (PLAYER_BASE.spriteW + POTION.size) / 2, y: (PLAYER_BASE.spriteH + POTION.size) / 2 }
const GEM_SIZE = 20
const MATERIAL_SIZE = 12
const OVERLAP_PLAYER_GEM = { x: (PLAYER_BASE.spriteW + GEM_SIZE) / 2, y: (PLAYER_BASE.spriteH + GEM_SIZE) / 2 }
const OVERLAP_PLAYER_MAT = { x: (PLAYER_BASE.spriteW + MATERIAL_SIZE) / 2, y: (PLAYER_BASE.spriteH + MATERIAL_SIZE) / 2 }
const ITEM_SIZE = 20
const OVERLAP_PLAYER_ITEM = { x: (PLAYER_BASE.spriteW + ITEM_SIZE) / 2, y: (PLAYER_BASE.spriteH + ITEM_SIZE) / 2 }
const FEED_MS = 5000
const FEED_ROWS = 5
const POP_MS = 900
const GOLD_POP_MS = 2000
// Шар молний гаснет, пролетев 300 пкс (weapons/lightning_ball_weapon.py)
const BALL_MAX_DIST = 300

// tier — сложность, tree — метадерево, characterId — герой, equippedItems —
// надетые предметы героя ({слот: предмет}), gem — сокет-самоцвет героя,
// owned — купленное стартовое оружие (§15.4–15.7, §15.9).
// Порядок старта: персонаж → дерево → предметы → самоцвет.
export function createRun(rand, { tier = 1, tree = {}, characterId = null, equippedItems = null, gem = null, owned = ['magic_bullet'] } = {}) {
  const state = {
    rand,
    tier,
    tree,
    t: 0,
    over: false,
    paused: false,
    player: {
      x: 0, y: 0, maxHp: PLAYER_BASE.maxHp, hp: PLAYER_BASE.maxHp, radius: PLAYER_BASE.radius,
      level: 1, exp: 0, needed: PLAYER_BASE.xpStart, xpMult: PLAYER_BASE.xpMultiplier,
      damageMultiplier: PLAYER_BASE.damageMultiplier, baseDamage: PLAYER_BASE.baseDamage,
      speed: PLAYER_BASE.speed, magnet: PLAYER_BASE.magnet, critChance: PLAYER_BASE.critChance,
      critDamage: PLAYER_BASE.critDamage, vampire: PLAYER_BASE.vampire,
      critVampire: PLAYER_BASE.critVampire, coinMult: PLAYER_BASE.coinMult,
      hpRegen: PLAYER_BASE.hpRegen,
      sizeMult: PLAYER_BASE.sizeMult, cooldownMult: PLAYER_BASE.cooldownMult,
      bonusProjectiles: PLAYER_BASE.bonusProjectiles, expBoost: PLAYER_BASE.expBoost,
      coinChance: COIN_CHANCE,
      weapons: {}, passives: {}, elements: {}, owned: [...owned],
    },
    dir: { x: 0, y: 0 },
    enemies: [],
    projectiles: [],
    eProjectiles: [],
    orbs: [],
    coinsArr: [],
    potions: [],
    gemsArr: [],
    materialsArr: [],
    itemsArr: [],
    feed: [],
    gemsCollected: {},
    materialsCollected: {},
    itemsCollected: [],
    pops: [],
    swings: [],
    arcs: [],
    spawnAt: SPAWN.intervalMs,
    eliteAt: ELITE.intervalMs,
    regenAt: 5000,
    pending: null,
    kills: 0,
    coinsCollected: 0,
    nextId: 1,
  }
  applyCharacterBonuses(state.player, characterId)
  applyMetaTree(state.player, tree)
  applyItemAffixes(state.player, equippedItems)
  // Стартовое оружие выдаётся сразу, как в Python (game.py:128 init_game);
  // меню выбора стартового в вебе нет — дефолт magic_bullet (weapons.py:62)
  state.player.weapons.magic_bullet = { key: 'magic_bullet', level: 1, ...WEAPONS.magic_bullet.level1 }
  state.player.hp = state.player.maxHp
  if (gem) addElement(state, gem.gemId ?? gem.id, gem.level ?? 1)
  return state
}

// Самоцвет активен на весь забег и запускает проверку эволюций (§14.4, §15.3);
// ветер — пассивный стат: +3% к шансу и урону крита за уровень (wind_element.py)
export function addElement(state, gemId, level = 1) {
  if (!ELEMENTS[gemId]) return null
  state.player.elements[gemId] = level
  const el = ELEMENTS[gemId]
  if (el.critStep) {
    state.player.critChance += el.critStep * level
    state.player.critDamage += el.critStep * level
  }
  return checkEvolutions(state.player)
}

export function setMoveDir(state, dx, dy) {
  state.dir.x = dx
  state.dir.y = dy
}

// Опыт: experience += int(orb × exp_boost)
function gainXp(state, value) {
  const p = state.player
  p.exp += Math.trunc(value * p.expBoost)
}

// Порог достигнут — level-up, мир встаёт, пока открыт выбор карты
function checkLevelUp(state) {
  const p = state.player
  if (p.exp >= p.needed && !state.pending) {
    xpLevelUp(p)
    state.pending = rollChoices(state.rand, p)
  }
}

function spawnRegular(state) {
  const p = state.player
  const cap = SPAWN.capBase + SPAWN.capPerLevel * p.level
  if (state.enemies.length >= cap) return
  const m = multipliersAt(state.t, state.tier)
  const typeKey = weightedTypePick(state.rand)
  const s = spawnStats(typeKey, m)
  const [x, y] = ringPoint(state, SPAWN.minDist, SPAWN.maxDist)
  state.enemies.push(makeEnemy(state, typeKey, x, y, s))
}

function weightedTypePick(rand) {
  let total = 0
  for (const key in ENEMY_TYPES) total += ENEMY_TYPES[key].weight
  let roll = rand() * total
  for (const key in ENEMY_TYPES) {
    roll -= ENEMY_TYPES[key].weight
    if (roll < 0) return key
  }
  return 'slime'
}

function ringPoint(state, minDist, maxDist) {
  const p = state.player
  const angle = state.rand() * Math.PI * 2
  const dist = minDist + state.rand() * (maxDist - minDist)
  return [Math.trunc(p.x + Math.cos(angle) * dist), Math.trunc(p.y + Math.sin(angle) * dist)]
}

function makeEnemy(state, typeKey, x, y, s, extra = {}) {
  const base = ENEMY_TYPES[typeKey]
  return {
    id: state.nextId++,
    type: typeKey,
    x, y,
    hp: s.hp, maxHp: s.hp,
    dmg: s.dmg,
    xp: s.xp,
    speed: s.speed,
    size: base.w,
    ranged: !!base.ranged,
    atkAt: -Infinity,
    shootAt: -Infinity,
    aggro: true,
    elite: false,
    minion: false,
    rarity: null,
    leaderId: null,
    ...extra,
  }
}

// Элита: любой тип по весам спавна ×1.4, редкость, свита 2–4 вперемешку
// (enemy_manager.py:157-212); мимик — сундук: монеты чаще и жирнее
function spawnElite(state) {
  const elites = state.enemies.filter((e) => e.elite)
  if (elites.length >= ELITE.maxOnMap) return
  const m = multipliersAt(state.t, state.tier)
  const typeKey = weightedTypePick(state.rand)
  const rarity = pickRarity(state.rand, m.tier)
  const r = RARITIES[rarity]
  const s = spawnStats(typeKey, m)
  const [x, y] = ringPoint(state, SPAWN.minDist, SPAWN.maxDist)
  const elite = makeEnemy(state, typeKey, x, y, {
    hp: Math.trunc(Math.trunc(s.hp * r.hp)),
    dmg: Math.trunc(Math.trunc(s.dmg * r.dmg)),
    xp: Math.trunc(Math.trunc(s.xp * r.xp)),
    speed: s.speed,
  }, { elite: true, rarity, aggro: false, size: Math.trunc(ENEMY_TYPES[typeKey].w * ELITE.size) })
  state.enemies.push(elite)
  const count = randInt(state.rand, ELITE.packMin, ELITE.packMax)
  for (let i = 0; i < count; i++) {
    // Тип каждого миньона свой: у слайма-элиты в свите могут быть мыши
    const minionKey = weightedTypePick(state.rand)
    const ms = spawnStats(minionKey, m)
    const minion = makeEnemy(state, minionKey,
      elite.x + randInt(state.rand, -ELITE.spread, ELITE.spread),
      elite.y + randInt(state.rand, -ELITE.spread, ELITE.spread), {
        hp: Math.trunc(Math.trunc(ms.hp * r.hp * ELITE.minionRatio)),
        dmg: Math.trunc(Math.trunc(ms.dmg * r.dmg * ELITE.minionRatio)),
        xp: Math.trunc(Math.trunc(ms.xp * r.xp * ELITE.minionRatio)),
        speed: ms.speed,
      }, { minion: true, rarity, aggro: false, leaderId: elite.id, size: Math.trunc(ENEMY_TYPES[minionKey].w * ELITE.size * 0.8) })
    state.enemies.push(minion)
  }
}

function moveToward(mover, tx, ty, speed) {
  const dx = tx - mover.x
  const dy = ty - mover.y
  const len = Math.hypot(dx, dy)
  if (len > 0) {
    mover.x += (dx / len) * speed
    mover.y += (dy / len) * speed
  }
}

// Лут убитого врага: orbs всегда, монеты, зелье, с элит — тряпки и самоцвет
// (spec §7, §12, §15.3, §15.6); порядок бросков: монеты → зелье → тряпки → самоцвет.
// Мимик — сундук: монеты чаще и вдвое жирнее (loot_system.py)
export function killEnemy(state, e) {
  state.kills += 1
  state.orbs.push({ id: state.nextId++, x: e.x, y: e.y, value: e.xp })
  const p = state.player
  const goldMult = e.type === 'mimic_chest' ? 2 : 1
  if (e.elite) {
    const [low, high] = RARITIES[e.rarity].coins
    const factor = 1 + ELITE.coinTierFactor * (multipliersAt(state.t, state.tier).tier - 1)
    const count = randInt(state.rand, Math.trunc(low * factor), Math.trunc(high * factor))
    for (let i = 0; i < count; i++) {
      state.coinsArr.push({ id: state.nextId++, x: e.x + randInt(state.rand, -20, 20), y: e.y + randInt(state.rand, -20, 20), value: randInt(state.rand, 1, 3) * goldMult })
    }
  } else if (state.rand() < (e.type === 'mimic_chest' ? 0.5 : p.coinChance)) {
    state.coinsArr.push({ id: state.nextId++, x: e.x, y: e.y, value: randInt(state.rand, 1, 3) * goldMult })
  }
  if (potionDrop(state.rand, e.elite)) {
    state.potions.push({ id: state.nextId++, x: e.x, y: e.y })
  }
  if (e.elite) {
    const scraps = rollScraps(state.rand, e.rarity)
    if (scraps) state.materialsArr.push({ id: state.nextId++, x: e.x, y: e.y, matId: scraps.matId, count: scraps.count })
    const gem = rollGemDrop(state.rand, state.tree?.gem_hunting || 0, e.rarity)
    if (gem) state.gemsArr.push({ id: state.nextId++, x: e.x, y: e.y, gemId: gem.gemId })
  }
  // Предмет экипировки: обычные мобы — редкий шанс (белый/синий),
  // элиты — по своей редкости (loot_system.py try_drop_item)
  const itemRoll = itemRollFor(e)
  if (itemRoll && state.rand() < itemRoll.chance) {
    const slotId = ITEM_SLOT_IDS[Math.floor(state.rand() * ITEM_SLOT_IDS.length)]
    const rarity = weightedRarity(state.rand, itemRoll.weights)
    state.itemsArr.push({ id: state.nextId++, x: e.x, y: e.y, item: rollItem(state.rand, slotId, rarity) })
  }
}

function damageEnemy(state, e, rawDamage) {
  const p = state.player
  let dmg = rawDamage
  const crit = state.rand() < p.critChance
  if (crit) dmg = Math.trunc(dmg * p.critDamage)
  e.hp -= dmg
  pushDamagePop(state, e, dmg, crit)
  // crit_vampire лечит за крит (§15.4)
  if (crit && p.critVampire > 0) {
    p.hp = Math.min(p.maxHp, p.hp + p.critVampire)
    state.pops.push({ id: state.nextId++, x: p.x, y: p.y - 26, text: `+${p.critVampire}`, until: state.t + POP_MS })
  }
  if (e.hp <= 0) killEnemy(state, e)
}

// Цифра урона над врагом: крит — «30!» крупным кремово-золотым и кучнее
// у точки попадания, обычный — шире рассыпан (§15.10, entities/damage_text.py)
function pushDamagePop(state, e, dmg, crit) {
  const spread = crit ? CRIT_SPREAD : DAMAGE_SPREAD
  const offset = () => Math.trunc((state.rand() * 2 - 1) * spread)
  state.pops.push({
    id: state.nextId++, x: e.x + offset(), y: e.y + offset(),
    text: crit ? `${dmg}!` : String(dmg),
    color: crit ? CRIT_COLOR : DAMAGE_COLOR, big: crit, until: state.t + POP_MS,
  })
}

// Волна оружия: снаряды до count + bonus − живых; ножи/топоры/шары летят
// в случайные стороны, пуля — в ближайших врагов
function fireWeapon(state, key, w) {
  const p = state.player
  const last = w.lastAt ?? -Infinity
  if (state.t - last <= w.cooldown * p.cooldownMult) return
  const live = state.projectiles.filter((pr) => pr.weapon === key).length
  const quota = w.count + p.bonusProjectiles - live
  let fired = 0
  if (key === 'magic_bullet') {
    for (const target of nearestEnemies(state, quota)) {
      if (fired >= quota) break
      fired += 1
      spawnProjectile(state, key, w, target)
    }
  } else {
    for (let i = 0; i < quota; i++) {
      fired += 1
      spawnProjectile(state, key, w, null)
    }
  }
  if (fired > 0) w.lastAt = state.t
}
function nearestEnemies(state, n) {
  const p = state.player
  return [...state.enemies]
    .map((e) => [dist(e, p), e])
    .sort((a, b) => a[0] - b[0])
    .slice(0, n)
    .map(([, e]) => e)
}

function spawnProjectile(state, key, w, target) {
  const p = state.player
  const id = state.nextId++
  if (key === 'knives') {
    // случайное направление фиксируется в момент броска
    const angle = state.rand() * Math.PI * 2
    state.projectiles.push({
      id, kind: 'knife', weapon: key, x: p.x, y: p.y,
      vx: Math.cos(angle) * w.speed, vy: Math.sin(angle) * w.speed,
      traveled: 0, maxDist: w.maxDist, hit: new Set(), sizeMult: p.sizeMult,
    })
  } else if (key === 'magic_bullet') {
    state.projectiles.push({
      id, kind: 'bullet', weapon: key, x: p.x, y: p.y,
      speed: w.speed, targetId: target.id, radius: w.radius * p.sizeMult, hit: null,
    })
  } else if (key === 'lightning_ball') {
    const angle = state.rand() * Math.PI * 2
    state.projectiles.push({
      id, kind: 'ball', weapon: key, x: p.x, y: p.y,
      vx: Math.cos(angle) * w.speed, vy: Math.sin(angle) * w.speed,
      speed: w.speed, traveled: 0, maxDist: BALL_MAX_DIST,
      radius: w.radius * p.sizeMult,
    })
  } else if (key === 'axe') {
    const angle = state.rand() * Math.PI * 2
    state.projectiles.push({
      id, kind: 'axe', weapon: key, x: p.x, y: p.y,
      vx: Math.cos(angle) * w.speed, vy: Math.sin(angle) * w.speed,
      speed: w.speed, traveled: 0, maxDist: w.maxDist, phase: 'out',
      hit: new Set(), radius: w.radius * p.sizeMult, spin: 0,
    })
  }
}

// Оружие без снарядов (§14): аура тикает, лазер крутит залп, семейство косы машет конусом
const AREA_WEAPONS = new Set(['aura', 'laser_beam', 'scythe', 'blood_scythe', 'demonic_scythe'])

// Волна урона: крит за удар, вампиризм после партии (collision_system.py:16-86)
function applyBatches(state, hits) {
  const p = state.player
  for (const [weapon, batch] of hits) {
    for (const { enemy, damage } of batch) {
      if (enemy.hp <= 0) continue
      damageEnemy(state, enemy, damage)
      // элементы применяются, только если враг пережил прямой удар
      if (enemy.hp > 0) {
        applyWeaponStatus(state, weapon, enemy)
        applyElements(state, enemy, damage)
      }
    }
    if (p.vampire > 0) p.hp = Math.min(p.maxHp, p.hp + batch.length * p.vampire)
  }
}

// Оружейные статусы эволюций косы (§14): кровотечение = bleed_damage×2,
// горение = base_damage 1; шанс 1.0 — кубик всё равно бросается
function applyWeaponStatus(state, weapon, enemy) {
  const spec = WEAPONS[weapon]
  if (!spec) return
  if (spec.bleedChance && state.rand() < spec.bleedChance) applyStatus(enemy, createStatus('BLEED', 2), state.t)
  if (spec.burnChance && state.rand() < spec.burnChance) applyStatus(enemy, createStatus('BURN', 1), state.t)
}

// Элементы на попадании (§15.1): кровь лечит на каждом ударе; статусные
// (огонь/яд/кровь) не бросают кубик, если у врага уже есть их эффект
// (самозаряд-защита); вода всплеском бьёт соседей
function applyElements(state, enemy, rawDamage) {
  const p = state.player
  for (const [elId, level] of Object.entries(p.elements)) {
    const el = ELEMENTS[elId]
    if (!el) continue
    if (el.heal) {
      const heal = el.heal(rawDamage, level)
      p.hp = Math.min(p.maxHp, p.hp + heal)
      state.pops.push({ id: state.nextId++, x: p.x, y: p.y - 26, text: `+${heal}`, until: state.t + POP_MS })
    }
    if (el.splash && state.rand() < el.chance(level)) {
      applySplash(state, enemy, el.splash(rawDamage))
      continue
    }
    if (!el.effect || enemy.effects?.[el.effect]) continue
    if (state.rand() < el.chance(level)) {
      applyStatus(enemy, createStatus(el.effect, el.dot(rawDamage, level)), state.t)
    }
  }
}

// Всплеск: урон соседям в радиусе от цели (сама цель удар уже получила);
// урон напрямую, без крита — это не удар оружием (collision_system.py)
function applySplash(state, target, damage) {
  for (const e of state.enemies) {
    if (e.hp <= 0 || e === target) continue
    if (dist(e, target) <= ELEMENTS.water.splashRadius) {
      e.hp -= damage
      if (e.hp <= 0) killEnemy(state, e)
    }
  }
}

// Тики DoT: тот же take_damage, число в цвете эффекта; убийство — обычный лут
function updateStatusTicks(state) {
  for (const e of state.enemies) {
    if (e.hp <= 0 || !e.effects) continue
    for (const type of Object.keys(e.effects)) {
      const f = e.effects[type]
      if (state.t - f.start > f.duration) { delete e.effects[type]; continue }
      if (state.t - f.lastTick > f.tickInterval) {
        f.lastTick = state.t
        e.hp -= f.damagePerTick
        state.pops.push({ id: state.nextId++, x: e.x, y: e.y, text: String(f.damagePerTick), color: STATUS_COLORS[type], until: state.t + POP_MS })
        if (e.hp <= 0) killEnemy(state, e)
      }
    }
  }
}

function updateAreaWeapons(state) {
  const p = state.player
  const hits = new Map()   // weapon key → [{ enemy, damage }]
  const aura = p.weapons.aura
  if (aura && state.t - (aura.lastAt ?? -Infinity) > aura.cooldown * p.cooldownMult) {
    aura.lastAt = state.t
    const r = aura.radius * p.sizeMult
    for (const e of state.enemies) {
      if (e.hp <= 0 || dist(e, p) > r) continue
      pushHit(hits, 'aura', e, weaponDamage(aura, p))
    }
  }
  const laser = p.weapons.laser_beam
  if (laser) {
    if (state.t - (laser.lastAt ?? -Infinity) > laser.cooldown * p.cooldownMult) {
      laser.lastAt = state.t
      laser.volley = { at: state.t, beams: laser.count + p.bonusProjectiles }
      // ворота пер-враговые живут дольше залпа; подчищаем протухшие
      if (laser.gates) {
        for (const [id, at] of laser.gates) {
          if (state.t - at > laser.gateMs) laser.gates.delete(id)
        }
      } else {
        laser.gates = new Map()
      }
    }
    const elapsed = state.t - laser.volley.at
    if (elapsed < laser.sweepMs) {
      const reach = ENEMY_RADIUS + laser.width * p.sizeMult
      for (let i = 0; i < laser.volley.beams; i++) {
        const angle = (elapsed / laser.sweepMs) * Math.PI * 2 + (i / laser.volley.beams) * Math.PI * 2
        for (const e of state.enemies) {
          if (e.hp <= 0) continue
          if (pointSegmentDist(p.x, p.y, angle, laser.length, e.x, e.y) > reach) continue
          if (state.t - (laser.gates.get(e.id) ?? -Infinity) <= laser.gateMs) continue
          laser.gates.set(e.id, state.t)
          pushHit(hits, 'laser_beam', e, weaponDamage(laser, p))
        }
      }
    }
  }
  for (const key of ['scythe', 'blood_scythe', 'demonic_scythe']) {
    const scythe = p.weapons[key]
    if (!scythe || state.t - (scythe.lastAt ?? -Infinity) <= scythe.cooldown * p.cooldownMult) continue
    const reach = scythe.range * p.sizeMult
    const candidates = state.enemies.filter((e) => e.hp > 0 && dist(e, p) <= reach + ENEMY_HALF_SIZE_MARGIN)
    if (!candidates.length) continue
    scythe.lastAt = state.t
    // замах в сторону ближайшего врага всего поля (scythe.py:94-118)
    let near = null
    let nearD = Infinity
    for (const e of state.enemies) {
      if (e.hp <= 0) continue
      const d = dist(e, p)
      if (d < nearD) { nearD = d; near = e }
    }
    const angle = Math.atan2(near.y - p.y, near.x - p.x)
    for (const e of candidates) {
      if (dist(e, p) > reach) continue
      const deg = (a) => a * 180 / Math.PI
      if (angleDiffDeg(deg(Math.atan2(e.y - p.y, e.x - p.x)), deg(angle)) > scythe.angle / 2) continue
      pushHit(hits, key, e, weaponDamage(scythe, p))
    }
    state.swings.push({ id: state.nextId++, x: p.x, y: p.y, angle, until: state.t + scythe.swingMs, range: reach, half: scythe.angle / 2 })
  }
  applyBatches(state, hits)
}

// Цепная молния: ≤chainHops прыжков к ближайшему незадействованному врагу
// в chainRange, int(урон × 0.7) за прыжок, стоп когда урон < 1 (§14.1)
function chainLightning(state, hits, w, from) {
  const p = state.player
  const used = new Set([from.id])
  let dmg = weaponDamage(w, p)
  let cur = from
  for (let hop = 0; hop < w.chainHops; hop++) {
    let best = null
    let bestD = Infinity
    for (const e of state.enemies) {
      if (e.hp <= 0 || used.has(e.id)) continue
      const d = dist(e, cur)
      if (d <= w.chainRange && d < bestD) { bestD = d; best = e }
    }
    if (!best) break
    dmg = Math.trunc(dmg * 0.7)
    if (dmg < 1) break
    used.add(best.id)
    pushHit(hits, w.key, best, dmg)
    state.arcs.push({ id: state.nextId++, x1: cur.x, y1: cur.y, x2: best.x, y2: best.y, until: state.t + 3 * FRAME_MS })
    cur = best
  }
}

function updateProjectiles(state) {
  const p = state.player
  const hits = new Map()   // weapon key → [{ enemy, damage }]
  for (const pr of state.projectiles) {
    const w = p.weapons[pr.weapon]
    if (!w) continue
    if (pr.kind === 'knife') {
      pr.x += pr.vx
      pr.y += pr.vy
      pr.traveled += w.speed
      const reach = 7 * pr.sizeMult + ENEMY_RADIUS
      for (const e of state.enemies) {
        if (pr.hit.has(e.id) || e.hp <= 0) continue
        if (dist(e, pr) <= reach) {
          pr.hit.add(e.id)
          pushHit(hits, pr.weapon, e, weaponDamage(w, p))
        }
      }
      if (pr.traveled >= pr.maxDist) pr.dead = true
    } else if (pr.kind === 'bullet') {
      const target = state.enemies.find((e) => e.id === pr.targetId && e.hp > 0)
      if (!target) { pr.dead = true; continue }
      moveToward(pr, target.x, target.y, pr.speed)
      if (dist(pr, target) < Math.max(pr.radius, target.size / 2)) {
        pr.dead = true
        pushHit(hits, pr.weapon, target, weaponDamage(w, p))
      }
    } else if (pr.kind === 'ball') {
      pr.x += pr.vx
      pr.y += pr.vy
      pr.traveled += pr.speed
      for (const e of state.enemies) {
        if (e.hp <= 0) continue
        if (dist(pr, e) < Math.max(pr.radius, e.size / 2)) {
          pr.dead = true
          pushHit(hits, pr.weapon, e, weaponDamage(w, p))
          chainLightning(state, hits, w, e)
          break
        }
      }
      if (pr.traveled >= pr.maxDist) pr.dead = true
    } else if (pr.kind === 'axe') {
      if (pr.phase === 'out') {
        pr.x += pr.vx
        pr.y += pr.vy
        pr.traveled += pr.speed
        for (const e of state.enemies) {
          if (pr.hit.has(e.id) || e.hp <= 0) continue
          if (dist(e, pr) <= pr.radius + ENEMY_RADIUS) {
            pr.hit.add(e.id)
            pushHit(hits, pr.weapon, e, weaponDamage(w, p))
          }
        }
        if (pr.traveled >= pr.maxDist) {
          pr.phase = 'back'
          pr.hit.clear()   // на обратном пути враги получают урон второй раз
        }
      } else {
        moveToward(pr, p.x, p.y, pr.speed)
        for (const e of state.enemies) {
          if (pr.hit.has(e.id) || e.hp <= 0) continue
          if (dist(e, pr) <= pr.radius + ENEMY_RADIUS) {
            pr.hit.add(e.id)
            pushHit(hits, pr.weapon, e, weaponDamage(w, p))
          }
        }
        if (dist(pr, p) <= 20) pr.dead = true
      }
      pr.spin += 0.35
    }
  }
  state.projectiles = state.projectiles.filter((pr) => !pr.dead)
  applyBatches(state, hits)
}

function pushHit(hits, weapon, enemy, damage) {
  if (!hits.has(weapon)) hits.set(weapon, [])
  hits.get(weapon).push({ enemy, damage })
}

function dist(a, b) {
  return Math.hypot(a.x - b.x, a.y - b.y)
}

function updateEnemies(state) {
  const p = state.player
  const despawn = []
  for (const e of state.enemies) {
    if (e.hp <= 0) { despawn.push(e); continue }
    const d = dist(e, p)
    // Элита стоит, пока игрок не подойдёт; тогда поднимается вся свита
    if (!e.aggro) {
      if (e.elite && d <= ELITE.aggroDist) {
        e.aggro = true
        for (const minion of state.enemies) {
          if (minion.leaderId === e.id) minion.aggro = true
        }
      } else {
        if (d > (e.elite ? SPAWN.eliteDespawnDist : SPAWN.despawnDist)) despawn.push(e)
        continue
      }
    }
    if (d > (e.elite ? SPAWN.eliteDespawnDist : SPAWN.despawnDist)) { despawn.push(e); continue }
    moveToward(e, p.x, p.y, e.speed)
    // Контактная атака: пер-враговый откат 1000 мс
    if (d <= ENEMY_RADIUS + p.radius && state.t - e.atkAt > 1000) {
      e.atkAt = state.t
      p.hp -= e.dmg
      if (p.hp <= 0) {
        p.hp = 0
        state.over = true
        return
      }
    }
    // Стрелок: на подходе, раз в 1500 мс — снаряд в текущую позицию игрока
    if (e.ranged && d <= RANGED.range && state.t - e.shootAt > RANGED.cooldownMs) {
      e.shootAt = state.t
      const dx = p.x - e.x
      const dy = p.y - e.y
      const len = Math.hypot(dx, dy) || 1
      state.eProjectiles.push({
        id: state.nextId++, x: e.x, y: e.y,
        vx: (dx / len) * RANGED.speed, vy: (dy / len) * RANGED.speed,
        traveled: 0, bornAt: state.t, dmg: e.dmg,
      })
    }
  }
  if (despawn.length) {
    const dead = new Set(despawn)
    state.enemies = state.enemies.filter((e) => !dead.has(e))
  }
}

function feedPush(state, entry) {
  state.feed.push({ ...entry, until: state.t + FEED_MS })
  if (state.feed.length > FEED_ROWS) state.feed.splice(0, state.feed.length - FEED_ROWS)
}

// Золото над головой игрока: подборы стакаются в одну жёлтую строку «+N»
// на 2000 мс, строка пересоздаётся над игроком (systems/particle_system.py)
function pushGoldPop(state, value) {
  const p = state.player
  const prev = state.pops.find((f) => f.kind === 'gold')
  if (prev) prev.until = state.t   // старую строку убираем в этой же кадре
  const amount = (prev?.amount || 0) + value
  state.pops.push({
    id: state.nextId++, kind: 'gold', amount, color: [255, 215, 0],
    x: p.x, y: p.y - 26, text: `+${amount}`, until: state.t + GOLD_POP_MS,
  })
}

function updatePickups(state) {
  const p = state.player
  for (const orb of state.orbs) {
    if (dist(orb, p) < p.magnet) moveToward(orb, p.x, p.y, MAGNET_SPEED)
    if (Math.abs(orb.x - p.x) < OVERLAP_PLAYER_ORB.x && Math.abs(orb.y - p.y) < OVERLAP_PLAYER_ORB.y) {
      orb.dead = true
      gainXp(state, orb.value)
    }
  }
  state.orbs = state.orbs.filter((o) => !o.dead)
  for (const coin of state.coinsArr) {
    if (Math.abs(coin.x - p.x) < OVERLAP_PLAYER_COIN.x && Math.abs(coin.y - p.y) < OVERLAP_PLAYER_COIN.y) {
      coin.dead = true
      pushGoldPop(state, Math.round(coin.value * (1 + p.coinMult)))
      state.coinsCollected += Math.round(coin.value * (1 + p.coinMult))
    }
  }
  state.coinsArr = state.coinsArr.filter((c) => !c.dead)
  // Зелье: магнит тянет, подбор лечит 10 HP и всплывает «+10» (spec §12)
  for (const potion of state.potions) {
    if (dist(potion, p) < p.magnet) moveToward(potion, p.x, p.y, MAGNET_SPEED)
    if (Math.abs(potion.x - p.x) < OVERLAP_PLAYER_POTION.x && Math.abs(potion.y - p.y) < OVERLAP_PLAYER_POTION.y) {
      potion.dead = true
      p.hp = Math.min(p.maxHp, p.hp + POTION.heal)
      state.pops.push({ id: potion.id, x: p.x, y: p.y, text: `+${POTION.heal}`, until: state.t + POTION.popMs })
    }
  }
  state.potions = state.potions.filter((o) => !o.dead)
  // Самоцветы: магнит, подбор копится до конца забега и попадает в ленту (§15.3)
  for (const gem of state.gemsArr) {
    if (dist(gem, p) < p.magnet) moveToward(gem, p.x, p.y, MAGNET_SPEED)
    if (Math.abs(gem.x - p.x) < OVERLAP_PLAYER_GEM.x && Math.abs(gem.y - p.y) < OVERLAP_PLAYER_GEM.y) {
      gem.dead = true
      state.gemsCollected[gem.gemId] = (state.gemsCollected[gem.gemId] || 0) + 1
      feedPush(state, { kind: 'gem', id: gem.id, gemId: gem.gemId, text: GEM_NAMES[gem.gemId], color: GEM_COLORS[gem.gemId] })
    }
  }
  state.gemsArr = state.gemsArr.filter((g) => !g.dead)
  // Тряпки: то же, плюс плавающий текст цвета материала (§15.6, §15.10)
  for (const mat of state.materialsArr) {
    if (dist(mat, p) < p.magnet) moveToward(mat, p.x, p.y, MAGNET_SPEED)
    if (Math.abs(mat.x - p.x) < OVERLAP_PLAYER_MAT.x && Math.abs(mat.y - p.y) < OVERLAP_PLAYER_MAT.y) {
      mat.dead = true
      state.materialsCollected[mat.matId] = (state.materialsCollected[mat.matId] || 0) + mat.count
      feedPush(state, { kind: 'mat', id: mat.id, matId: mat.matId, text: MATERIALS[mat.matId].name, color: MATERIALS[mat.matId].color })
      state.pops.push({ id: mat.id, x: p.x, y: p.y - 40, text: `+${mat.count}`, color: MATERIALS[mat.matId].color, until: state.t + POP_MS })
    }
  }
  state.materialsArr = state.materialsArr.filter((m) => !m.dead)
  // Предметы: магнит тянет, подбор — в забег-инвентарь и лут-ленту (§15.9)
  for (const drop of state.itemsArr) {
    if (dist(drop, p) < p.magnet) moveToward(drop, p.x, p.y, MAGNET_SPEED)
    if (Math.abs(drop.x - p.x) < OVERLAP_PLAYER_ITEM.x && Math.abs(drop.y - p.y) < OVERLAP_PLAYER_ITEM.y) {
      drop.dead = true
      const rarity = ITEM_RARITIES[drop.item.rarity]
      state.itemsCollected.push(drop.item)
      feedPush(state, { kind: 'item', id: drop.id, text: `${itemDisplayName(drop.item)} [${rarity.name}]`, color: rarity.color })
    }
  }
  state.itemsArr = state.itemsArr.filter((m) => !m.dead)
  state.pops = state.pops.filter((f) => f.until > state.t)
  state.feed = state.feed.filter((f) => f.until > state.t)
}

export function chooseUpgrade(state, key) {
  if (!state.pending) return
  applyUpgrade(state.player, key)
  for (const w of Object.values(state.player.weapons)) if (w.lastAt === undefined) w.lastAt = -Infinity
  state.pending = null
}

export function stepRun(state, frames = 1) {
  for (let i = 0; i < frames; i++) {
    if (state.paused || state.over || state.pending) return
    state.t += FRAME_MS
    const p = state.player

    // Движение игрока: диагональ нормализована (entities/player.py:132-134)
    const len = Math.hypot(state.dir.x, state.dir.y)
    if (len > 0) {
      p.x += (state.dir.x / len) * p.speed
      p.y += (state.dir.y / len) * p.speed
    }

    // Регенерация: hp_regen HP каждые 5000 мс
    if (p.hpRegen > 0 && state.t >= state.regenAt) {
      state.regenAt += 5000
      p.hp = Math.min(p.maxHp, p.hp + p.hpRegen)
    }

    while (state.t >= state.spawnAt) {
      state.spawnAt += SPAWN.intervalMs
      spawnRegular(state)
    }
    if (state.t >= state.eliteAt) {
      state.eliteAt += ELITE.intervalMs
      spawnElite(state)
    }

    updateEnemies(state)
    if (state.over) return
    updateStatusTicks(state)
    for (const w of Object.values(p.weapons)) {
      if (!AREA_WEAPONS.has(w.key)) fireWeapon(state, w.key, w)
    }
    updateAreaWeapons(state)
    updateProjectiles(state)
    state.swings = state.swings.filter((s) => s.until > state.t)
    state.arcs = state.arcs.filter((a) => a.until > state.t)

    for (const pr of state.eProjectiles) {
      pr.x += pr.vx
      pr.y += pr.vy
      pr.traveled += RANGED.speed
      if (Math.hypot(pr.x - p.x, pr.y - p.y) <= RANGED.radius + p.radius) {
        pr.dead = true
        p.hp -= pr.dmg
        if (p.hp <= 0) { p.hp = 0; state.over = true; return }
      }
      if (pr.traveled > RANGED.maxDist || state.t - pr.bornAt > RANGED.lifeMs) pr.dead = true
    }
    state.eProjectiles = state.eProjectiles.filter((pr) => !pr.dead)

    updatePickups(state)
    checkLevelUp(state)
  }
}
