# Сферы силы (дроп с врагов, временные баффы) — план реализации

**Goal:** новые подбираемые предметы — **сферы**, выпадающие с врагов. Два
вида: мгновенные в стиле VS (магнетизм — притянуть весь лут на карте; бомба —
большой урон всем вокруг) и временные баффы в стиле D3-пилонов (сила: ×2 урон;
ярость: ×2 скорость атаки; скорость: +30% передвижения), длительность 30с.
Баффы не стакаются — повторный подбор обновляет таймер.

**Architecture:** новая подсистема баффов — `systems/buff_manager.py`
(`BuffManager` у игрока, по образцу дотов в `EffectManager`: таймеры от
`game.game_time`, чтобы пауза меню улучшений не съедала длительность).
Множители баффов читаются через геттеры игрока в существующих choke-points:
урон — в `CollisionSystem.deal_damage` рядом с `legendary_damage_multiplier`,
кулдаун — в `Weapon.get_effective_cooldown` рядом с `cooldown_multiplier`
шлема, скорость — в `Player.handle_input`. Сферы — `entities/loot/power_orb.py`
(`PowerOrb(LootItem)`), реестр типов и константы — `settings/power_orbs.py`,
правила дропа — в `LootSystem`. HUD: уровень героя переносится к полоске HP,
строка «Врагов/Убито/Сложность» убирается, на её месте — индикаторы активных
баффов с таймером.

**Tech Stack:** Python 3.12 + Pygame, pytest, ruff.

**Testing:** verify after implement (без TDD-цикла).

**Spec:** настоящий документ (решения зафиксированы в «Ключевых решениях»).

## Ключевые решения

- **Пять сфер** (реестр `POWER_ORB_TYPES` в `settings/power_orbs.py`: id, имя,
  цвет, описание, длительность/множители):

  | id | Название | Эффект | Тип |
  |---|---|---|---|
  | `magnetism` | Сфера магнетизма | мгновенно: весь лут на карте (монеты, предметы, тряпки, гемы, зелья, сферы опыта) летит к герою | мгновенная |
  | `bomb` | Сфера взрыва | мгновенно: большой урон всем врагам в большом радиусе вокруг точки подбора | мгновенная |
  | `power` | Сфера силы | ×2 урон на 30с | бафф |
  | `haste` | Сфера ярости | ×2 скорость атаки (кулдаун ×0.5) на 30с | бафф |
  | `speed` | Сфера скорости | +30% скорость передвижения на 30с | бафф |

- **Система баффов:** `BuffManager` — активные баффы игрока, словарь
  «тип → Buff»; `activate(buff_type)` — если бафф уже активен, обновляет
  `end_time` (не стакается), иначе создаёт; `update(game_time)` — снимает
  истёкшие. Геттеры-множители: `damage_multiplier()`, `cooldown_multiplier()`,
  `speed_multiplier()` (без баффов — 1.0). Игрок владеет `self.buffs`,
  `BuffManager.update` вызывается из `Player.update`.
- **Choke-points множителей:**
  - урон: `CollisionSystem.deal_damage` — `damage *= player.buffs.damage_multiplier()`
    рядом с `legendary_damage_multiplier` (до крита). Доты тиков баффом НЕ
    усиливаются (вне скоупа, чтобы не лезть в `EffectManager`);
  - кулдаун: `Weapon.get_effective_cooldown` — произведение с
    `owner.cooldown_multiplier` (шлем) и баффом ярости;
  - скорость: `Player.handle_input` — `self.speed * buffs.speed_multiplier()`.
- **Мгновенные сферы:**
  - магнетизм: помечает весь лут (`loot_items` + `experience_orbs`) флагом
    `magnetized = True` — `LootItem.update` игнорирует радиус магнита и тянет
    к игроку до сбора;
  - бомба: урон = `BOMB_DAMAGE_PLAYER_RATIO × player.get_damage()` всем врагам
    в радиусе `BOMB_RADIUS` (spatial grid + точная проверка круга, как в
    `_enemies_near`); смерти идут через обычный `take_damage` (лут/киллы
    работают сами).
- **Дроп:** шанс с элиток по редкости (`POWER_ORB_ELITE_CHANCES` по `drop_key`),
  редкий шанс с обычных мобов (`POWER_ORB_DROP_CHANCE_NORMAL`), повышенный у
  мимиков (`POWER_ORB_MIMIC_CHANCE`). Тип сферы — равномерный выбор из
  реестра. Точка вставки — `LootSystem.drop_from_enemy` /
  `drop_from_elite` (константы в `settings/power_orbs.py`, экспорт через
  `settings/__init__.py`).
- **HUD:**
  - уровень героя переносится из левого столбца и приклеивается справа от
    HP («❤ 34/50  Ур. 7»);
  - строка `Врагов: N | Убито | Сложность` убирается совсем;
  - на её месте — индикаторы активных баффов: цветной квадратик сферы +
    имя + остаток секунд («Сила 12с»), столбиком сверху вниз; мгновенные
    сферы не показываются.
- **Спрайты:** плейсхолдеры — цветной круг с первой буквой (рисование
  `pygame.draw.circle`), как у существующих дропов допустимы заглушки.
- **Отладка:** клавиша `O` в ране (`DEBUG_POWER_ORB`) кладёт по сфере каждого
  типа реестра под ноги герою (по образцу `G` для легендарок).
- **Числа не окончательные:** все значения — константы в
  `settings/power_orbs.py`, правятся без логики.

## Global Constraints

- Комментарии и строки — на русском, стиль существующих файлов
  (docstring-и, `dataclass(frozen=True)` для конфигов, проценты — дробные
  доли: 0.01 = 1%).
- Python 3.12; проверки: `.venv\Scripts\python.exe -m pytest tests/ -v`,
  `.venv\Scripts\python.exe -m ruff check .`.
- Существующее поведение не меняется: без подобранных сфер множители
  ровно 1.0, дроп-шансы старого лута не трогаем.
- Длительность баффов считается от `game.game_time` (пауза меню улучшений
  не тратит время баффа).
- Коммиты запрещены (работа на игровой ветке пользователя).

## Review Focus

1. **Баффы не стакаются:** повторный подбор той же сферы продлевает таймер,
   но не умножает множитель. Тест в Task 1.
2. **Истечение:** после `duration` множитель возвращается в 1.0. Тест в Task 1.
3. **Пауза не ест бафф:** время баффа не тикает на паузе меню улучшений
   (таймер от `game.game_time`). Тест в Task 1.
4. **Магнетизм — весь лут:** помечаются и `loot_items`, и `experience_orbs`;
   после подбора предмет удаляется как обычно. Тест в Task 2.
5. **Бомба через общий пайплайн урона:** враги умирают через `take_damage`
   (лут, `enemies_killed`, легендарные хуки убийств срабатывают как обычно),
   мёртвые враги урона не получают. Тест в Task 2.
6. **Дроп не ломает старый лут:** старые шансы/таблицы не изменились, сфера —
   доп. бросок. Тест в Task 2.

---

### Task 1: Система баффов — `BuffManager` + множители в choke-points

**Files:**
- Create: `systems/buff_manager.py`, `settings/power_orbs.py`
- Modify: `settings/__init__.py` (экспорт), `entities/player.py` (владение
  менеджером, апдейт), `systems/collision_system.py` (множитель урона),
  `weapons/weapon.py` (множитель кулдауна), `entities/player.py::handle_input`
  (множитель скорости)
- Test: `tests/test_buff_manager.py`

**Interfaces:**
- Produces: `settings/power_orbs.py` — реестр `POWER_ORB_TYPES`
  (`PowerOrbType`: frozen dataclass — id, name, color, description,
  `duration_ms` (0 у мгновенных), `damage_multiplier`, `cooldown_multiplier`,
  `speed_multiplier`) и константы `POWER_BUFF_DURATION_MS = 30_000`,
  `POWER_DAMAGE_MULTIPLIER = 2.0`, `POWER_HASTE_COOLDOWN_MULTIPLIER = 0.5`,
  `POWER_SPEED_MULTIPLIER = 1.3`, `BOMB_RADIUS`, `BOMB_DAMAGE_PLAYER_RATIO`;
  `systems/buff_manager.py` — `BuffManager`: `activate(buff_type, game_time)`,
  `update(game_time)`, геттеры `damage_multiplier()` /
  `cooldown_multiplier()` / `speed_multiplier()`, `active` (список активных
  баффов с остатком времени для HUD).
- Consumes: множители читают `CollisionSystem.deal_damage`
  (`collision_system.py:149`), `Weapon.get_effective_cooldown`
  (`weapon.py:116-124`), `Player.handle_input` (`player.py:130-149`).

Steps:
- [ ] Step 1: `settings/power_orbs.py` — реестр 5 сфер + константы; экспорт.
- [ ] Step 2: `BuffManager` (activate обновляет таймер, update снимает
  истёкшие, геттеры-множители).
- [ ] Step 3: Интеграция: `player.buffs`, вызов `update` из `Player.update`,
  множители в трёх choke-points.
- [ ] Step 4: Тесты: без баффов множители 1.0; активация даёт множитель;
  повторная активация продлевает, но не стакает; истечение возвращает 1.0;
  таймер на `game_time` (пауза не тратит); урон оружия/кулдаун/скорость
  реально меняются через choke-points.
- [ ] Step 5: Verify — полный `pytest tests/ -v` PASS; ruff.

### Task 2: Сферы как лут — `PowerOrb`, дроп, мгновенные эффекты

**Files:**
- Create: `entities/loot/power_orb.py`
- Modify: `systems/loot_system.py` (правила дропа), `entities/loot/loot_item.py`
  (флаг `magnetized`), `settings/loot.py` или `settings/power_orbs.py`
  (шансы), `game.py` (отладочный спавн `O`), `entities/player.py`
  (применение мгновенных сфер)
- Test: `tests/test_power_orbs.py`

**Interfaces:**
- Consumes: `LootItem` (apply/update), `LootSystem.drop_from_enemy` /
  `drop_from_elite`, `game.loot_items` + `game.experience_orbs`,
  `enemy_manager.spatial_grid` (бомба).
- Produces: `PowerOrb(x, y, orb_id)` — подбор вызывает
  `player.buffs.activate(...)` для баффов или мгновенный эффект
  (магнетизм: пометить весь лут; бомба: урон по кругу через
  `take_damage`); шансы дропа: `POWER_ORB_ELITE_CHANCES` (по `drop_key`),
  `POWER_ORB_DROP_CHANCE_NORMAL`, `POWER_ORB_MIMIC_CHANCE`;
  `DEBUG_POWER_ORB` (клавиша `O`).

Steps:
- [ ] Step 1: `PowerOrb` — спрайт-заглушка (цветной круг), `apply` со
  switch по типу; флаг `magnetized` в `LootItem` + учёт в `update`.
- [ ] Step 2: Дроп в `LootSystem`: доп. бросок с обычных мобов / элиток /
  мимиков, равномерный выбор типа.
- [ ] Step 3: Мгновенные эффекты: магнетизм (оба списка лута), бомба
  (grid + точный круг, урон от `player.get_damage()`).
- [ ] Step 4: Отладочный спавн `O` в `game.py`.
- [ ] Step 5: Тесты: дроп-шансы (элитка/моб/мимик, monkeypatch random);
  бафф-сферы активируют правильные баффы; магнетизм собирает лут с обоих
  списков; бомба убивает в радиусе и даёт лут/киллы, мёртвых не трогает;
  старый дроп не изменился.
- [ ] Step 6: Verify — полный `pytest tests/ -v` PASS; ruff.

### Task 3: HUD — уровень у HP, индикаторы баффов

**Files:**
- Modify: `ui/base_hud.py`
- Test: `tests/test_hud_buffs.py` (отрисовка — smoke через dummy-экран;
  логика остатка секунд — чистыми функциями)

**Interfaces:**
- Consumes: `BuffManager.active` (Task 1), `POWER_ORB_TYPES` (цвета/имена).
- Produces: `draw_player_stats` — HP + уровень рядом; удалён
  `draw_enemy_stats` (строка «Врагов/Убито/Сложность»); новый
  `draw_active_buffs` — индикаторы на месте старой строки (10, 70):
  цветной квадрат + «Сила 12с», отсортированы по остатку времени.

Steps:
- [ ] Step 1: Перенос уровня к полоске HP, удаление строки статистики врагов.
- [ ] Step 2: Индикаторы активных баффов с таймером (остаток секунд из
  `BuffManager.active`).
- [ ] Step 3: Тесты: активные баффы дают строки с именем и остатком секунд;
  без баффов — ничего не рисуется; уровень отображается рядом с HP
  (текст собран).
- [ ] Step 4: Verify — полный `pytest tests/ -v` PASS; ruff.

### Task 4: Финал

- [ ] `.venv\Scripts\python.exe -m pytest tests/ -v` и `ruff check .` — всё зелёное.
- [ ] Ручной смоук пользователем: сферы падают с элиток/мобов, баффы видны
  в HUD и истекают, магнетизм стягивает весь лут, бомба выкашивает толпу,
  пауза меню улучшений не тратит время баффа.

### Отдельная итерация (вне скоупа): webapp-порт

- Сферы и баффы в `webapp/run.js` + `logic.js`, паритет через
  `tools/dump_constants.py` → `webapp/parity.json`, bump версий.
