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
}

LEGENDARY_POWER_IDS = set(LEGENDARY_POWERS)

# Пулы легендарок по слотам: слот → [id эффектов] - какие эффекты
# могут качнуться на предмете этого слота
LEGENDARY_POWER_POOLS: dict[str, list[str]] = {}
for _power in LEGENDARY_POWERS.values():
    LEGENDARY_POWER_POOLS.setdefault(_power.slot_id, []).append(_power.id)

# Шанс, что оранжевый предмет качнёт легендарный аффикс
LEGENDARY_POWER_CHANCE = 0.1

# Максимум легендарных эффектов на одного героя
MAX_LEGENDARY_POWERS = 2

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

# Отладка: спавн легендарки по клавише G (только на время разработки)
DEBUG_LEGENDARY_SPAWN = True
