from dataclasses import dataclass


@dataclass(frozen=True)
class LegendaryPower:
    """Легендарный аффикс предмета: фиксированный уникальный эффект.

    Качается только на оранжевых предметах «своего» слота, без ролла
    значения - числа задаются константами ниже. Поведение реализуется
    в хуках Player/статусов ветками по id (см. план легендарок).
    """

    id: str
    name: str
    description: str
    slot_id: str
    # Микро-описание для UI кубиков предмета (однострочное)
    short: str = ""


# Реестр легендарных эффектов: при расширении новые эффекты
# закрепляются за слотами (по 2 на слот), повторов не возникает
LEGENDARY_POWERS = {
    "giant_hunter": LegendaryPower(
        id="giant_hunter",
        name="Охотник на гигантов",
        description="x2 урона по элиткам и боссам, x0.7 по обычным мобам",
        slot_id="weapon",
        short="элитки x2, мобы x0.7",
    ),
    "double_tick": LegendaryPower(
        id="double_tick",
        name="Двойной тик",
        description="Урон тиков яда, огня и кровотечения удваивается",
        slot_id="weapon",
        short="тики дотов x2",
    ),
    "snowball": LegendaryPower(
        id="snowball",
        name="Снежный ком",
        description=(
            "+0.5% урона за каждое убийство в ране; "
            "сбрасывается при получении урона"
        ),
        slot_id="helmet",
        short="+0.5% урона за килл",
    ),
    "phoenix": LegendaryPower(
        id="phoenix",
        name="Феникс",
        description=(
            "Раз в ран: смертельный удар взрывает врагов вокруг, "
            "исцеляет до половины HP и даёт 3 сек неуязвимости"
        ),
        slot_id="body",
        short="1 ревив за ран",
    ),
    "gold_heal": LegendaryPower(
        id="gold_heal",
        name="Золотое здоровье",
        description="Каждая подобранная монета восстанавливает 1 HP",
        slot_id="body",
        short="1 монета = 1 HP",
    ),
    "gold_magnate": LegendaryPower(
        id="gold_magnate",
        name="Двойная жила",
        description="Враги бросают вдвое больше золота",
        slot_id="body",
        short="золото x2",
    ),
    "glass_cannon": LegendaryPower(
        id="glass_cannon",
        name="Стеклянная пушка",
        description="+50% урона, но -30% макс. HP",
        slot_id="gloves",
        short="+50% урон, -30% HP",
    ),
    "life_pulse": LegendaryPower(
        id="life_pulse",
        name="Пульс жизни",
        description=(
            "Каждое восстановление HP наносит урон врагам вокруг "
            "= 200% от восстановленного"
        ),
        slot_id="bracers",
        short="лечение = 200% урона",
    ),
    "regen_haste": LegendaryPower(
        id="regen_haste",
        name="Ускоренный метаболизм",
        description="Регенерация HP срабатывает вдвое чаще",
        slot_id="helmet",
        short="реген x2 чаще",
    ),
    "heal_might": LegendaryPower(
        id="heal_might",
        name="Живой источник",
        description="Всё восстановление HP увеличено на 50%",
        slot_id="shoulders",
        short="лечение +50%",
    ),
    "dot_nest": LegendaryPower(
        id="dot_nest",
        name="Гнездо",
        description="Яд, кровотечение и горение держат на 2 стака больше",
        slot_id="gloves",
        short="доты +2 стака",
    ),
    "corpse_burst": LegendaryPower(
        id="corpse_burst",
        name="Трупный взрыв",
        description="Враг, убитый дотом, взрывается ядом вокруг",
        slot_id="boots",
        short="убитый дотом взрывается",
    ),
    "overflow": LegendaryPower(
        id="overflow",
        name="Перелив",
        description=(
            "Избыточное лечение (сверх полного HP) взрывается "
            "уроном вокруг = 100% избыточного"
        ),
        slot_id="bracers",
        short="перелив = урон",
    ),
    "muscle_mass": LegendaryPower(
        id="muscle_mass",
        name="Гора мышц",
        description=(
            "Урон пульсов +3% за каждый пункт макс. HP "
            "сверх базовых"
        ),
        slot_id="legs",
        short="урон пульсов от max HP",
    ),
    "rotten_lungs": LegendaryPower(
        id="rotten_lungs",
        name="Гнилые лёгкие",
        description="Яд, кровотечение и огонь длятся вдвое дольше",
        slot_id="shoulders",
        short="доты x2 дольше",
    ),
    "toxic_shock": LegendaryPower(
        id="toxic_shock",
        name="Токсический шок",
        description=(
            "Набор последнего стака яда бьёт цель "
            "= 16 тиков яда мгновенно"
        ),
        slot_id="helmet",
        short="полный стак яда разряжается",
    ),
    "blood_drinker": LegendaryPower(
        id="blood_drinker",
        name="Кровопийца",
        description="Убитый с кровотечением лечит героя на 5 HP",
        slot_id="weapon",
        short="килл с кровотечением = 5 HP",
    ),
}

LEGENDARY_POWER_IDS = set(LEGENDARY_POWERS)

# Пулы легендарок по слотам: слот → [id эффектов] - какие эффекты
# могут качнуться на предмете этого слота
LEGENDARY_POWER_POOLS: dict[str, list[str]] = {}
for _power in LEGENDARY_POWERS.values():
    LEGENDARY_POWER_POOLS.setdefault(_power.slot_id, []).append(_power.id)

# Шанс, что оранжевый предмет качнёт легендарный аффикс
LEGENDARY_POWER_CHANCE = 0.1

# Лимита по количеству легендарок на героя нет (как в D3): носи
# свойства на всех предметах. Единственное правило - свойство
# уникально: один и тот же эффект не надевается дважды (проверка
# в MetaSave.equip_item). Сегодня гарантировано и привязкой эффектов
# к слотам, но остаётся правилом на будущее.

# --- Числа эффектов (константы для хуков в коде) ---

# Охотник на гигантов
GIANT_HUNTER_ELITE_MULTIPLIER = 2.0
GIANT_HUNTER_MOB_MULTIPLIER = 0.7

# Двойной тик
DOT_TICK_MULTIPLIER = 2.0

# Двойная жила
GOLD_MAGNATE_MULTIPLIER = 2.0

# Снежный ком: прибавка урона за килл (доля), кап множителя
SNOWBALL_DAMAGE_PER_KILL = 0.005
SNOWBALL_CAP = 2.0

# Феникс
PHOENIX_EXPLOSION_DAMAGE = 60
PHOENIX_EXPLOSION_RADIUS = 150  # px вокруг игрока
PHOENIX_INVULN_MS = 3000
PHOENIX_HEAL_RATIO = 0.5

# Стеклянная пушка
GLASS_CANNON_DAMAGE_MULTIPLIER = 1.5
GLASS_CANNON_HEALTH_RATIO = 0.7  # от max HP остаётся 70%

# --- Билдовые легендарки (см. plans/2026-12-28-build-archetypes.md) ---

# Пульс жизни: урон = доля восстановленного HP, радиус вокруг игрока,
# кап частоты пульса (лечение чаще капа копится в аккумуляторе)
HEAL_PULSE_RATIO = 2.0
HEAL_PULSE_RADIUS = 150
HEAL_PULSE_COOLDOWN_MS = 500

# Ускоренный метаболизм: интервал регена делится на этот делитель
REGEN_HASTE_DIVISOR = 2

# Живой источник: множитель всего входящего лечения
HEAL_MIGHT_MULTIPLIER = 1.5

# Гнездо: дополнительные стаки всех дотов сверх канонического капа
DOT_NEST_EXTRA_STACKS = 2

# Трупный взрыв: убитый дотом взрывается уроном по кругу
CORPSE_BURST_DAMAGE = 40
CORPSE_BURST_RADIUS = 100

# Перелив: избыточное лечение взрывается уроном (аккумулятор от флуда)
OVERFLOW_RATIO = 1.0
OVERFLOW_RADIUS = 150
OVERFLOW_COOLDOWN_MS = 500

# Гора мышц: множитель пульсов за каждый пункт max HP сверх базовых
MUSCLE_DAMAGE_PER_HP = 0.03

# Гнилые лёгкие: множитель длительности яда, кровотечения и горения
ROTTEN_LUNGS_DURATION_MULTIPLIER = 2.0

# Токсический шок: мгновенный удар при полном стаке яда = база x N тиков
TOXIC_SHOCK_TICKS = 16

# Кровопийца: лечение за убийство врага с кровотечением
BLOOD_DRINKER_HEAL = 5

# Отладка: спавн легендарки по клавише G (только на время разработки)
DEBUG_LEGENDARY_SPAWN = True
