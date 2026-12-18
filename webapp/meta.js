// Метапрогресс «Выживача»: дерево (§13), персонажи (§15.4), стартовое оружие
// (§15.5), снаряжение (§15.6) и сейв-блоб v3 (§15.7). Чистые данные и операции
// над блобом — без Phaser и DOM; серверу блоб прозрачен, валидация здесь.

export const META_TREE = [
  { id: 'base_health', name: 'Живучесть', max: 5, base: 50, growth: 25, delta: '+10 HP', apply: (p, n) => { p.maxHp += 10 * n; p.hp += 10 * n } },
  { id: 'base_damage', name: 'Мощь', max: 5, base: 75, growth: 50, delta: '+1 урона', apply: (p, n) => { p.baseDamage += n } },
  { id: 'crit_chance', name: 'Точность', max: 10, base: 100, growth: 75, delta: '+0,5% крита', apply: (p, n) => { p.critChance += 0.005 * n } },
  { id: 'magnet_radius', name: 'Магнетизм', max: 5, base: 60, growth: 30, delta: '+20 радиуса', apply: (p, n) => { p.magnet += 20 * n } },
  { id: 'hp_regen', name: 'Регенерация', max: 5, base: 60, growth: 30, delta: '+1 HP/5с', apply: (p, n) => { p.hpRegen += n } },
  { id: 'coin_luck', name: 'Золотодобытчик', max: 5, base: 200, growth: 150, delta: '+5% монет', apply: (p, n) => { p.coinChance += 0.05 * n } },
  { id: 'exp_gain', name: 'Мудрость', max: 5, base: 120, growth: 60, delta: '+10% опыта', apply: (p, n) => { p.expBoost += 0.1 * n } },
  // §13 + итерация 4: эффект — таблица шансов самоцветов (§15.3), читается забегом
  { id: 'gem_hunting', name: 'Гемология', max: 5, base: 150, growth: 100, delta: 'шанс самоцветов', apply: () => {} },
]

export const TREE_BY_ID = Object.fromEntries(META_TREE.map((u) => [u.id, u]))

// Цена следующего уровня: base + growth × куплено (meta/tree.py)
export function treeCost(id, level) {
  const u = TREE_BY_ID[id]
  return u.base + u.growth * level
}

// Уровни из блоба: только известные апгрейды, в пределах максимума
export function treeFrom(rawTree) {
  const tree = {}
  for (const u of META_TREE) {
    const v = rawTree?.[u.id]
    tree[u.id] = Number.isFinite(v) ? Math.min(u.max, Math.max(0, Math.trunc(v))) : 0
  }
  return tree
}

// Применить уровни дерева к игроку перед забегом (apply_meta_upgrades)
export function applyMetaTree(player, tree) {
  for (const u of META_TREE) {
    const n = tree?.[u.id] || 0
    if (n > 0) u.apply(player, n)
  }
  return player
}

// ── Персонажи (§15.4, meta/characters.py) — все четыре свои ────────────────
export const CHARACTERS = [
  {
    id: 'barbarian', name: 'Варвар', sprite: 'barbarian.png',
    delta: '+урон · +крит. урон · +HP · +реген · −скорость',
    bonuses: { baseDamage: 1, critDamage: 0.3, maxHp: 15, hp: 15, hpRegen: 1, speed: -0.2 },
  },
  {
    id: 'wizard', name: 'Волшебник', sprite: 'wizard.png',
    delta: '−откат · +опыт · +размер',
    bonuses: { cooldownMult: -0.1, expBoost: 0.2, sizeMult: 0.1 },
  },
  {
    id: 'rogue', name: 'Разбойник', sprite: 'rogue.png',
    delta: '+крит · лечение критом · +скорость · +магнит · +монеты',
    bonuses: { critChance: 0.1, critVampire: 1, speed: 0.4, magnet: 25, coinMult: 0.1 },
  },
  {
    id: 'necromancer', name: 'Некромант', sprite: 'necromancer.png',
    delta: '+вампиризм · −HP · +магнит',
    bonuses: { vampire: 1, maxHp: -10, hp: -10, magnet: 15 },
  },
]
export const CHARACTER_IDS = CHARACTERS.map((c) => c.id)
export const CHARACTER_BY_ID = Object.fromEntries(CHARACTERS.map((c) => [c.id, c]))

// Аддитивные бонусы в порядке источника; health едет вместе с max_health
export function applyCharacterBonuses(player, characterId) {
  const bonuses = CHARACTER_BY_ID[characterId]?.bonuses
  if (!bonuses) return player
  for (const [key, value] of Object.entries(bonuses)) {
    player[key] = (player[key] || 0) + value
  }
  return player
}

// ── Стартовое оружие (§15.5, meta/weapons.py) ──────────────────────────────
export const STARTER_WEAPONS = [
  { id: 'magic_bullet', name: 'Магические пульки', cost: 0 },
  { id: 'aura', name: 'Аура', cost: 150 },
  { id: 'axe', name: 'Метательный топор', cost: 200 },
  { id: 'scythe', name: 'Смертельная коса', cost: 250 },
  { id: 'knives', name: 'Метательные ножи', cost: 150 },
  { id: 'lightning_ball', name: 'Шар молний', cost: 300 },
  { id: 'laser_beam', name: 'Лазерный луч', cost: 400 },
]
export const WEAPON_IDS = STARTER_WEAPONS.map((w) => w.id)

export function buyWeaponOp(blob, id) {
  const weapon = STARTER_WEAPONS.find((w) => w.id === id)
  if (!weapon || blob.owned_weapons.includes(id) || blob.gold < weapon.cost) return false
  blob.gold -= weapon.cost
  blob.owned_weapons = [...blob.owned_weapons, id].sort()
  return true
}

// ── Материалы и снаряжение (§15.6, meta/equipment.py) ──────────────────────
export const MATERIALS = {
  scraps_rare: { name: 'Синие тряпки', short: 'син', color: [60, 140, 255] },
  scraps_epic: { name: 'Фиолетовые тряпки', short: 'фиол', color: [170, 0, 255] },
  scraps_legendary: { name: 'Оранжевые тряпки', short: 'оранж', color: [255, 165, 0] },
}
export const MATERIAL_IDS = Object.keys(MATERIALS)

export const EQUIPMENT_SLOTS = [
  { id: 'body', name: 'Нагрудник', perLevel: 2, pct: false, fmt: (n) => `+${n} HP` },
  { id: 'gloves', name: 'Перчатки', perLevel: 0.01, pct: true, fmt: (n) => `+${n}% крита` },
  { id: 'weapon', name: 'Оружие', perLevel: 1, pct: false, fmt: (n) => `+${n} урона` },
  { id: 'shoulders', name: 'Плечи', perLevel: 0.015, pct: true, fmt: (n) => `+${n}% размера` },
  { id: 'bracers', name: 'Наручи', perLevel: 0.03, pct: true, fmt: (n) => `+${n}% крит. урона` },
  { id: 'helmet', name: 'Шлем', perLevel: -0.015, pct: true, fmt: (n) => `−${n}% отката` },
  { id: 'boots', name: 'Обувь', perLevel: 0.02, pct: true, fmt: (n) => `+${n}% скорости` },
  { id: 'legs', name: 'Поножи', perLevel: 1, pct: false, fmt: (n) => (n === 1 ? '+1 снаряд' : `+${n} снаряда`) },
]
export const SLOT_IDS = EQUIPMENT_SLOTS.map((s) => s.id)
export const EQUIP_MAX_LEVEL = 15

export const TIER_NAMES = ['Белый', 'Синий', 'Фиолетовый', 'Оранжевый']
export const TIER_COLORS = [[230, 230, 230], [60, 140, 255], [170, 0, 255], [255, 165, 0]]
export const TIER_MATERIALS = ['scraps_rare', 'scraps_epic', 'scraps_legendary']

export function tierForLevel(level) {
  return Math.min(Math.floor(level / 5), 3)
}

// Уровень L → L+1: материал тира min(L//5, 2), штук L%5+1, золото 50×(L%5+1)
export function equipCost(slotId, level) {
  const count = (level % 5) + 1
  return { material: TIER_MATERIALS[Math.min(Math.floor(level / 5), 2)], count, gold: 50 * count }
}

// Строка стата: проценты ×100, поножи — снаряды за 5 уровней (§15.8)
export function equipStatLine(slotId, level) {
  const slot = EQUIPMENT_SLOTS.find((s) => s.id === slotId)
  if (!slot) return ''
  const n = slot.id === 'legs'
    ? Math.floor(level / 5)
    : (slot.pct ? Math.round(Math.abs(slot.perLevel) * level * 100) : Math.abs(slot.perLevel) * level)
  return slot.fmt(n)
}

// Снаряжение на старте забега (meta/tree.py:138-173)
export function applyEquipment(player, equipment) {
  for (const [slotId, level] of Object.entries(equipment || {})) {
    if (!level) continue
    const bonus = (EQUIPMENT_SLOTS.find((s) => s.id === slotId)?.perLevel || 0) * level
    if (slotId === 'body') { player.maxHp += Math.trunc(bonus); player.hp += Math.trunc(bonus) }
    else if (slotId === 'weapon') player.baseDamage += Math.trunc(bonus)
    else if (slotId === 'gloves') player.critChance += bonus
    else if (slotId === 'bracers') player.critDamage += bonus
    else if (slotId === 'helmet') player.cooldownMult += bonus
    else if (slotId === 'shoulders') player.sizeMult += bonus
    else if (slotId === 'boots') player.speed += bonus
    else if (slotId === 'legs') player.bonusProjectiles += Math.floor(level / 5)
  }
  return player
}

export function canUpgradeEquip(blob, characterId, slotId) {
  const level = blob.equipment[characterId]?.[slotId] || 0
  if (level >= EQUIP_MAX_LEVEL) return false
  const cost = equipCost(slotId, level)
  return blob.gold >= cost.gold && (blob.materials[cost.material] || 0) >= cost.count
}

export function upgradeEquipOp(blob, characterId, slotId) {
  if (!canUpgradeEquip(blob, characterId, slotId)) return false
  const level = blob.equipment[characterId]?.[slotId] || 0
  const cost = equipCost(slotId, level)
  blob.gold -= cost.gold
  blob.materials[cost.material] -= cost.count
  blob.equipment[characterId] = { ...blob.equipment[characterId], [slotId]: level + 1 }
  return true
}

// ── Самоцветы и сокеты (§15.3, meta/save.py) ───────────────────────────────
export const GEM_NAMES = { fire: 'Огонь', toxic: 'Яд', blood: 'Кровь', water: 'Вода', wind: 'Ветер' }
export const GEM_MAX_LEVEL = 5

export function socketOf(blob, characterId) {
  const socket = blob.sockets[characterId]
  if (!socket) return null
  const gemId = Object.keys(socket)[0]
  return gemId ? { gemId, level: socket[gemId] } : null
}

// Один сокет на персонажа; вставка тратит 1 камень → уровень 1.
// Сменить камень можно через unsocketGemOp (возврат вложенных камней)
export function canSocketGem(blob, characterId, gemId) {
  return !blob.sockets[characterId] && (blob.gems[gemId] || 0) >= 1
}

export function socketGemOp(blob, characterId, gemId) {
  if (!canSocketGem(blob, characterId, gemId)) return false
  blob.gems[gemId] -= 1
  blob.sockets[characterId] = { [gemId]: 1 }
  return true
}

// Смена камня: сокет можно опустошить с возвратом вложенных камней
// (вставка + прокачки: 1+2+3+4 на уровни 2–5), золото прокачки не возвращается
export function unsocketGemOp(blob, characterId) {
  const socket = socketOf(blob, characterId)
  if (!socket) return false
  let refund = 1
  for (let step = 1; step < socket.level; step++) refund += step
  blob.gems[socket.gemId] = (blob.gems[socket.gemId] || 0) + refund
  delete blob.sockets[characterId]
  return true
}

// Улучшение: level камней + 100×level золота, потолок 5
export function gemUpgradeCost(level) {
  return { gems: level, gold: 100 * level }
}

export function canUpgradeGem(blob, characterId) {
  const socket = socketOf(blob, characterId)
  if (!socket || socket.level >= GEM_MAX_LEVEL) return false
  const cost = gemUpgradeCost(socket.level)
  return blob.gold >= cost.gold && (blob.gems[socket.gemId] || 0) >= cost.gems
}

export function upgradeGemOp(blob, characterId) {
  if (!canUpgradeGem(blob, characterId)) return false
  const socket = socketOf(blob, characterId)
  const cost = gemUpgradeCost(socket.level)
  blob.gold -= cost.gold
  blob.gems[socket.gemId] -= cost.gems
  blob.sockets[characterId] = { [socket.gemId]: socket.level + 1 }
  return true
}

// ── Блоб v3 (§15.7): миграция и обрезка ────────────────────────────────────
function countFrom(raw, ids) {
  const out = {}
  for (const id of ids) {
    const v = raw?.[id]
    out[id] = Number.isFinite(v) ? Math.max(0, Math.trunc(v)) : 0
  }
  return out
}

function levelMap(raw, rowIds, colIds, min, max) {
  const out = {}
  for (const charId of rowIds) {
    const row = raw?.[charId]
    if (!row) continue
    const cols = {}
    for (const colId of colIds) {
      const v = row[colId]
      if (Number.isFinite(v)) cols[colId] = Math.min(max, Math.max(min, Math.trunc(v)))
    }
    if (Object.keys(cols).length) out[charId] = cols
  }
  return out
}

// owned_weapons: только известные ид; magic_bullet добавляется на загрузке (save.py:61-63)
function ownedFrom(raw) {
  const known = (Array.isArray(raw) ? raw : []).filter((id) => WEAPON_IDS.includes(id))
  return [...new Set([...known, 'magic_bullet'])].sort()
}

// Блоб {version 3, gold, runs, tier, tree, owned_weapons, materials, gems,
// sockets, equipment}. Старые блобы: {version, gold, runs}, итерация-1
// {runs, coins}: coins → gold, недостающее — нули/пустые карты, тир — 1.
export function migrateBlob(raw) {
  return {
    version: 3,
    gold: Number.isFinite(raw?.gold) ? raw.gold : (Number.isFinite(raw?.coins) ? raw.coins : 0),
    runs: Number.isFinite(raw?.runs) ? raw.runs : 0,
    tier: raw?.tier === 2 || raw?.tier === 3 ? raw.tier : 1,
    tree: treeFrom(raw?.tree),
    owned_weapons: ownedFrom(raw?.owned_weapons),
    materials: countFrom(raw?.materials, MATERIAL_IDS),
    gems: countFrom(raw?.gems, Object.keys(GEM_NAMES)),
    sockets: levelMap(raw?.sockets, CHARACTER_IDS, Object.keys(GEM_NAMES), 1, GEM_MAX_LEVEL),
    equipment: levelMap(raw?.equipment, CHARACTER_IDS, SLOT_IDS, 0, EQUIP_MAX_LEVEL),
  }
}
