# План: сверка и адаптация JS-порта под текущее Python-ядро

**Контекст для новой сессии.** Python-ядро (`weapons/`, `systems/`, `meta/`, `settings/`, `main.py`) — источник истины; `webapp/` (`logic.js`, `run.js`, `meta.js`, `scene.js`) — порт. Состояние: pytest 296 passed, vitest 152 passed. Недавние изменения (уже синхронизированы, но перепроверить):

- 4 сложности: `settings/enemies.py::DIFFICULTY_TIERS` ↔ `logic.js::TIERS` (тир фиксирован на забег, минутный рост HP/урона, спавн 550/480/400/320 мс, лимиты, элитки — интервал/лимит/веса)
- Пул врагов по тирам: `min_tier` ↔ `minTier` (Лёгкая: slime/big_slime/bat/ghost; Средняя: +zombie/skeleton/archer/caster; Сложная: +knight/mimic)
- Топор: кольцевой сектор (радиус 80, inner 35, угол 120°, лвлап +3 урон/+25 радиус/−100 мс)
- Шар молний: пульс (500 мс, радиус 60, +10 за чётный уровень) вместо цепной молнии, дуги-вспышки на пульсе
- Дроп по тирам: `EQUIPMENT_DROP_CHANCE_BY_TIER`, `NORMAL_ITEM_RARITY_WEIGHTS_BY_TIER`, `ELITE_ITEM_DROPS_BY_TIER` в обоих портах
- `TIER_REWARD_MULTIPLIERS` (×1/1.25/1.5/2) + `main.py::bank_run_results` — пока только Python

**Геометрия для тестов:** у BatEnemy rect.center смещён на +10,+10 от аргументов конструктора (sprite topleft) — топорный тест использует x=460 для дистанции ~71 px.

## Шаг 1. Снапшот-тест паритета (механизм против дрейфа)

`tools/dump_constants.py`: экспорт константных таблиц ядра в JSON (ENEMY_TYPES, DIFFICULTY_TIERS, таблицы дропа, RARITIES, ELITE_DROP_TABLE, SALVAGE_REWARDS, REROLL_COST, AFFIX_RANGES/AFFIX_STAT_NAMES, GEM_DROP_CHANCES, спеки статусов, базовые статы оружия). Тест `webapp/tests/vs_parity.test.js` сверяет JSON с экспортами `logic.js`. JSON коммитится; любое изменение константы ядра роняет JS-тест, пока порт не обновлён.

## Шаг 2. Сверка формул (снапшотом не ловится)

1. Урон: `weapons/weapon.py::get_damage` (`damage + base // 2`), крит/вампиризм (`systems/collision_system.py`) ↔ `weaponDamage`/`pushHit`
2. XP-кривая — **подозреваемый дрейф**: `player.py:217-225` (`experience_multiplier += 0.2`/уровень) vs JS `PLAYER_BASE.xpMultiplier: 1.15`
3. Пульки — **подозреваемый дрейф**: Python `max_projectiles=3`, `+1/уровень` (уровень 5 → 7 пуль) vs JS `count: 1, maxCount: 1`, уровень 5 → 7
4. Монеты/лут: COIN_CHANCE/мимик/зелья/тряпки ↔ `killEnemy`
5. Статусы: интервалы/длительности/стаки EffectManager ↔ `STATUS_SPEC`
6. Элементы: fire/toxic/blood/water/wind шансы и коэффициенты ↔ `ELEMENTS`
7. Эволюции: `evolution_manager.py` ↔ `EVOLUTIONS`/`checkEvolutions`
8. Аффиксы элиток (телепорт/мортира/отражение/призыв/огонь/свифт) ↔ JS-поведение
9. Множители спавна: `apply_difficulty_modifiers` ↔ `spawnStats`/`multipliersAt`; `elite_rarity_weights` ↔ `eliteRarityWeights`
10. Гем-сокеты: `gem_upgrade_cost`, шансы дропа, стаки от сокетов

## Шаг 3. Пробелы порта

- **Банкинг забега (в объём задачи — включён):** добавить во JS-стенд end-of-run флоу: по окончании забега золото и тряпки × `TIERS[tier].rewardMult` уходят в мету через новые ops в `meta.js`; самоцветы/предметы — без множителя (зеркало `bank_run_results`). UI: экран итогов забега с итоговой наградой.
- UI мета-меню (инвентарь/реролл/разбор/дерево) — только применение `equippedItems` на старте; панель «Бонусы героя» не портирована → пометить «не порт»
- `current_difficulty` (косметика HUD) и дебаг-стрелка к элите — в JS нет; HUD-индикатор сложности: добавить подпись тира на стартовом экране/в HUD (дёшево), стрелку — «не порт»

## Шаг 4. Правки и тесты

Дрейфы из шагов 1–2 правим в JS (ядро не трогаем); каждое исправление — с зеркальным тестом в `webapp/tests/`. Банкинг — тесты в `vs_meta.test.js` (множитель по тирам, самоцветы без множителя, миграция блоба).

## Шаг 5. Критерии приёмки

- `python -m pytest tests/ -q` — зелёный, изменений ядра нет
- `npx.cmd vitest run` в `webapp` — зелёный, включая новый паритет-тест и тесты банкинга
- Отчёт: таблица «система → совпадает / исправлено / не портировано»
