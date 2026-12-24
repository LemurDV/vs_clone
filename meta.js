// Метапрогресс «Выживача»: дерево (§13), персонажи (§15.4), стартовое оружие
// (§15.5), предметы экипировки с аффиксами (§15.9) и сейв-блоб v4. Чистые
// данные и операции над блобом — без Phaser и DOM; серверу блоб прозрачен.
import {
  itemFromDict, rollSingleAffix, ITEM_RARITIES,
  SALVAGE_REWARDS, REROLL_COST, seedItemUidCounter, TIERS,
} from './logic.js?v=9'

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
  { id: 'magic_bullet', name: 'Магические пульки', short_name: 'Пульки', cost: 0 },
  { id: 'aura', name: 'Аура', short_name: 'Аура', cost: 150 },
  { id: 'axe', name: 'Топор', short_name: 'Топор', cost: 200 },
  { id: 'scythe', name: 'Смертельная коса', short_name: 'Коса', cost: 250 },
  { id: 'knives', name: 'Метательные ножи', short_name: 'Ножи', cost: 150 },
  { id: 'lightning_ball', name: 'Шар молний', short_name: 'Молнии', cost: 300 },
  { id: 'laser_beam', name: 'Лазерный луч', short_name: 'Лазер', cost: 400 },
]
export const WEAPON_IDS = STARTER_WEAPONS.map((w) => w.id)

export function buyWeaponOp(blob, id) {
  const weapon = STARTER_WEAPONS.find((w) => w.id === id)
  if (!weapon || blob.owned_weapons.includes(id) || blob.gold < weapon.cost) return false
  blob.gold -= weapon.cost
  blob.owned_weapons = [...blob.owned_weapons, id].sort()
  return true
}

// ── Материалы и предметы экипировки (meta/equipment.py, meta/items.py) ─────
export const MATERIALS = {
  scraps_common: { name: 'Белые тряпки', short: 'бел', color: [230, 230, 230] },
  scraps_rare: { name: 'Синие тряпки', short: 'син', color: [60, 140, 255] },
  scraps_epic: { name: 'Фиолетовые тряпки', short: 'фиол', color: [170, 0, 255] },
  scraps_legendary: { name: 'Оранжевые тряпки', short: 'оранж', color: [255, 165, 0] },
}
export const MATERIAL_IDS = Object.keys(MATERIALS)

// Слоты без статики: состав и величина бонусов живут в аффиксах предметов
export const EQUIPMENT_SLOTS = [
  { id: 'body', name: 'Нагрудник' },
  { id: 'gloves', name: 'Перчатки' },
  { id: 'weapon', name: 'Оружие' },
  { id: 'shoulders', name: 'Плечи' },
  { id: 'bracers', name: 'Наручи' },
  { id: 'helmet', name: 'Шлем' },
  { id: 'boots', name: 'Обувь' },
  { id: 'legs', name: 'Поножи' },
]
export const SLOT_IDS = EQUIPMENT_SLOTS.map((s) => s.id)

export function itemDisplayName(item) {
  const slot = EQUIPMENT_SLOTS.find((s) => s.id === item.slotId)
  return slot ? slot.name : item.slotId
}

// Пул предметов; надетое — {characterId: {slotId: item}} (meta/save.py)
export function bankItemsOp(blob, items) {
  for (const item of items || []) {
    if (item && SLOT_IDS.includes(item.slotId)
      && Object.keys(ITEM_RARITIES).includes(item.rarity)) {
      blob.inventory.push(item)
    }
  }
}

export function equippedItemOf(blob, characterId, slotId) {
  return blob.equipped_items[characterId]?.[slotId] ?? null
}

// Надевание в собственный слот предмета; прежний предмет слота в пул
export function equipItemOp(blob, characterId, uid) {
  const index = blob.inventory.findIndex((it) => it.uid === uid)
  if (index < 0) return false
  const item = blob.inventory[index]
  const slots = blob.equipped_items[characterId] || {}
  const previous = slots[item.slotId]
  const rest = blob.inventory.filter((it) => it.uid !== uid)
  blob.inventory = previous ? [...rest, previous] : rest
  blob.equipped_items[characterId] = { ...slots, [item.slotId]: item }
  return true
}

export function unequipItemOp(blob, characterId, slotId) {
  const slots = blob.equipped_items[characterId]
  if (!slots || !slots[slotId]) return false
  blob.inventory.push(slots[slotId])
  const rest = { ...slots }
  delete rest[slotId]
  if (Object.keys(rest).length) blob.equipped_items[characterId] = rest
  else delete blob.equipped_items[characterId]
  return true
}

// Разбор предмета пула на тряпки по редкости (meta/save.py salvage_item)
export function salvageItemOp(blob, uid) {
  const index = blob.inventory.findIndex((it) => it.uid === uid)
  if (index < 0) return false
  const reward = SALVAGE_REWARDS[blob.inventory[index].rarity]
  if (!reward) return false
  blob.inventory.splice(index, 1)
  blob.materials[reward.matId] = (blob.materials[reward.matId] || 0) + reward.count
  return true
}

// Реролл одного аффикса (как в D3): первый реролл зачаровывает выбранный
// стат - дальше меняется только он, прочие аффиксы заперты навсегда.
// Слот/редкость/uid сохраняются, новый стат не совпадает с прочими
// (meta/save.py reroll_affix). rand — внедрённый генератор забега
export function rerollAffixOp(blob, uid, statId, rand) {
  const current = blob.inventory.find((it) => it.uid === uid)
  if (!current) return false
  const cost = REROLL_COST[current.rarity]
  if (!cost || !current.affixes.some((a) => a.statId === statId)) return false
  // Зачарован другой аффикс - этот заперт навсегда
  if (current.enchanted && current.enchanted !== statId) return false
  if ((blob.materials[cost.matId] || 0) < cost.count) return false
  blob.materials[cost.matId] -= cost.count
  const replacement = rollSingleAffix(
    rand,
    current.slotId,
    current.rarity,
    current.affixes.filter((a) => a.statId !== statId).map((a) => a.statId),
  )
  blob.inventory = blob.inventory.map((it) =>
    it.uid === uid
      ? {
          ...it,
          // Зачаровывается слот аффикса: если стат сменился, зачарован
          // новый стат этого слота (как в D3)
          enchanted: replacement.statId,
          affixes: it.affixes.map((a) => (a.statId === statId ? replacement : a)),
        }
      : it)
  return true
}

// Аффиксы надетых предметов на старте забега (meta/tree.py apply_item_affixes)
export function applyItemAffixes(player, equippedItems) {
  for (const item of Object.values(equippedItems || {})) {
    for (const affix of item.affixes || []) {
      if (affix.statId === 'max_health') { const bonus = Math.trunc(affix.value); player.maxHp += bonus; player.hp += bonus }
      else if (affix.statId === 'crit_chance') player.critChance += affix.value
      else if (affix.statId === 'base_damage') player.baseDamage += Math.trunc(affix.value)
      else if (affix.statId === 'attack_size') player.sizeMult *= 1 + affix.value
      else if (affix.statId === 'crit_damage') player.critDamage += affix.value
      else if (affix.statId === 'speed') player.speed += affix.value
      else if (affix.statId === 'cooldown') player.cooldownMult -= affix.value
      else if (affix.statId === 'hp_regen') player.hpRegen += Math.trunc(affix.value)
      else if (affix.statId === 'vampire') player.vampire += Math.trunc(affix.value)
    }
  }
  return player
}

// Банкинг забега (main.py bank_run_results): золото и тряпки умножаются
// на множитель сложности (TIERS[tier].rewardMult), самоцветы и предметы
// уходят в мету как есть
export function bankRunOp(blob, result) {
  const reward = TIERS[result.tier]?.rewardMult ?? TIERS[1].rewardMult
  blob.gold += Math.trunc((result.gold || 0) * reward)
  for (const [matId, count] of Object.entries(result.materials || {})) {
    if (!MATERIAL_IDS.includes(matId)) continue
    blob.materials[matId] = (blob.materials[matId] || 0) + Math.trunc(count * reward)
  }
  for (const [gemId, count] of Object.entries(result.gems || {})) {
    if (!GEM_NAMES[gemId]) continue
    blob.gems[gemId] = (blob.gems[gemId] || 0) + count
  }
  bankItemsOp(blob, result.items)
  return blob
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

// Блоб {version 5, gold, runs, tier, tree, owned_weapons, materials, gems,
// sockets, inventory, equipped_items, auto_salvage}. Предметы и аффиксы — §15.9;
// auto_salvage — редкости мгновенного разбора (start_menu.py:152-177, save.py:47);
// старые блобы v3 с уровнями слотов (equipment) мигрируют со сбросом
// прокачки без компенсаций; ещё более старые — {version, gold, runs},
// итерация-1 {runs, coins}: coins → gold, недостающее — нули/пустые карты.
export function migrateBlob(raw) {
  const inventory = itemsFrom(raw?.inventory)
  const equipped_items = equippedItemsFrom(raw?.equipped_items)
  const maxUid = Math.max(
    0,
    ...inventory.map((it) => it.uid),
    ...Object.values(equipped_items).flatMap((slots) => Object.values(slots).map((it) => it.uid)),
  )
  seedItemUidCounter(maxUid + 1)
  return {
    version: 5,
    gold: Number.isFinite(raw?.gold) ? raw.gold : (Number.isFinite(raw?.coins) ? raw.coins : 0),
    runs: Number.isFinite(raw?.runs) ? raw.runs : 0,
    tier: raw?.tier >= 1 && raw?.tier <= 4 && Number.isInteger(raw.tier) ? raw.tier : 1,
    tree: treeFrom(raw?.tree),
    owned_weapons: ownedFrom(raw?.owned_weapons),
    materials: countFrom(raw?.materials, MATERIAL_IDS),
    gems: countFrom(raw?.gems, Object.keys(GEM_NAMES)),
    sockets: levelMap(raw?.sockets, CHARACTER_IDS, Object.keys(GEM_NAMES), 1, GEM_MAX_LEVEL),
    inventory,
    equipped_items,
    auto_salvage: autoSalvageFrom(raw?.auto_salvage),
  }
}

// Редкости авторазбора: только известные ид, без дублей (meta/save.py:140-145)
function autoSalvageFrom(raw) {
  return [...new Set((Array.isArray(raw) ? raw : []).filter((id) => ITEM_RARITIES[id]))]
}

// Предметы из сейва: битые записи молча пропускаются (meta/save.py)
function itemsFrom(raw) {
  const out = []
  for (const data of Array.isArray(raw) ? raw : []) {
    try {
      out.push(itemFromDict(data))
    } catch {
      // битая запись предмета — пропускаем
    }
  }
  return out
}

function equippedItemsFrom(raw) {
  const out = {}
  for (const [charId, slots] of Object.entries(raw || {})) {
    if (!slots || typeof slots !== 'object') continue
    const row = {}
    for (const [slotId, data] of Object.entries(slots)) {
      if (!SLOT_IDS.includes(slotId)) continue
      try {
        const item = itemFromDict(data)
        if (item.slotId === slotId) row[slotId] = item
      } catch {
        // битая запись предмета — пропускаем
      }
    }
    if (Object.keys(row).length) out[charId] = row
  }
  return out
}
