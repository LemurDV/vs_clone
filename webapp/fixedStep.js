// ── fixedStep.js — фиксированный квант симуляции ────────────────────────────
// Кадровый интервал плавает (16 мс на гладком телефоне, 50 на просевшем), а
// физика обязана идти одинаковыми шагами: иначе траектория сноса и накопление
// экспозиции зацепа зависят от частоты кадров, и сервер не может перепроверить
// исход. Копим настенное время, отдаём целое число шагов, остаток переносим.
//
// Использование:
//   const steps = stepper.advance(nowMs - prevMs)
//   for (let i = 0; i < steps; i++) drift.step(input, stepper.stepSec)
//   render(stepper.alpha)   // alpha — доля кванта до следующего шага

const DEFAULT_STEP_MS = 20
// Потолок догона: вкладку свернули на минуту — не отматываем три тысячи шагов,
// иначе кадр зависнет намертво (спираль смерти).
const DEFAULT_MAX_CATCH_UP_MS = 200

export class FixedStepper {
  constructor({ stepMs = DEFAULT_STEP_MS, maxCatchUpMs = DEFAULT_MAX_CATCH_UP_MS } = {}) {
    this.stepMs = stepMs
    this.maxCatchUpMs = maxCatchUpMs
    this._accumulator = 0
  }

  // Длина шага в секундах — физика считает в них.
  get stepSec() {
    return this.stepMs / 1000
  }

  // Доля незакрытого остатка 0..1 — для интерполяции рендера между шагами.
  get alpha() {
    return this._accumulator / this.stepMs
  }

  // Сколько шагов симуляции прокрутить за этот кадр.
  advance(elapsedMs) {
    this._accumulator = Math.min(this._accumulator + elapsedMs, this.maxCatchUpMs)
    const steps = Math.floor(this._accumulator / this.stepMs)
    this._accumulator -= steps * this.stepMs
    return steps
  }

  // Сброс при новом забросе — накопленный остаток от прошлой проводки не должен
  // сдвигать первый шаг новой.
  reset() {
    this._accumulator = 0
  }
}
