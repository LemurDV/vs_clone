// Сцена «Выживача» на Phaser 4: гоняет run.js фиксированным шагом ~60 Гц и
// рисует его состояние. Вся логика — в run.js/logic.js (headless, тесты в Node).
// Джойстик плавающий: тап по сцене ставит базу, тяга задаёт направление.
// Фон — тайл map_1 как 800×600; HUD, джойстик и оверлеи — DOM во вью.

import { FixedStepper } from './fixedStep.js?v=1'
import { FRAME_MS, POTION, ITEM_RARITIES, itemToDict } from './logic.js?v=9'

import { createRun, setMoveDir, stepRun, chooseUpgrade, runResult } from './run.js?v=12'
import { MATERIALS } from './meta.js?v=7'
const ASSETS = [
  ['wizard', 'wizard.png'], ['barbarian', 'barbarian.png'], ['rogue', 'rogue.png'],
  ['necromancer', 'necromancer.png'],
  ['slime', 'slime.png'], ['boss_slime', 'boss_slime.png'],
  ['bat', 'bat.png'], ['zombie', 'zombie.png'], ['skeleton', 'skeleton.png'],
  ['skeleton_archer', 'skeleton_archer.png'], ['skeleton_knight', 'skeleton_knight.png'],
  ['ghost', 'ghost.png'], ['mimic_chest', 'mimic_chest.png'],
  ['exp_orb', 'exp_orb.png'], ['coin', 'coin.png'], ['potion', 'potion.png'], ['map', 'map_1.jpg'],
  ['elem_fire', 'elem_fire.png'], ['elem_toxic', 'elem_toxic.png'], ['elem_blood', 'elem_blood.png'],
  ['elem_water', 'elem_water.png'], ['elem_wind', 'elem_wind.png'],
]

const TEXTURE_BY_TYPE = {
  slime: 'slime', big_slime: 'boss_slime', bat: 'bat', caster: 'bat',
  zombie: 'zombie', skeleton: 'skeleton', skeleton_archer: 'skeleton_archer',
  skeleton_knight: 'skeleton_knight', ghost: 'ghost', mimic_chest: 'mimic_chest',
}

const JOY_DEAD = 8
const HUD_MS = 100
// Дев-крючок стенда (?dev=1): живое состояние забега в window.__vsRun
const DEV_STAND = new URLSearchParams(window.location.search).get('dev') === '1'

export function createVs(parent, { onHud, onPending, onOver, onStick, dpr = Math.min(2, window.devicePixelRatio || 1) }) {
  const Phaser = window.Phaser
  const handle = { scene: null }

  class VsScene extends Phaser.Scene {
    constructor() { super('vs') }

    preload() {
      for (const [key, file] of ASSETS) this.load.image(key, `/game/vs/assets/${file}`)
    }

    create() {
      const S = this
      handle.scene = S
      S.cam = S.cameras.main
      S.cam.setZoom(dpr)
      // Фон: тайл map_1 (1600×900), в игре — 800×600, бесконечно под камерой
      S.bg = S.add.tileSprite(0, 0, 100, 100, 'map').setOrigin(0).setScrollFactor(0).setDepth(-10)
      S.bg.tileScaleX = 800 / 1600
      S.bg.tileScaleY = 600 / 900
      S.playerImg = S.add.image(0, 0, 'wizard').setDisplaySize(40, 50).setDepth(100)
      S.enemyImgs = new Map()
      S.orbImgs = new Map()
      S.coinImgs = new Map()
      S.potionImgs = new Map()
      S.gemImgs = new Map()
      S.projImgs = new Map()
      S.popTexts = new Map()
      S.bars = S.add.graphics().setDepth(200)
      S.fx = S.add.graphics().setDepth(60)
      this.reset()

      // Джойстик: тап — база, тяга — направление, отпускание — стоп
      S.stick = { active: false, id: null, ox: 0, oy: 0, dx: 0, dy: 0 }
      S.input.on('pointerdown', (p) => {
        if (S.stick.active) return
        S.stick = { active: true, id: p.id, ox: p.x / dpr, oy: p.y / dpr, dx: 0, dy: 0 }
        emitStick()
      })
      S.input.on('pointermove', (p) => {
        if (!S.stick.active || p.id !== S.stick.id) return
        const dx = (p.x / dpr) - S.stick.ox
        const dy = (p.y / dpr) - S.stick.oy
        if (Math.hypot(dx, dy) > JOY_DEAD) {
          S.stick.dx = dx
          S.stick.dy = dy
        }
        emitStick()
      })
      const release = (p) => {
        if (!S.stick.active || (p && p.id !== S.stick.id)) return
        S.stick = { active: false, id: null, ox: 0, oy: 0, dx: 0, dy: 0 }
        setMoveDir(S.run, 0, 0)
        emitStick()
      }
      S.input.on('pointerup', release)
      S.input.on('pointerupoutside', release)

      S.stepper = new FixedStepper({ stepMs: FRAME_MS })
      S.hudAt = 0
      S.lastPending = null
    }

    // opts забега (тир, дерево, герой, снаряжение, самоцвет) запоминаются:
    // «Ещё раз» — тот же забег
    reset(opts = {}) {
      const S = this
      S.startOpts = opts
      S.run = createRun(Math.random, opts)
      S.run.paused = true
      if (opts.characterId) S.playerImg.setTexture(opts.characterId)
      for (const map of [S.enemyImgs, S.orbImgs, S.coinImgs, S.potionImgs, S.gemImgs, S.projImgs]) {
        for (const img of map.values()) img.destroy()
        map.clear()
      }
      for (const t of S.popTexts.values()) { S.tweens.killTweensOf(t); t.destroy() }
      S.popTexts.clear()
      S.bars.clear()
      S.fx.clear()
      S.overSent = false
      S.lastPending = null
    }

    update(time, delta) {
      const S = this
      if (DEV_STAND) window.__vsRun = S.run
      if (S.stick.active) setMoveDir(S.run, S.stick.dx, S.stick.dy)
      stepRun(S.run, S.stepper.advance(delta))
      S.syncCamera()
      S.syncEntities()
      S.drawFx()
      S.syncPops()
      S.drawBars()
      if (time - S.hudAt > HUD_MS) {
        S.hudAt = time
        onHud(S.snapshot())
      }
      if (S.run.pending !== S.lastPending) {
        S.lastPending = S.run.pending
        onPending(S.run.pending)
      }
      if (S.run.over && !S.overSent) {
        S.overSent = true
        const p = S.run.player
        onOver({
          time: fmtTime(S.run.t), kills: S.run.kills, level: p.level, coins: S.run.coinsCollected,
          gems: { ...S.run.gemsCollected }, materials: { ...S.run.materialsCollected },
          result: runResult(S.run),
        })
      }
    }

    syncCamera() {
      const S = this
      const p = S.run.player
      const viewW = S.cam.width / dpr
      const viewH = S.cam.height / dpr
      S.cam.scrollX = p.x - viewW / 2
      S.cam.scrollY = p.y - viewH / 2
      S.bg.setSize(viewW, viewH)
      S.bg.tilePositionX = S.cam.scrollX / S.bg.tileScaleX
      S.bg.tilePositionY = S.cam.scrollY / S.bg.tileScaleY
      S.playerImg.setPosition(p.x, p.y)
    }

    syncEntities() {
      const S = this
      const seen = new Set()
      for (const e of S.run.enemies) {
        seen.add(e.id)
        let img = S.enemyImgs.get(e.id)
        if (!img) {
          img = S.add.image(e.x, e.y, TEXTURE_BY_TYPE[e.type] || 'slime').setDepth(50)
          S.enemyImgs.set(e.id, img)
        }
        img.setTexture(TEXTURE_BY_TYPE[e.type] || 'slime')
        img.setDisplaySize(e.size, e.size)
        img.setPosition(e.x, e.y)
      }
      for (const [id, img] of S.enemyImgs) {
        if (!seen.has(id)) { img.destroy(); S.enemyImgs.delete(id) }
      }
      S.syncItems(S.run.orbs, S.orbImgs, 'exp_orb', 20, 20)
      S.syncItems(S.run.coinsArr, S.coinImgs, 'coin', 25, 25)
      S.syncItems(S.run.potions, S.potionImgs, 'potion', POTION.size, POTION.size)
      S.syncGems()
      // Снаряды и снаряды врагов — по устойчивому id из run.js
      const seenProj = new Set()
      for (const pr of [...S.run.projectiles, ...S.run.eProjectiles]) {
        seenProj.add(pr.id)
        let img = S.projImgs.get(pr.id)
        if (!img) img = S.makeProjectile(pr)
        if (!img) continue
        img.setPosition(pr.x, pr.y)
        if (pr.kind === 'knife') img.rotation = Math.atan2(pr.vy, pr.vx)
      }
      for (const [id, img] of S.projImgs) {
        if (!seenProj.has(id)) {
          img.halo?.destroy()
          img.destroy()
          S.projImgs.delete(id)
        }
      }
    }

    // Самоцветы: спрайт по типу самоцвета (элемент-картинка, 20×20)
    syncGems() {
      const S = this
      const seen = new Set()
      for (const gem of S.run.gemsArr) {
        seen.add(gem.id)
        let img = S.gemImgs.get(gem.id)
        if (!img) {
          img = S.add.image(gem.x, gem.y, `elem_${gem.gemId}`).setDisplaySize(20, 20).setDepth(20)
          S.gemImgs.set(gem.id, img)
        }
        img.setPosition(gem.x, gem.y)
      }
      for (const [id, img] of S.gemImgs) {
        if (!seen.has(id)) { img.destroy(); S.gemImgs.delete(id) }
      }
    }

    // Нож и пуля — процедурные фигуры, спрайтов у них нет (спека §10);
    // шаровая молния рисуется в drawFx — пульс и искры меняются каждый кадр
    makeProjectile(pr) {
      const S = this
      let img = null
      if (pr.kind === 'knife') {
        img = S.add.rectangle(pr.x, pr.y, 14, 3, 0xe8e8f0).setDepth(80)
      } else if (pr.kind === 'bullet') {
        img = S.add.circle(pr.x, pr.y, pr.radius, 0xffa040).setDepth(80)
        img.halo = S.add.circle(pr.x, pr.y, pr.radius * 1.8, 0xffa040, 0.25).setDepth(79)
      } else if (pr.kind === 'ball') {
        return null
      } else {
        img = S.add.circle(pr.x, pr.y, 6, 0xff5566).setDepth(80)
      }
      S.projImgs.set(pr.id, img)
      return img
    }

    syncItems(items, map, texture, w, h) {
      const S = this
      const seen = new Set()
      for (const it of items) {
        seen.add(it.id)
        let img = map.get(it.id)
        if (!img) {
          img = S.add.image(it.x, it.y, texture).setDisplaySize(w, h).setDepth(20)
          map.set(it.id, img)
        }
        img.setPosition(it.x, it.y)
      }
      for (const [id, img] of map) {
        if (!seen.has(id)) { img.destroy(); map.delete(id) }
      }
    }

    // Оружие без спрайтов: аура, лучи, шаровые молнии, цепи, конусы (спека §14.7)
    drawFx() {
      const S = this
      const g = S.fx
      g.clear()
      const p = S.run.player
      const ring = p.weapons.ring_of_fire
      if (ring) {
        g.fillStyle(0x800080, 100 / 255)
        g.fillCircle(p.x, p.y, ring.radius * p.sizeMult)
      }
      // Шипастое кольцо: оранжевые шипы по орбите (spike_ring_weapon.py)
      const spikes = p.weapons.spike_ring
      if (spikes) {
        const count = spikes.count + p.bonusProjectiles
        const baseAngle = (S.run.t % spikes.rotationMs) / spikes.rotationMs * Math.PI * 2
        for (let i = 0; i < count; i++) {
          const angle = baseAngle + (i / count) * Math.PI * 2
          g.fillStyle(0xffa500, 0.9)
          g.fillCircle(
            p.x + Math.cos(angle) * spikes.orbit * p.sizeMult,
            p.y + Math.sin(angle) * spikes.orbit * p.sizeMult,
            spikes.spikeRadius * p.sizeMult,
          )
        }
      }
      // Позёмка: поле замедления и микро-зоны урона (frost_aura_weapon.py)
      const frost = p.weapons.frost_aura
      if (frost) {
        g.fillStyle(0x64c8ff, 60 / 255)
        g.fillCircle(p.x, p.y, frost.slowRadius * p.sizeMult)
        for (const zone of frost.zones ?? []) {
          g.fillStyle(0x64c8ff, 120 / 255)
          g.fillCircle(zone.x, zone.y, frost.zoneRadius * p.sizeMult)
        }
      }
      const laser = p.weapons.laser_beam
      if (laser?.volley) {
        const elapsed = S.run.t - laser.volley.at
        if (elapsed < laser.sweepMs) {
          // появление/угасание по 20% залпа (laser_beam_weapon.py:93-100)
          const fade = Math.min(1, elapsed / 600, (laser.sweepMs - elapsed) / 600)
          const w = laser.width * p.sizeMult
          for (let i = 0; i < laser.volley.beams; i++) {
            const angle = (elapsed / laser.sweepMs) * Math.PI * 2 + (i / laser.volley.beams) * Math.PI * 2
            g.save()
            g.translateCanvas(p.x, p.y)
            g.rotateCanvas(angle)
            g.fillStyle(0xff3232, 0.9 * fade)
            g.fillRect(0, -w / 2, laser.length, w)
            g.fillCircle(laser.length, 0, w / 2)
            g.restore()
          }
        }
      }
      for (const pr of S.run.projectiles) {
        if (pr.kind !== 'ball') continue
        const r = pr.radius + Math.sin((S.run.t + pr.id * 137) / 120) * 2   // пульс ±2 px
        // Круг пульса: слабое свечение показывает радиус урона
        g.fillStyle(0x4040ff, 0.12)
        g.fillCircle(pr.x, pr.y, S.run.player.weapons[pr.weapon]?.pulseRadius || 60)
        g.fillStyle(0x0000ff, 0.8)
        g.fillCircle(pr.x, pr.y, r)
        g.fillStyle(0x8080ff, 0.9)
        g.fillCircle(pr.x, pr.y, r * 0.6)
        for (let k = 0; k < 5; k++) {
          const a = Math.random() * Math.PI * 2
          const d = r + 2 + Math.random() * 6
          g.fillStyle(0xffffc8, 0.9)
          g.fillRect(pr.x + Math.cos(a) * d, pr.y + Math.sin(a) * d, 1, 1)
        }
      }
      // Дуги молний от пульса шара: живут 3 кадра
      for (const arc of S.run.arcs) {
        g.lineStyle(3, 0x64c8ff, 0.9)
        g.beginPath(); g.moveTo(arc.x1, arc.y1); g.lineTo(arc.x2, arc.y2); g.strokePath()
        g.lineStyle(1, 0xffffff, 0.9)
        g.beginPath(); g.moveTo(arc.x1, arc.y1); g.lineTo(arc.x2, arc.y2); g.strokePath()
      }
      // Лучи рельсотрона: вспышка с угасанием (railgun_weapon.py)
      for (const beam of S.run.beams) {
        const fade = Math.max(0, (beam.until - S.run.t) / 200)
        g.lineStyle(Math.max(1, beam.width * fade), 0xff3232, 0.9 * fade)
        g.beginPath()
        g.moveTo(beam.x, beam.y)
        g.lineTo(beam.x + Math.cos(beam.angle) * beam.length, beam.y + Math.sin(beam.angle) * beam.length)
        g.strokePath()
      }
      // Тряпки: светящийся ромб цвета материала (material_drop.py:51-64)
      for (const mat of S.run.materialsArr) {
        const [r, gr, b] = MATERIALS[mat.matId].color
        const c = (r << 16) | (gr << 8) | b
        const s = 6
        g.fillStyle(c, 0.9)
        g.beginPath()
        g.moveTo(mat.x, mat.y - s)
        g.lineTo(mat.x + s, mat.y)
        g.lineTo(mat.x, mat.y + s)
        g.lineTo(mat.x - s, mat.y)
        g.closePath()
        g.fillPath()
        g.lineStyle(1, 0xffffff, 0.5)
        g.strokePath()
      }
      // Предметы: серый ромб с рамкой цвета редкости (equipment_drop.py)
      for (const drop of S.run.itemsArr) {
        const [r, gr, b] = ITEM_RARITIES[drop.item.rarity].color
        const border = (r << 16) | (gr << 8) | b
        const s = 10
        g.fillStyle(0x969696, 0.9)
        g.beginPath()
        g.moveTo(drop.x, drop.y - s)
        g.lineTo(drop.x + s, drop.y)
        g.lineTo(drop.x, drop.y + s)
        g.lineTo(drop.x - s, drop.y)
        g.closePath()
        g.fillPath()
        g.lineStyle(2, border, 0.9)
        g.strokePath()
      }
      for (const s of S.run.swings) {
        const half = s.half * Math.PI / 180
        // мёртвая зона топора: у косы inner=0, полигон сходится в центр
        const inner = s.inner ?? 0
        g.fillStyle(0xffffff, 100 / 255)
        if (half >= Math.PI && !inner) {
          g.fillCircle(s.x, s.y, s.range)
          continue
        }
        g.beginPath()
        const steps = Math.max(2, Math.ceil(half / (Math.PI / 12)))
        for (let i = 0; i <= steps; i++) {
          const a = s.angle - half + (2 * half * i) / steps
          const px = s.x + Math.cos(a) * s.range
          const py = s.y + Math.sin(a) * s.range
          if (!i) g.moveTo(px, py)
          else g.lineTo(px, py)
        }
        for (let i = steps; i >= 0; i--) {
          const a = s.angle - half + (2 * half * i) / steps
          g.lineTo(s.x + Math.cos(a) * inner, s.y + Math.sin(a) * inner)
        }
        g.closePath()
        g.fillPath()
      }
    }

    // Шкала здоровья — только у раненого врага, ширина = враг, высота 3
    drawBars() {
      const S = this
      S.bars.clear()
      for (const e of S.run.enemies) {
        if (e.hp >= e.maxHp) continue
        const w = e.size
        const x = e.x - w / 2
        const y = e.y - e.size / 2 - 8
        S.bars.fillStyle(0x22252e, 1)
        S.bars.fillRect(x, y, w, 3)
        S.bars.fillStyle(0xe04040, 1)
        S.bars.fillRect(x, y, w * Math.max(0, e.hp / e.maxHp), 3)
      }
    }

    // Всплывающие числа: лечение зелёным, DoT-тики и тряпки — своим цветом,
    // крит — крупным шрифтом; твин живёт столько же, сколько сам поп (§15.10)
    syncPops() {
      const S = this
      for (const f of S.run.pops) {
        if (S.popTexts.has(f.id)) continue
        const t = S.add.text(f.x, f.y - 26, f.text, {
          fontFamily: 'sans-serif', fontSize: f.big ? '20px' : '16px', fontStyle: 'bold',
          color: f.color ? `rgb(${f.color[0]},${f.color[1]},${f.color[2]})` : '#7be382',
        }).setOrigin(0.5).setDepth(300)
        S.popTexts.set(f.id, t)
        const duration = Math.max(300, f.until - S.run.t)
        S.tweens.add({ targets: t, y: t.y - 30, alpha: 0, duration, onComplete: () => t.destroy() })
      }
      for (const [id, t] of S.popTexts) {
        if (S.run.pops.some((f) => f.id === id)) continue
        S.popTexts.delete(id)   // текст добивает твин через onComplete
      }
    }

    snapshot() {
      const S = this
      const p = S.run.player
      return {
        hp: Math.max(0, Math.round(p.hp)), maxHp: p.maxHp,
        level: p.level, xp: Math.round(p.exp), needed: p.needed,
        time: fmtTime(S.run.t), coins: S.run.coinsCollected, kills: S.run.kills,
        tier: S.run.tier,
        weapons: Object.fromEntries(Object.entries(p.weapons).map(([k, w]) => [k, w.level])),
        passives: { ...p.passives },
        feed: S.run.feed.map((f) => ({
          kind: f.kind, gemId: f.gemId, matId: f.matId, text: f.text,
          color: f.color, msLeft: Math.max(0, f.until - S.run.t),
        })),
        gems: { ...S.run.gemsCollected },
        materials: { ...S.run.materialsCollected },
        items: S.run.itemsCollected.map(itemToDict),
      }
    }
  }

  function fmtTime(ms) {
    const s = Math.floor(ms / 1000)
    return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`
  }

  function emitStick() {
    const st = handle.scene?.stick
    if (st) onStick({ ...st })
  }

  const game = new Phaser.Game({
    type: Phaser.AUTO,
    parent,
    backgroundColor: '#0f1117',
    scale: { mode: Phaser.Scale.RESIZE, autoCenter: Phaser.Scale.NO_CENTER },
    scene: [VsScene],
  })

  return {
    choose(key) {
      const s = handle.scene
      if (s && s.run.pending) chooseUpgrade(s.run, key)
    },
    // Старт забега: тир сложности и уровни дерева из сейва (spec §12–§13)
    start(opts) {
      const s = handle.scene
      if (!s) return
      s.reset(opts)
      s.run.paused = false
    },
    // Пауза мира, пока открыт экран прокачки
    setPaused(v) {
      const s = handle.scene
      if (s && s.run) s.run.paused = v
    },
    resize(w, h) {
      game.scale.resize(Math.round(w * dpr), Math.round(h * dpr))
    },
    destroy() { game.destroy(true) },
  }
}
