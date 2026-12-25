// Чистая логика «Выживача» — порт чисел из vs_clone (docs/design/vs_core_spec.md).
// Без Phaser и DOM: тестируется в Node, рендер — scene.js.
// Скорости источника покадровые (px/frame при 60 FPS); один шаг шага = 1 кадр.

export const FRAME_MS = 1000 / 60

export const PLAYER_BASE = {
  maxHp: 100, speed: 2, radius: 19, spriteW: 40, spriteH: 50,
  baseDamage: 2.5, critChance: 0, critDamage: 1.5, magnet: 50,
  hpRegen: 0, vampire: 0, critVampire: 0, coinMult: 0, expBoost: 1, damageMultiplier: 1,
  sizeMult: 1, cooldownMult: 1, bonusProjectiles: 0,
  xpStart: 50, xpMultiplier: 1.15, xpHealPercent: 0.25,
}

export const ENEMY_RADIUS = 10

// type_key → спрайт-размер в игре, статы и вес спавна (settings/enemies.py:35-158);
// minTier — сложность, с которой тип появляется в спавнах
export const ENEMY_TYPES = {
  slime:            { w: 25, h: 25, hp: 60,  dmg: 8,  xp: 2,  speed: 0.5,  weight: 50, minTier: 1 },
  big_slime:        { w: 40, h: 40, hp: 120, dmg: 12, xp: 15, speed: 0.4,  weight: 15, minTier: 1 },
  bat:              { w: 20, h: 20, hp: 50,  dmg: 6,  xp: 5,  speed: 0.8,  weight: 35, minTier: 1 },
  caster:           { w: 20, h: 20, hp: 50,  dmg: 6,  xp: 8,  speed: 0.8,  weight: 10, ranged: true, minTier: 2 },
  zombie:           { w: 26, h: 26, hp: 90,  dmg: 10, xp: 3,  speed: 0.3,  weight: 40, minTier: 2 },
  skeleton:         { w: 22, h: 22, hp: 45,  dmg: 9,  xp: 4,  speed: 0.6,  weight: 35, minTier: 2 },
  skeleton_archer:  { w: 22, h: 22, hp: 55,  dmg: 8,  xp: 8,  speed: 0.7,  weight: 8,  ranged: true, minTier: 2 },
  skeleton_knight:  { w: 28, h: 28, hp: 160, dmg: 16, xp: 12, speed: 0.45, weight: 10, minTier: 3 },
  ghost:            { w: 20, h: 20, hp: 35,  dmg: 7,  xp: 6,  speed: 1.1,  weight: 20, minTier: 1 },
  mimic_chest:      { w: 30, h: 30, hp: 220, dmg: 20, xp: 40, speed: 0.35, weight: 2, minTier: 3 },
}

// Кольцо спавна и лимиты, общие для всех сложностей
export const SPAWN = { minDist: 460, maxDist: 700, capPerLevel: 5, despawnDist: 1000, eliteDespawnDist: 2000 }
export const MINUTE_MS = 60000
export const PER_MINUTE = { xp: 20, speed: 0.05 }

// Сложности забега (settings/enemies.py DIFFICULTY_TIERS): ручки баланса
// под ступень экипировки. 1 Лёгкая - голый герой до фулла белых предметов,
// 2 Средняя - синие/начало фиолетовых, 3 Сложная - фиолетовые/начало
// оранжевых, 4 Кошмар - оранжевые (эндгейм). Стартовый тир фиксирован на
// весь забег, внутри забега мобы крепнут по минутам; rewardMult — множитель
// золота и тряпок при банкинге в мету (settings/items.py
// TIER_REWARD_MULTIPLIERS, main.py bank_run_results)
export const TIERS = {
  1: {
    name: 'Лёгкая', hpStart: 1, hpPerMin: 0.15, dmgStart: 1, dmgPerMin: 0.08,
    spawnMs: 550, capBase: 100, eliteEveryMs: 45000, eliteMax: 3,
    eliteWeights: [85, 14, 1], rewardMult: 1,
  },
  2: {
    name: 'Средняя', hpStart: 1.3, hpPerMin: 0.25, dmgStart: 1.15, dmgPerMin: 0.12,
    spawnMs: 480, capBase: 125, eliteEveryMs: 38000, eliteMax: 4,
    eliteWeights: [70, 25, 5], rewardMult: 1.25,
  },
  3: {
    name: 'Сложная', hpStart: 1.6, hpPerMin: 0.35, dmgStart: 1.3, dmgPerMin: 0.18,
    spawnMs: 400, capBase: 150, eliteEveryMs: 35000, eliteMax: 5,
    eliteWeights: [55, 32, 13], rewardMult: 1.5,
  },
  4: {
    name: 'Кошмар', hpStart: 2, hpPerMin: 0.5, dmgStart: 1.5, dmgPerMin: 0.25,
    spawnMs: 320, capBase: 180, eliteEveryMs: 25000, eliteMax: 6,
    eliteWeights: [35, 40, 25], rewardMult: 2,
  },
}

export const ELITE = {
  size: 1.4,
  packMin: 2, packMax: 4, spread: 60, minionRatio: 0.5,
  aggroDist: 200, coinTierFactor: 0.25,
}
export const RARITIES = {
  rare:      { hp: 3.5, dmg: 1.8, xp: 5,  coins: [3, 5], affixCount: 1 },
  epic:      { hp: 7,   dmg: 2.3, xp: 15, coins: [8, 12], affixCount: 2 },
  legendary: { hp: 14,  dmg: 3,   xp: 40, coins: [20, 30], affixCount: 3 },
}

export const RANGED = { range: 250, cooldownMs: 1500, radius: 6, speed: 4, maxDist: 600, lifeMs: 3000 }

// ── Аффиксы элиток (§16.5, settings/enemies.py, entities/enemy_affixes.py) ──
// Огненный - взрыв при смерти; Призыватель - периодическая свита рядом;
// Быстрый - скорость растёт с потерей HP; Телепортатор - рывок к игроку;
// Мортирщик - медленный снаряд; Отражающий - возврат части урона
export const AFFIX_POOL = ['fire', 'summoner', 'swift', 'teleporter', 'mortar', 'reflect']
export const AFFIX_NAMES = {
  fire: 'Огненный', summoner: 'Призыватель', swift: 'Быстрый',
  teleporter: 'Телепортатор', mortar: 'Мортирщик', reflect: 'Отражающий',
}
export const AFFIX = {
  fire: { radius: 120, damage: 20 },
  summoner: { interval: 4000, spread: 40 },
  swift: { maxBonus: 0.8 },
  teleporter: { interval: 4000, minDist: 100, maxDist: 200 },
  mortar: { interval: 3000, speedRatio: 0.5 },
  reflect: { ratio: 0.15 },
}
export const AFFIX_COLOR = [255, 165, 0]   // ORANGE источника: взрыв и отражение

// Случайные уникальные аффиксы (random.sample): у легендарки - три разных
export function pickAffixes(rand, count) {
  const pool = AFFIX_POOL.slice()
  const picked = []
  for (let i = 0; i < count && pool.length; i++) {
    picked.push(pool.splice(Math.floor(rand() * pool.length), 1)[0])
  }
  return picked
}

export const MAGNET_SPEED = 5        // px/frame, захардкожено в LootItem источника
export const COIN_CHANCE = 0.15

// Зелье здоровья (spec §12): обычные 10%, элита всегда; подбор лечит 10 HP
export const POTION = { dropChance: 0.1, dropElite: 1, heal: 10, size: 15, popMs: 900 }

export function potionDrop(rand, elite) {
  return rand() < (elite ? POTION.dropElite : POTION.dropChance)
}

// max_level у всех трёх — 5 (settings/weapons.py); unit — слово для «+1 …»
export const WEAPONS = {
  knives: {
    name: 'Ножи', unit: 'нож', maxLevel: 5,
    level1: { damage: 3, cooldown: 600, count: 1, speed: 9, maxDist: 300 },
    levelUp(w) {
      w.damage += 2
      if (w.level % 2 === 0 && w.count < 4) w.count += 1
      w.cooldown = Math.max(300, w.cooldown - 100)
    },
  },
  magic_bullet: {
    name: 'Пуля', unit: 'пуля', maxLevel: 5,
    level1: { damage: 7, cooldown: 1000, count: 3, speed: 6, radius: 7 },
    levelUp(w) {
      w.count += 1
      w.damage += 2
      w.cooldown -= 30
    },
  },
  // кольцевой сектор ближнего боя (axe_weapon.py): inner — мёртвая зона
  // (рукоятка), в ней урона нет; angle — полный угол
  axe: {
    name: 'Топор', unit: 'топор', maxLevel: 5,
    level1: { damage: 5, cooldown: 1800, range: 80, inner: 35, angle: 90, swingMs: 350 },
    levelUp(w) {
      w.damage += 3
      w.range += 25
      w.cooldown = Math.max(1200, w.cooldown - 100)
    },
  },
  // §14.1: кольцо пламени тикает партией урона, радиус — единственная геометрия
  ring_of_fire: {
    name: 'Кольцо пламени', unit: 'кольцо', maxLevel: 5,
    level1: { damage: 2, cooldown: 800, radius: 50 },
    levelUp(w) {
      w.damage += 2
      w.radius += 8
    },
  },
  // §14.1: залп лучей крутится sweepMs мс, ворота урона gateMs на врага
  laser_beam: {
    name: 'Лазер', unit: 'луч', maxLevel: 10,
    level1: { damage: 3, cooldown: 2200, count: 1, length: 75, width: 6, sweepMs: 3000, gateMs: 500 },
    levelUp(w) {
      w.damage += 1
      w.length += 1
      if (w.level % 3 === 0) w.width += 1
      w.cooldown = Math.max(1800, w.cooldown - 30)
    },
  },
  // §14.1: шар летит по прямой в случайную сторону, не гаснет об врагов
  // и пульсирует: урон всем врагам рядом каждые pulseMs
  lightning_ball: {
    name: 'Шар молний', unit: 'шар', maxLevel: 5,
    level1: { damage: 2, cooldown: 800, count: 1, maxCount: 1, speed: 3, radius: 10, pulseMs: 500, pulseRadius: 60 },
    levelUp(w) {
      w.damage += 1
      if (w.level % 2 === 0) w.pulseRadius += 10
      w.cooldown = Math.max(700, w.cooldown - 50)
    },
  },
  // §14.1: конус ближнего боя, angle — полный угол (30° в каждую сторону)
  scythe: {
    name: 'Коса', unit: 'коса', maxLevel: 6,
    level1: { damage: 6, cooldown: 1200, range: 80, angle: 60, swingMs: 300 },
    levelUp(w) {
      w.damage += 1
      w.range += 10
      if (w.level % 2 === 0) w.angle = Math.min(360, w.angle + 20)
      w.cooldown = Math.max(700, w.cooldown - 30)
    },
  },
  // §14.1: шипы крутятся по орбите вокруг игрока, контактный урон
  // с пер-враговыми воротами hitInterval; боезапас добавляет шипы
  spike_ring: {
    name: 'Шипы', unit: 'шип', maxLevel: 5,
    level1: { damage: 4, cooldown: 800, count: 2, orbit: 60, spikeRadius: 7, rotationMs: 2500, hitInterval: 800 },
    levelUp(w) {
      w.damage += 2
      w.count += 1
      if (w.level % 2 === 0) w.orbit += 5
    },
  },
  // §14.1: поле замедления вокруг игрока, внутри — микро-зоны урона
  frost_aura: {
    name: 'Позёмка', unit: 'зона', maxLevel: 5,
    level1: { damage: 3, cooldown: 800, slowRadius: 90, slowFactor: 0.6, slowMs: 1000, zoneRadius: 24, zoneLifetimeMs: 2000, spawnMs: 1200, maxZones: 2, enemyTargetChance: 0.5 },
    levelUp(w) {
      w.damage += 1
      w.slowRadius += 10
      if (w.level % 2 === 0) w.maxZones += 1
    },
  },
  // §14.2: мгновенный пробивающий луч в ближайшего врага, урон всем
  // на линии; второй луч — на последнем уровне
  railgun: {
    name: 'Рельсотрон', unit: 'луч', maxLevel: 5,
    level1: { damage: 12, cooldown: 2500, count: 1, length: 600, width: 6, beamMs: 200 },
    levelUp(w) {
      w.damage += 4
      if (w.level % 3 === 0) w.width += 1
    },
  },
}

// Запас запроса к пространственной сетке источника (settings/enemies.py:228):
// влияет только на триггер замаха косы, не на попадание
export const ENEMY_HALF_SIZE_MARGIN = 24

// Поля, растущие при прокачке, в порядке подписи на карте
const DELTA_PARTS = [
  ['damage', (d) => `+${d} урона`],
  ['count', (d, spec) => `+${d} ${spec.unit}`],
  ['maxDist', (d) => `+${d} пкс`],
  ['radius', (d) => `+${d} радиуса`],
  ['slowRadius', (d) => `+${d} радиуса`],
  ['orbit', (d) => `+${d} орбиты`],
  ['maxZones', (d) => `+${d} зоны`],
  ['length', (d) => `+${d} длины`],
  ['width', (d) => `+${d} ширины`],
  ['range', (d) => `+${d} пкс`],
  ['pulseRadius', (d) => `+${d} радиуса`],
  ['angle', (d) => `+${d}°`],
]

// Эффект следующего уровня оружия: у некупленного — базовые статы,
// у купленного — диф протянутого levelUp («+2 урона · +1 нож · −100 мс»)
export function weaponDelta(key, ownedLevel) {
  const spec = WEAPONS[key]
  if (!spec) return ''
  if (!ownedLevel) return `урон ${spec.level1.damage} · откат ${spec.level1.cooldown} мс`
  const w = { level: 1, ...spec.level1 }
  // как в applyUpgrade: сначала level += 1, затем levelUp
  for (let i = 1; i < ownedLevel; i++) { w.level += 1; spec.levelUp(w) }
  const before = { ...w }
  w.level += 1
  spec.levelUp(w)
  const parts = []
  for (const [field, fmt] of DELTA_PARTS) {
    if (w[field] > before[field]) parts.push(fmt(w[field] - before[field], spec))
  }
  if (w.cooldown < before.cooldown) parts.push(`−${before.cooldown - w.cooldown} мс`)
  return parts.join(' · ')
}

// Расстояние от точки до отрезка луча (laser_beam_weapon.py:220-245)
export function pointSegmentDist(px, py, angle, length, x, y) {
  const dx = Math.cos(angle)
  const dy = Math.sin(angle)
  const t = Math.max(0, Math.min(length, (x - px) * dx + (y - py) * dy))
  return Math.hypot(x - (px + dx * t), y - (py + dy * t))
}

// Разница углов в градусах, 0..180 (scythe.py:144-163)
export function angleDiffDeg(a, b) {
  let d = Math.abs(a - b) % 360
  if (d > 180) d = 360 - d
  return d
}

export const MAX_WEAPONS = 6
export const MAX_PASSIVES = 6

// 7 оружий + 12 пассивок, равномерный рандом (upgrades/upgrade_manager.py);
// delta — подпись эффекта следующего уровня на карте
export const UPGRADES = [
  { key: 'knives', kind: 'weapon' },
  { key: 'magic_bullet', kind: 'weapon' },
  { key: 'axe', kind: 'weapon' },
  { key: 'ring_of_fire', kind: 'weapon' },
  { key: 'laser_beam', kind: 'weapon' },
  { key: 'lightning_ball', kind: 'weapon' },
  { key: 'scythe', kind: 'weapon' },
  { key: 'spike_ring', kind: 'weapon' },
  { key: 'frost_aura', kind: 'weapon' },
  { key: 'railgun', kind: 'weapon' },
  { key: 'damage', kind: 'passive', name: 'Урон', max: 5, delta: '+1 урона', apply: (p) => { p.baseDamage += 1 } },
  { key: 'health', kind: 'passive', name: 'Здоровье', max: 5, delta: '+20 HP', apply: (p) => { p.maxHp += 20; p.hp = p.maxHp } },
  { key: 'magnet', kind: 'passive', name: 'Магнит', max: 5, delta: '+50 радиуса', apply: (p) => { p.magnet += 50 } },
  { key: 'exp_boost', kind: 'passive', name: 'Опыт', max: 5, delta: '+1.0 опыта', apply: (p) => { p.expBoost += 1 } },
  { key: 'hp_regen', kind: 'passive', name: 'Регенерация', max: 5, delta: '+1 HP/5с', apply: (p) => { p.hpRegen += 1 } },
  { key: 'speed', kind: 'passive', name: 'Скорость', max: 5, delta: '×1.2 скорости', apply: (p) => { p.speed *= 1.2 } },
  { key: 'crit_chance', kind: 'passive', name: 'Крит. шанс', max: 5, delta: '+5% крита', apply: (p) => { p.critChance += 0.05 } },
  { key: 'crit_damage', kind: 'passive', name: 'Крит. урон', max: 5, delta: '+10% крит. урона', apply: (p) => { p.critDamage += 0.1 } },
  { key: 'vampire', kind: 'passive', name: 'Вампиризм', max: 5, delta: '+1 HP за удар', apply: (p) => { p.vampire += 1 } },
  { key: 'size', kind: 'passive', name: 'Размер', max: 5, delta: '×1.15 размера', apply: (p) => { p.sizeMult *= 1.15 } },
  { key: 'fire_rate', kind: 'passive', name: 'Темп', max: 5, delta: '−3% отката', apply: (p) => { p.cooldownMult -= 0.03 } },
  { key: 'ammo', kind: 'passive', name: 'Боезапас', max: 2, delta: '+1 снаряда', apply: (p) => { p.bonusProjectiles += 1 } },
]

export const UPGRADE_BY_KEY = Object.fromEntries(UPGRADES.map((u) => [u.key, u]))

// ── Статусы (§15.2, effect_manager.py) ─────────────────────────────────────
export const STATUS_SPEC = {
  BLEED: { tickInterval: 2000, duration: 14000, maxStacks: 3 },
  POISON: { tickInterval: 1000, duration: 10000, maxStacks: 5 },
  BURN: { tickInterval: 500, duration: 8000, maxStacks: 4 },
  // замедление: урона нет, гасит скорость передвижения (effect_manager.py)
  SLOW: { tickInterval: 1000, duration: 1000, maxStacks: 1, slowFactor: 0.6 },
}
export const STATUS_COLORS = {
  BLEED: [140, 20, 30], POISON: [180, 255, 0], BURN: [255, 120, 0],
  SLOW: [100, 200, 255],
}

export function createStatus(type, damagePerTick, now = 0) {
  const spec = STATUS_SPEC[type]
  return {
    type, damagePerTick, maxDamagePerTick: damagePerTick * spec.maxStacks,
    tickInterval: spec.tickInterval, duration: spec.duration,
    stacks: 1, lastTick: now, start: now,
  }
}

// Стакк: stacks+1, damage = min(текущий × новый стакк, max); на потолке — только
// длительность; урон входящего эффекта игнорируется (enemy.py:169-191)
export function applyStatus(enemy, effect, now = 0) {
  const cur = enemy.effects?.[effect.type]
  if (!cur) {
    enemy.effects = enemy.effects || {}
    enemy.effects[effect.type] = { ...effect, start: now, lastTick: now }
    return
  }
  if (cur.stacks < STATUS_SPEC[effect.type].maxStacks) {
    cur.stacks += 1
    cur.damagePerTick = Math.min(cur.damagePerTick * cur.stacks, cur.maxDamagePerTick)
  }
  cur.duration = effect.duration
}

// ── Элементы (§15.1, elements/*.py) ────────────────────────────────────────
// effect — тип статуса; dot/heal — от урона оружия (get_damage) и уровня камня.
// Вода/ветер — площадные мгновенные эффекты: splash — урон соседям вокруг цели
// (сама цель удар уже получила), whirl — отброс от игрока и урон всем вокруг
// точки попадания (settings/elements.py, collision_system.py)
export const ELEMENTS = {
  fire:  { name: 'Огонь', effect: 'BURN', chance: (L) => Math.min(0.5, 0.1 * L), dot: (d, L) => Math.max(1, Math.trunc(d * 0.1 * L)) },
  toxic: { name: 'Яд', effect: 'POISON', chance: (L) => Math.min(1, 0.15 * L), dot: (d, L) => Math.max(1, Math.trunc(d * 0.2 * L)) },
  blood: {
    name: 'Кровь', effect: 'BLEED', chance: (L) => Math.min(1, 0.15 * L),
    dot: (d, L) => Math.max(1, Math.trunc(d * 0.25 * L)),
    heal: (d, L) => Math.max(1, Math.trunc(d * 0.05 * L)),
  },
  water: {
    name: 'Вода', chance: (L) => Math.min(1, 0.1 * L),
    splash: (d) => Math.max(1, Math.trunc(d * 0.5)),
    splashRadius: 50,
  },
  // Ветер — пассивный стат: +3% к шансу и урону крита за уровень (5 ур. — 15%)
  wind: {
    name: 'Ветер', critStep: 0.03,
  },
}
export const GEM_IDS = ['blood', 'fire', 'toxic', 'water', 'wind']   // sorted(GEM_IDS) источника

// Цвет камня в лут-ленте — цвет его элемента (entities/loot/gem_drop.py)
export const GEM_COLORS = {
  fire: [255, 120, 0], toxic: [180, 255, 0], blood: [140, 20, 30],
  water: [100, 200, 255], wind: [255, 255, 255],
}

// Крит заметно ярче обычного урона: «30!» крупным кремово-золотым (§15.10)
export const CRIT_COLOR = [255, 235, 130]
export const DAMAGE_COLOR = [255, 0, 0]
export const CRIT_SPREAD = 15
export const DAMAGE_SPREAD = 25

// Самоцветы падают только на Кошмаре (тир 4): фиксированные шансы
// с эпик/легендарной элиты (settings/elements.py GEM_DROP_CHANCES)
export const GEM_NIGHTMARE_TIER = 4
export const GEM_DROP_CHANCES = { epic: 0.05, legendary: 0.1 }

export function rollGemDrop(rand, rarity) {
  const chance = GEM_DROP_CHANCES[rarity]
  if (!chance || rand() >= chance) return null
  return { gemId: GEM_IDS[Math.floor(rand() * GEM_IDS.length)] }
}

// Тряпки с элит: шанс 0.7, 1–2 штуки, качество по редкости (§15.6)
export const ELITE_SCRAPS = { chance: 0.7 }
export const RARITY_MATERIALS = { rare: 'scraps_rare', epic: 'scraps_epic', legendary: 'scraps_legendary' }

export function rollScraps(rand, rarity) {
  if (rand() >= ELITE_SCRAPS.chance) return null
  return { matId: RARITY_MATERIALS[rarity], count: randInt(rand, 1, 2) }
}

// Фиксированные направления ножей (knife_weapon.py KNIFE_DIRECTIONS):
// нож с номером N всегда летит в N-е направление - восток первым,
// новые ножи не смещают старые. Экранная ось Y вниз: север = -π/2
export const KNIFE_ANGLES = [
  0, Math.PI, -Math.PI / 2, Math.PI / 2,                // В, З, С, Ю
  -Math.PI / 4, 3 * Math.PI / 4,                        // СВ, ЮЗ
  -3 * Math.PI / 4, Math.PI / 4,                        // СЗ, ЮВ
  -Math.PI / 8, 7 * Math.PI / 8,                        // В-СВ, З-ЮЗ
  -5 * Math.PI / 8, 3 * Math.PI / 8,                    // С-СЗ, Ю-ЮВ
]

// ── Предметы экипировки (settings/items.py): редкости, пулы аффиксов,
// диапазоны роллов и константы дропа ────────────────────────────────────────
export const ITEM_RARITIES = {
  white: { name: 'Белый', color: [230, 230, 230], affixCount: 1 },
  blue: { name: 'Синий', color: [60, 140, 255], affixCount: 2 },
  purple: { name: 'Фиолетовый', color: [170, 0, 255], affixCount: 3 },
  orange: { name: 'Оранжевый', color: [255, 165, 0], affixCount: 4 },
}

// Диапазоны в основном пересекающиеся: удачливый белый ≈ неудачливый синий
// Пулы: атака - в оружейных слотах, живучесть/мобильность - в броневых
export const AFFIX_POOLS = {
  weapon: ['base_damage', 'crit_chance', 'crit_damage', 'attack_size'],
  gloves: ['base_damage', 'crit_chance', 'crit_damage'],
  bracers: ['crit_chance', 'crit_damage', 'attack_size', 'vampire'],
  helmet: ['cooldown', 'max_health', 'crit_chance', 'hp_regen'],
  shoulders: ['attack_size', 'max_health', 'cooldown'],
  body: ['max_health', 'hp_regen', 'exp_gain'],
  legs: ['max_health', 'speed', 'hp_regen'],
  boots: ['max_health', 'speed', 'magnet', 'coin_luck'],
}
export const ITEM_SLOT_IDS = Object.keys(AFFIX_POOLS).sort()

// Полное имя и короткое для строк аффиксов
export const AFFIX_STAT_NAMES = {
  base_damage: { name: 'Базовый урон', short: 'урон' },
  max_health: { name: 'Макс. HP', short: 'HP' },
  crit_chance: { name: 'Крит шанс', short: 'К.Ш' },
  crit_damage: { name: 'Крит урон', short: 'К.У' },
  attack_size: { name: 'Размер атак', short: 'размер' },
  speed: { name: 'Скорость', short: 'скорость' },
  cooldown: { name: 'Откат оружия', short: 'откат' },
  hp_regen: { name: 'Регенерация HP', short: 'реген' },
  vampire: { name: 'Вампиризм', short: 'вампир' },
  magnet: { name: 'Радиус магнита', short: 'магнит' },
  exp_gain: { name: 'Бонус опыта', short: 'опыт' },
  coin_luck: { name: 'Шанс монет', short: 'монеты' },
}

// Порядок статов для отображения: урон и криты впереди,
// живучесть/мобильность и утилитарные - после
export const STAT_ORDER = [
  'base_damage',
  'crit_chance',
  'crit_damage',
  'vampire',
  'max_health',
  'attack_size',
  'speed',
  'cooldown',
  'hp_regen',
  'magnet',
  'exp_gain',
  'coin_luck',
]

// Проценты — доли (0.01 = 1%), урон/HP — очки.
// Криты сведены к цели: средний оранжевый сет ≈ 48% КШ / 96% КУ (1:2)
export const AFFIX_RANGES = {
  base_damage: { white: [1, 3], blue: [2, 5], purple: [3, 7], orange: [6, 9] },
  max_health: { white: [5, 10], blue: [8, 15], purple: [12, 25], orange: [20, 35] },
  crit_chance: { white: [0.02, 0.03], blue: [0.04, 0.06], purple: [0.06, 0.09], orange: [0.1, 0.14] },
  crit_damage: { white: [0.05, 0.1], blue: [0.1, 0.15], purple: [0.15, 0.2], orange: [0.24, 0.4] },
  attack_size: { white: [0.02, 0.04], blue: [0.04, 0.06], purple: [0.06, 0.09], orange: [0.09, 0.12] },
  cooldown: { white: [0.02, 0.04], blue: [0.04, 0.06], purple: [0.06, 0.09], orange: [0.09, 0.12] },
  speed: { white: [0.05, 0.1], blue: [0.1, 0.15], purple: [0.15, 0.2], orange: [0.2, 0.3] },
  hp_regen: { white: [1, 1], blue: [1, 2], purple: [2, 3], orange: [2, 4] },
  vampire: { white: [1, 1], blue: [1, 2], purple: [1, 2], orange: [2, 2] },
  magnet: { white: [3, 5], blue: [5, 10], purple: [8, 15], orange: [12, 20] },
  exp_gain: { white: [0.02, 0.04], blue: [0.04, 0.06], purple: [0.06, 0.09], orange: [0.09, 0.12] },
  coin_luck: { white: [0.02, 0.04], blue: [0.04, 0.06], purple: [0.06, 0.09], orange: [0.09, 0.12] },
}

// Дроп по тирам сложности: обычные мобы, элиты — по своей редкости
// (loot_system.py). Выше сложность - чаще предметы и богаче редкости
export const EQUIPMENT_DROP_CHANCE_BY_TIER = [0.02, 0.03, 0.04, 0.05]
export const NORMAL_ITEM_RARITY_WEIGHTS_BY_TIER = [
  { white: 90, blue: 10 },
  { white: 65, blue: 33, purple: 2 },
  { white: 40, blue: 35, purple: 10, orange: 2 },
  { white: 15, blue: 30, purple: 18, orange: 8 },
]
export const ELITE_ITEM_DROPS_BY_TIER = [
  {
    rare: { chance: 0.15, weights: { blue: 100 } },
    epic: { chance: 0.35, weights: { purple: 100 } },
    legendary: { chance: 0.6, weights: { purple: 85, orange: 15 } },
  },
  {
    rare: { chance: 0.15, weights: { blue: 100 } },
    epic: { chance: 0.35, weights: { purple: 85, orange: 15 } },
    legendary: { chance: 0.6, weights: { orange: 45, purple: 55 } },
  },
  {
    rare: { chance: 0.15, weights: { blue: 85, purple: 15 } },
    epic: { chance: 0.35, weights: { purple: 85, orange: 15 } },
    legendary: { chance: 0.6, weights: { orange: 45, purple: 55 } },
  },
  {
    rare: { chance: 0.15, weights: { blue: 50, purple: 50 } },
    epic: { chance: 0.35, weights: { purple: 70, orange: 30 } },
    legendary: { chance: 0.6, weights: { orange: 60, purple: 40 } },
  },
]

// Разбор и реролл: тряпки того же цвета, что редкость предмета
export const SALVAGE_REWARDS = {
  white: { matId: 'scraps_common', count: 1 },
  blue: { matId: 'scraps_rare', count: 2 },
  purple: { matId: 'scraps_epic', count: 2 },
  orange: { matId: 'scraps_legendary', count: 2 },
}
export const REROLL_COST = {
  white: { matId: 'scraps_common', count: 2 },
  blue: { matId: 'scraps_rare', count: 3 },
  purple: { matId: 'scraps_epic', count: 4 },
  orange: { matId: 'scraps_legendary', count: 5 },
}

// uid-счётчик предметов: после загрузки сейва сеется максимумом загруженных
// (meta/items.py _uid_next + seed_uid_counter), чтобы новые не пересекались
let itemUidNext = 1
export function nextItemUid() {
  return itemUidNext++
}
export function seedItemUidCounter(minNext) {
  itemUidNext = Math.max(itemUidNext, minNext)
}

// Ролл предмета: min(count, пул) уникальных статов, значения по редкости
// (meta/items.py roll_item). Очки округляются до целого, доли — до 3 знаков
export function rollItem(rand, slotId, rarity, uid = null) {
  const pool = AFFIX_POOLS[slotId]
  if (!pool) throw new Error(`Неизвестный слот предмета: ${slotId}`)
  const rarityData = ITEM_RARITIES[rarity]
  if (!rarityData) throw new Error(`Неизвестная редкость предмета: ${rarity}`)
  const picked = pool.slice()
  // Fisher–Yates вместо random.sample: берём первые min(count, длина)
  for (let i = picked.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1))
    ;[picked[i], picked[j]] = [picked[j], picked[i]]
  }
  const affixes = picked.slice(0, Math.min(rarityData.affixCount, pool.length)).map((statId) => {
    const [low, high] = AFFIX_RANGES[statId][rarity]
    const raw = low + rand() * (high - low)
    const value = low >= 1 && high >= 1 ? Math.round(raw) : Math.round(raw * 1000) / 1000
    return { statId, value }
  })
  return { uid: uid ?? nextItemUid(), slotId, rarity, affixes, enchanted: null }
}

// Ролл одного аффикса: стат из пула слота вне exclude, значение по редкости
// (meta/items.py roll_single_affix). Дубликатов статов нет: исключая статы
// уже имеющихся аффиксов предмета, новый аффикс не совпадёт ни с одним из них
export function rollSingleAffix(rand, slotId, rarity, excludeStatIds = []) {
  const pool = (AFFIX_POOLS[slotId] || []).filter(
    (statId) => !excludeStatIds.includes(statId))
  if (!pool.length) throw new Error(`В пуле слота ${slotId} нет статов вне ${excludeStatIds}`)
  const statId = pool[Math.floor(rand() * pool.length)]
  const [low, high] = AFFIX_RANGES[statId][rarity]
  const raw = low + rand() * (high - low)
  const value = low >= 1 && high >= 1 ? Math.round(raw) : Math.round(raw * 1000) / 1000
  return { statId, value }
}

// Разбор сейв-записи предмета; битые записи отбрасывает вызывающий
// (meta/items.py item_from_dict)
export function itemFromDict(data) {
  const slotId = data?.slot_id
  if (!AFFIX_POOLS[slotId]) throw new Error(`Неизвестный слот предмета: ${slotId}`)
  const rarity = data?.rarity
  if (!ITEM_RARITIES[rarity]) throw new Error(`Неизвестная редкость предмета: ${rarity}`)
  if (!Number.isFinite(data?.uid)) throw new Error('Предмет без uid')
  const affixes = (data?.affixes || []).map((a) => {
    // Стат проверяем глобально, а не по текущему пулу слота: пулы правились,
    // старые сохранённые предметы (стат вне нового пула) должны грузиться
    if (!AFFIX_STAT_NAMES[a?.stat_id]) throw new Error(`Неизвестный стат аффикса: ${a?.stat_id}`)
    if (!Number.isFinite(a?.value)) throw new Error('Аффикс без значения')
    return { statId: a.stat_id, value: a.value }
  })
  // enchanted опционален: предметы старых сейвов без реролла грузятся
  const enchanted = data?.enchanted ?? null
  if (enchanted !== null && !affixes.some((a) => a.statId === enchanted)) {
    throw new Error(`Зачарованный стат ${enchanted} не у предмета`)
  }
  return { uid: data.uid, slotId, rarity, affixes, enchanted }
}

export function itemToDict(item) {
  return {
    uid: item.uid,
    slot_id: item.slotId,
    rarity: item.rarity,
    enchanted: item.enchanted ?? null,
    affixes: item.affixes.map((a) => ({ stat_id: a.statId, value: a.value })),
  }
}

// Откуда предмету выпадать: неэлита — общий шанс сложности, элита — по
// редкости в таблице сложности (systems/loot_system.py item_roll_for).
// Неизвестная редкость — null
export function itemRollFor(enemy, tier = 1) {
  if (!enemy.elite) {
    return {
      chance: EQUIPMENT_DROP_CHANCE_BY_TIER[tier - 1],
      weights: NORMAL_ITEM_RARITY_WEIGHTS_BY_TIER[tier - 1],
    }
  }
  return ELITE_ITEM_DROPS_BY_TIER[tier - 1][enemy.rarity] ?? null
}

// Взвешенный выбор редкости: сумма весов произвольна (loot_system.py)
export function weightedRarity(rand, weights) {
  const keys = Object.keys(weights).sort()
  let roll = rand() * keys.reduce((sum, key) => sum + weights[key], 0)
  for (const key of keys) {
    roll -= weights[key]
    if (roll < 0) return key
  }
  return keys[keys.length - 1]
}

export function randInt(rand, a, b) {
  return a + Math.floor(rand() * (b - a + 1))
}

function round10(x) {
  return Math.round(x * 1e10) / 1e10
}

// Сложность задаёт старт множителей и минутный рост (settings/enemies.py
// DIFFICULTY_TIERS, enemy_manager.py:127-146). Стартовый тир фиксирован
// на весь забег
export function multipliersAt(ms, startTier = 1) {
  const tier = TIERS[startTier]
  const minutes = Math.floor(ms / MINUTE_MS)
  return {
    hp: round10(tier.hpStart + tier.hpPerMin * minutes),
    dmg: round10(tier.dmgStart + tier.dmgPerMin * minutes),
    xp: 1 + PER_MINUTE.xp * minutes,
    speed: round10(1 + PER_MINUTE.speed * minutes),
    tier: startTier,
  }
}

// Множители выбранной сложности на старте забега
export function tierMult(tier) {
  const t = TIERS[tier]
  return { hp: t.hpStart, dmg: t.dmgStart }
}

// stat = int(base × multiplier), скорость без int (enemy_manager.py:262-273)
export function spawnStats(typeKey, m) {
  const base = ENEMY_TYPES[typeKey]
  return {
    hp: Math.trunc(base.hp * m.hp),
    dmg: Math.trunc(base.dmg * m.dmg),
    xp: Math.trunc(base.xp * m.xp),
    speed: base.speed * m.speed,
  }
}

// Веса редкостей элиток выбранной сложности: чем выше, тем реже редкие
export function eliteRarityWeights(tier) {
  return [...TIERS[tier].eliteWeights]
}


export function pickRarity(rand, tier) {
  const keys = ['rare', 'epic', 'legendary']
  const weights = eliteRarityWeights(tier)
  let roll = rand() * weights.reduce((a, b) => a + b, 0)
  for (let i = 0; i < keys.length; i++) {
    roll -= weights[i]
    if (roll < 0) return keys[i]
  }
  return 'rare'
}

// weapon.damage + int(base × dmg_mult) // 2 (weapons/weapon.py:73-74)
export function weaponDamage(weapon, player) {
  return weapon.damage + Math.floor(Math.trunc(player.baseDamage * player.damageMultiplier) / 2)
}

export function xpLevelUp(player) {
  player.level += 1
  if (player.level % 5 === 0) {
    player.xpMult += 0.2
    player.damageMultiplier += 0.1
  }
  player.exp = 0
  player.needed = Math.trunc(player.needed * player.xpMult)
  player.hp = Math.min(player.maxHp, player.hp + Math.trunc(player.maxHp * PLAYER_BASE.xpHealPercent))
}

export function availableUpgrades(player) {
  const available = []
  const weaponCount = Object.keys(player.weapons).length
  for (const u of UPGRADES) {
    if (u.kind === 'weapon') {
      const w = player.weapons[u.key]
      if (!w) {
        // в пуле только купленное в магазине стартовое оружие (§15.5)
        if (weaponCount < MAX_WEAPONS && (player.owned || []).includes(u.key)) available.push(u.key)
      } else if (w.level < WEAPONS[u.key].maxLevel) {
        available.push(u.key)
      }
    } else {
      const level = player.passives[u.key] || 0
      if (level === 0) {
        if (Object.keys(player.passives).length < MAX_PASSIVES) available.push(u.key)
      } else if (level < u.max) {
        available.push(u.key)
      }
    }
  }
  return available.length ? available : ['coin_fever']
}

// 3 различные карты из доступных (upgrade_manager.py:62-75)
export function rollChoices(rand, player) {
  const pool = availableUpgrades(player)
  const choices = []
  while (choices.length < 3 && pool.length) {
    const i = Math.floor(rand() * pool.length)
    choices.push(pool.splice(i, 1)[0])
  }
  return choices
}

export function applyUpgrade(player, key) {
  const u = UPGRADE_BY_KEY[key]
  if (!u) return
  if (u.kind === 'weapon') {
    const w = player.weapons[u.key]
    if (!w) {
      player.weapons[u.key] = { key: u.key, level: 1, ...WEAPONS[u.key].level1 }
    } else {
      w.level += 1
      WEAPONS[u.key].levelUp(w)
    }
    return
  }
  u.apply(player)
  player.passives[u.key] = (player.passives[u.key] || 0) + 1
}
