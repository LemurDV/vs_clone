# D3-стиль экипировка с аффиксами — план реализации

**Goal:** предметы выпадают из врагов с рандомными аффиксами (состав пула по слоту, величина ролла по редкости), живут в мини-инвентаре между ранами, надеваются по слотам на героя; старая проточка слотов тряпками демонтируется (реролл — следующая итерация).

**Architecture:** данные предметов — константы в `settings/items.py`; модель и ролл — `meta/items.py`; персист и надевание — `MetaSave`; применение статов — `meta/tree.py` вместо прокачки слотов; дроп — `LootSystem` + новая сущность `EquipmentDrop`; UI мини-инвентаря по образцу `ui/equipment_menu.py`.

**Tech Stack:** Python 3.12 + Pygame, pytest, ruff.

**Testing:** verify after implement (без TDD-цикла).

**Spec:** настоящий документ (решения зафиксированы в «Ключевых решениях»).

## Ключевые решения

- **Редкости** (`settings/items.py`): `white / blue / purple / orange`, аффиксов 1 / 2 / 3 / 4.
- **Пулы аффиксов по слотам** (стартовые, потом подправим):

| Слот | Пул |
|---|---|
| gloves | `base_damage`, `crit_chance`, `crit_damage` |
| body | `base_damage`, `max_health` |
| weapon | `base_damage`, `crit_chance` |
| helmet | `cooldown`, `max_health` |
| shoulders | `attack_size`, `speed` |
| bracers | `crit_damage`, `crit_chance` |
| boots | `speed`, `max_health` |
| legs | `speed`, `max_health` |

- **Диапазоны роллов** — пересекающиеся; проценты — дробные (как в текущем коде: `crit_chance` 0.01–0.02 у белого). Значения в `settings/items.py`, правятся без кода. Ориентиры:
  - `base_damage` (points): white (1,3), blue (2,5), purple (3,7), orange (5,9)
  - `max_health` (points): white (5,10), blue (8,15), purple (12,25), orange (20,35)
  - `crit_chance` (fraction): white (0.01,0.02), blue (0.02,0.03), purple (0.03,0.04), orange (0.04,0.06)
  - `crit_damage` (fraction): white (0.05,0.10), blue (0.10,0.15), purple (0.15,0.20), orange (0.20,0.30)
  - `attack_size` (fraction): white (0.02,0.04), blue (0.04,0.06), purple (0.06,0.09), orange (0.09,0.12)
  - `cooldown` (fraction, применяется отрицательно как старый helmet per_level=-0.015): те же диапазоны, что attack_size
  - `speed` (points): white (0.05,0.1), blue (0.1,0.15), purple (0.15,0.2), orange (0.2,0.3)
- **Ролл:** `roll_item(slot_id, rarity) -> Item` — N уникальных статов из пула слота, каждый роллится из диапазона своей редкости.
- **Дроп:** обычные мобы — шанс ~2% (90% белый / 10% синий); элитки: rare 15% (синий 85% / фиолет 15%), epic 35% (фиолет 70% / оранж 30%), legendary 60% (оранж 60% / фиолет 40%). Слот случайный.
- **Хранение:** `MetaSave.inventory` — общий пул; `MetaSave.item_equipped[character_id][slot_id]` — надетое на героя. Подобранное за ран копится в `player.run_inventory`, в конце рана — `meta.bank_items(...)`.
- **Статы:** аффиксы применяются в `meta/tree.py` вместо `apply_equipment_stats` — тот же свитч по статам игрока (`max_health`, `crit_chance`, `base_damage`, `attack_size`, `crit_damage`, `speed`, `cooldown`).
- **Разбор (сальваж) — итерация 2:** `SALVAGE_REWARDS` в `settings/items.py` (белый → 1 белая, синий → 2 синих, фиолет → 2 фиолетовых, оранж → 2 оранжевых тряпки; белый цвет — новый материал `scraps_common`); `MetaSave.salvage_item(uid)` — только из пула (надетое не разбирается); разбор — в отдельном меню `SalvageMenu` (кнопка «Разбор» в инвентаре, клик по ряду = разбор). Инвентарь упрощён: клик по предмету пула = надеть, клик по занятому слоту = снять (панель действий удалена — наложение текста на ряды пула). Реролл — итерация 3: `REROLL_COST` в `settings/items.py` (белый 2, синий 3, фиолет 4, оранж 5 тряпок своего цвета); `MetaSave.reroll_item(uid)` — слот/редкость/uid сохраняются, аффиксы выпадают заново, только из пула; меню `RerollMenu` (кнопка «Реролл» в инвентаре), клик по ряду = реролл.

**Вебапп (итерация 4):** система предметов портирована в `webapp/` (logic.js — данные и роллы, meta.js — модель/операции/миграция блоба v3→v4, run.js — аффиксы на старте и дроп, scene.js — рисование дропа, index.html — лента). Старые уровни слотов из блоба v3 сбрасываются без компенсаций; версии импортов bump: logic v7, meta v5, run v10. UI инвентаря/разбора/реролла — вне скоупа webapp (живёт в репо бота-хоста).

## Баланс и актуальные механики (справка для агентов)

Актуальные значения всегда в `settings/items.py` (`AFFIX_RANGES`, `AFFIX_POOLS`, `REROLL_COST`) — таблицы ниже фиксируют **замысел баланса**, при правке диапазонов обновлять и их. Пулы слотов в документе выше — стартовые; финальные см. `AFFIX_POOLS`.

- **Порядок отображения статов** — `STAT_ORDER` в `settings/items.py` (урон → КШ → КУ → вампиризм → HP → размер → скорость → откат → реген). Сортируется только при выводе (все меню + «Бонусы героя»), данные сейва не сортируются.
- **Реролл — 1-в-1 как в D3:** `MetaSave.reroll_affix(uid, stat_id)`; первый реролл зачаровывает **слот** (`Item.enchanted` — стат этого слота после реролла), остальные N-1 аффиксов заперты навсегда; зачарованный крутится многократно за `REROLL_COST` редкости. Новый стат обязан не совпадать с прочими аффиксами предмета. Меню двухшаговое: предмет → аффикс; запертые показываются серыми («запечатан навсегда»). Зеркало — `webapp/meta.js rerollAffixOp` + `webapp/logic.js rollSingleAffix`.

**Полный оранжевый сет (легендарка во всех 8 слотах):** «средний» = середина диапазона ролла × число слотов (матожидание без везения). Крит-цель заложена как «средний сет ≈ 36% КШ / 70% КУ» (1:2).

| Стат | Слоты (N) | На 1 аффикс | Максимум | ~Средний сет |
|---|---|---|---|---|
| Урон | оружие, перчатки (2) | 6–9 | +18 | +15 |
| Шанс крита | оружие, перчатки, наручи (3) | 10–14% | +42% | +36% |
| Крит. урон | оружие, перчатки, наручи (3) | 20–27% | +81% | +70% |
| Вампиризм | оружие (1) | 2 | +2 | +2 |
| Размер атак | оружие, наручи, плечи (3) | 9–12% | +36% | +31% |
| Макс. HP | тело, ноги, ботинки (3) | 20–35 | +105 | +82 |
| Скорость | ноги, ботинки (2) | 20–30% | +60% | +50% |
| Откат оружия | шлем, плечи (2) | 9–12% | −24% | −21% |
| Реген HP | шлем, тело, ноги (3) | 2–4 | +12 | +9 |

Множитель крита: средний сет ≈ ×1.25 (1 + 0.36×0.70), гранд ≈ ×1.34 (1 + 0.42×0.81). Урон и полный крит-пак слотами не совмещаются: урон живёт только в оружии/перчатках — слоты делятся между уроном, критами и утилитой.

## Global Constraints

- Комментарии и строки — на русском, стиль существующих файлов (docstring-и, `dataclass(frozen=True)`).
- Python 3.12; проверки: `.venv\Scripts\python.exe -m pytest tests/ -v`, `.venv\Scripts\python.exe -m ruff check .`
- Проценты статов — дробные доли (0.01 = 1%), как в существующем коде.
- Коммиты запрещены (работа на игровой ветке пользователя).

## Review Focus

1. **Старые сейвы:** `meta_save.json` с ключом `equipment` (уровни слотов) должен грузиться без краша — старый ключ игнорируется. Тест в Task 3.
2. **Один предмет — один слот-тип:** предмет перчаток нельзя надеть в шлем. Тест в Task 3.
3. **Дробные проценты:** роллы внутри заданных диапазонов, верхняя граница оранжа не улетает. Тест в Task 2.
4. **Дроп не ломает таблицу элиток:** ключи таблиц расширяются без правки логики. Тест в Task 6.
5. **Пустой инвентарь у нового героя:** меню и `apply_item_affixes` работают без предметов. Тесты в Task 4/5.

---

### Task 1: Данные — `settings/items.py`

**Files:**
- Create: `settings/items.py`
- Modify: `settings/__init__.py` (экспорт новых констант)

**Interfaces:**
- Produces: `ITEM_RARITIES` (список `ItemRarity(id, name, color, affix_count)`; id: white/blue/purple/orange, affix_count 1/2/3/4), `ITEM_RARITY_IDS`, `AFFIX_POOLS` (slot_id → [stat_id]), `AFFIX_STAT_NAMES` (stat_id → (name, short)), `AFFIX_RANGES` (stat_id → rarity_id → (min, max)), `EQUIPMENT_DROP_CHANCE: float`, `NORMAL_ITEM_RARITY_WEIGHTS`, `ELITE_ITEM_DROPS` (drop_key → (chance, {rarity_id: weight})).

Steps:
- [ ] Step 1: Реализовать константы по «Ключевым решениям», стиль как в `settings/equipment.py`.
- [ ] Step 2: Verify — `ruff check .` + полный pytest зелёный.
- [ ] Step 3: Коммит пропущен (запрещён пользователем).

### Task 2: Модель предмета — `meta/items.py`

**Files:**
- Create: `meta/items.py`, `tests/test_items.py`

**Interfaces:**
- Consumes: константы Task 1.
- Produces: `ItemAffix(stat_id: str, value: float)`, `Item(uid: int, slot_id: str, rarity: str, affixes: tuple[ItemAffix, ...])` (frozen dataclasses), `roll_item(slot_id: str, rarity: str, uid: int | None = None) -> Item` (uid генерируется, если None), `item_to_dict(item) -> dict`, `item_from_dict(data) -> Item`, `ITEM_STAT_APPLY` не здесь (Task 5).

Steps:
- [ ] Step 1: Реализовать модель и ролл; uid — счётчик/uuid int.
- [ ] Step 2: Тесты `tests/test_items.py`: количество аффиксов по редкости; уникальность stat_id внутри предмета; границы диапазонов для всех статов и редкостей (ролл много раз, min>=нижняя, max<=верхняя); roundtrip `item_to_dict/item_from_dict`; `roll_item` бросает KeyError на неизвестный слот/редкость.
- [ ] Step 3: Verify — `.venv\Scripts\python.exe -m pytest tests/test_items.py -v` PASS; ruff.
- [ ] Step 4: Коммит пропущен.

### Task 3: Персист в MetaSave

**Files:**
- Modify: `meta/save.py`, `tests/test_items.py`

**Interfaces:**
- Consumes: `Item`, `item_to_dict`, `item_from_dict` (Task 2); `EQUIPMENT_SLOT_IDS`, справочники Task 1.
- Produces: `MetaSave.inventory: list[Item]`, `MetaSave.item_equipped: dict[str, dict[str, Item]]`, `bank_items(items: list[Item])`, `equip_item(character_id: str, uid: int) -> bool`, `unequip_item(character_id: str, slot_id: str) -> bool`, `equipped_item(character_id, slot_id) -> Item | None`.

Steps:
- [ ] Step 1: Реализовать поля, `_load_inventory/_load_equipped_items` (валидация слота/редкости/статов; старый ключ `equipment` уровней игнорируется без краша), `bank_items`, `equip_item` (свап: прежний предмет слота возвращается в пул; предмет должен быть из пула и подходящего слота), `unequip_item`; сериализация в `save()`.
- [ ] Step 2: Тесты: bank + save/load roundtrip; equip/swap/unequip; предмет не того слота — отказ; старый JSON с `equipment`-уровнями грузится без ошибки.
- [ ] Step 3: Verify — pytest tests/test_items.py PASS; ruff.
- [ ] Step 4: Коммит пропущен.

### Task 4: Мини-инвентарь (UI)

**Files:**
- Create: `ui/inventory_menu.py`
- Modify: `ui/improvements_menu.py` (открывает InventoryMenu вместо EquipmentMenu), `tests/test_gem_socket.py` (хост тестов сокетов)

**Interfaces:**
- Consumes: `MetaSave` API Task 3; паттерны `ui/equipment_menu.py` и `ui/button_menu.py`.
- Produces: `InventoryMenu(meta_save)`, `run() -> bool` (True = продолжить, False = выйти из приложения — как EquipmentMenu).

Steps:
- [ ] Step 1: Реализовать меню: выбор героя, сетка 8 слотов с надетым предметом и аффиксами в цвете редкости, список пула инвентаря; клик по предмету пула — надеть (свап), клик по надетому — снять; ESC — назад.
- [ ] Step 2: Тесты: постройка/отрисовка, надевание со свапом, снятие, переключение героя (паттерны test_equipment.py).
- [ ] Step 3: Verify — pytest tests/test_gem_socket.py + тесты меню PASS; ruff.
- [ ] Step 4: Коммит пропущен.

### Task 5: Демонтаж проточки + применение аффиксов

**Files:**
- Modify: `meta/tree.py` (`apply_equipment_stats` → `apply_item_affixes(meta_save, game)`), `meta/equipment.py`, `meta/save.py`, `settings/equipment.py`
- Delete: `ui/equipment_menu.py`
- Test: `tests/test_equipment.py` → переработать в `tests/test_item_stats.py`

**Interfaces:**
- Consumes: `MetaSave.item_equipped` (Task 3), `AFFIX_POOLS`-стат-идентификаторы (Task 1).
- Produces: `apply_item_affixes(meta_save, game)` — применяется в конце `apply_meta_upgrades`; свитч по stat_id копирует старый (max_health/crit_chance/base_damage/attack_size/crit_damage/speed/cooldown).

Steps:
- [ ] Step 1: Заменить применение статов на аффиксы надетых предметов; удалить из `meta/equipment.py` `upgrade_cost`, `tier_for_level`, `EQUIPMENT_STATS`, `MAX_EQUIPMENT_LEVEL`, `LEVELS_PER_TIER`-зависимости (оставить слоты, тира-цвета, материалы); удалить старое API прокачки из `save.py` (`equipment_level`, `can_upgrade_equipment`, `upgrade_equipment`, `self.equipment`, `_load_equipment`); удалить `ui/equipment_menu.py`; почистить `settings/equipment.py` (оставить только используемое).
- [ ] Step 2: Переписать `tests/test_equipment.py` → `tests/test_item_stats.py`: аффиксы каждого стата применяются к игроку (HP, крит.шанс, крит.урон, урон, размер, скорость, кулдаун); пустые слоты — ничего.
- [ ] Step 3: Verify — полный `pytest tests/ -v` PASS; ruff.
- [ ] Step 4: Коммит пропущен.

### Task 6: Дроп предметов

**Files:**
- Create: `entities/loot/equipment_drop.py`
- Modify: `systems/loot_system.py`, `entities/player.py` (`run_inventory: list`), `main.py` (`meta.bank_items(game.player.run_inventory)` после `bank_gems`)
- Test: `tests/test_item_drops.py`

**Interfaces:**
- Consumes: `roll_item` (Task 2), константы дропа (Task 1), `LootItem` ABC.
- Produces: `EquipmentDrop(x, y, item: Item)`; `LootSystem.try_drop_item(enemy, game, x, y)`.

Steps:
- [ ] Step 1: `EquipmentDrop`: магнит как у остальных, плейсхолдер-отрисовка (метка слота + рамка цвета редкости, спрайтов брони нет); `apply` → `player.run_inventory.append(item)` + `game.add_loot_notification("Перчатки [синие]", color)`.
- [ ] Step 2: Дроп в `LootSystem`: обычные мобы — `EQUIPMENT_DROP_CHANCE` + веса; элитки — `ELITE_ITEM_DROPS[drop_key]`; слот случайный; вызов в `drop_from_enemy`/`drop_from_elite`.
- [ ] Step 3: Тесты: дроп с обычного врага по шансу (монkeypatch random), маппинг редкости элитки → редкость предмета, pickup → `run_inventory` + нотификация, `main.py`-банкинг проверяется чтением функции (или тестом bank_items из Task 3).
- [ ] Step 4: Verify — полный `pytest tests/ -v` PASS; ruff.
- [ ] Step 5: Коммит пропущен.

### Task 7: Финал

- [ ] `.venv\Scripts\python.exe -m pytest tests/ -v` и `ruff check .` — всё зелёное.
- [ ] Ручной смоук пользователем: забег с дропом, меню инвентаря, статы в бою.
