/**
 * Опции забега из стартового меню (start_menu.py):
 * стартовое оружие героя и авторазбор редкостей при подборе (§15.5, §15.9).
 */
import { describe, it, expect } from 'vitest'
import { SALVAGE_REWARDS, ITEM_RARITIES, WEAPONS } from '../logic.js'
import { migrateBlob, CHARACTERS, MATERIALS } from '../meta.js'
import { createRun, stepRun, killEnemy } from '../run.js'

function seqRand(values) {
  const queue = [...values]
  return () => (queue.length ? queue.shift() : 0.99)
}

describe('Стартовое оружие героя (meta/characters.py starter_weapon_id)', () => {
  it('у каждого героя своё стартовое оружие', () => {
    expect(Object.fromEntries(CHARACTERS.map((c) => [c.id, c.starterWeapon]))).toEqual({
      barbarian: 'axe',
      wizard: 'magic_bullet',
      rogue: 'knives',
      necromancer: 'scythe',
      cryomancer: 'frost_aura',
      artificer: 'laser_beam',
    })
  })

  it('герой стартует со своим оружием', () => {
    const run = createRun(seqRand([]), { characterId: 'barbarian' })
    expect(run.player.weapons.axe).toMatchObject({ key: 'axe', level: 1, ...WEAPONS.axe.level1 })
    expect(run.player.weapons.magic_bullet).toBeUndefined()
  })

  it('явное startWeapon сильнее оружия героя', () => {
    const run = createRun(seqRand([]), { characterId: 'barbarian', startWeapon: 'magic_bullet' })
    expect(run.player.weapons.magic_bullet).toBeTruthy()
    expect(run.player.weapons.axe).toBeUndefined()
  })

  it('неизвестный ключ — стартовое оружие героя', () => {
    const run = createRun(seqRand([]), { characterId: 'rogue', startWeapon: 'sword_of_doom' })
    expect(run.player.weapons.knives).toBeTruthy()
  })

  it('без опции и героя — дефолт magic_bullet', () => {
    const run = createRun(seqRand([]))
    expect(run.player.weapons.magic_bullet).toBeTruthy()
  })
})

describe('Авторазбор редкостей при подборе (equipment_drop.py:31-47)', () => {
  it('предмет разрешённой редкости сразу уходит в тряпки, без множителя тира', () => {
    const run = createRun(seqRand([]), { autoSalvage: ['blue'] })
    // предмет: шанс 0.005 < 0.02, слот 0.0 → body, редкость 0.0 → blue
    run.rand = seqRand([0.99, 0.99, 0.005, 0.0, 0.0])
    killEnemy(run, { id: 1, type: 'slime', x: 0, y: 0, hp: 0, maxHp: 60, dmg: 0, xp: 2, speed: 0, size: 25, elite: false, minion: false, rarity: null })
    const drop = { ...run.itemsArr[0], x: run.player.x, y: run.player.y }
    run.itemsArr = [drop]
    stepRun(run, 1)
    const reward = SALVAGE_REWARDS.blue
    expect(run.materialsCollected[reward.matId]).toBe(reward.count)
    expect(run.itemsCollected).toHaveLength(0)
    const feed = run.feed.find((f) => f.kind === 'item')
    expect(feed.text).toBe(`Разобрано: ${MATERIALS[reward.matId].name} +${reward.count}`)
    expect(feed.color).toEqual(ITEM_RARITIES.blue.color)
  })

  it('редкость вне авторазбора — в забег-инвентарь как раньше', () => {
    const run = createRun(seqRand([]), { autoSalvage: ['orange'] })
    run.rand = seqRand([0.99, 0.99, 0.005, 0.0, 0.0])
    killEnemy(run, { id: 1, type: 'slime', x: 0, y: 0, hp: 0, maxHp: 60, dmg: 0, xp: 2, speed: 0, size: 25, elite: false, minion: false, rarity: null })
    const drop = { ...run.itemsArr[0], x: run.player.x, y: run.player.y }
    run.itemsArr = [drop]
    stepRun(run, 1)
    expect(run.itemsCollected).toHaveLength(1)
    expect(run.materialsCollected).toEqual({})
  })

  it('несколько подборов суммируются в тряпках', () => {
    const run = createRun(seqRand([]), { autoSalvage: ['blue'] })
    for (let i = 0; i < 2; i++) {
      // монеты/зелье нет; предмет: шанс 0.005, слот 0.0 → body, редкость 0.0 → blue
      run.rand = seqRand([0.99, 0.99, 0.005, 0.0, 0.0])
      killEnemy(run, { id: i + 1, type: 'slime', x: 0, y: 0, hp: 0, maxHp: 60, dmg: 0, xp: 2, speed: 0, size: 25, elite: false, minion: false, rarity: null })
      const drop = run.itemsArr.at(-1)
      drop.x = run.player.x
      drop.y = run.player.y
    }
    stepRun(run, 1)
    expect(run.materialsCollected.scraps_rare).toBe(2 * SALVAGE_REWARDS.blue.count)
    expect(run.itemsCollected).toHaveLength(0)
  })
})

describe('Блоб v6: auto_salvage (save.py:47, 140-153)', () => {
  it('миграция: только известные редкости, без дублей; по умолчанию пусто', () => {
    expect(migrateBlob({}).auto_salvage).toEqual([])
    expect(migrateBlob({ auto_salvage: ['blue', 'blue', 'pink'] }).auto_salvage).toEqual(['blue'])
    expect(migrateBlob(undefined).version).toBe(6)
  })
})
