# Настройки игрока
PLAYER_SPEED = 2
MAGNET_RADIUS = 50
PLAYER_HEALTH = 100
MAGNET_RADIUS_MULTIPLIER = 50
CRITICAL_CHANCE_MULTIPLIER = 0.05  # прибавка к шансу крита за апгрейд
CRITICAL_DAMAGE_MULTIPLIER = 0.1  # прибавка к множителю крит-урона за апгрейд
VAMPIRE_MULTIPLIER = 1  # прибавка к вампиризму за апгрейд (HP за врага)
# Прибавка к множителю опыта за апгрейд. Для тестов 1.0,
# целевой баланс ~0.1-0.2
EXP_BOOST_MULTIPLIER = 1.0
# Быстрофикс темпа: вся мультипликативная кривая сдвигается вниз,
# целевое решение - плоский ранний этап уровней
BASE_EXPERIENCE = 50
EXPERIENCE_MULTIPLIER = 1.15
# Доля максимального HP, восстанавливаемая при повышении уровня
LEVEL_UP_HEAL_PERCENT = 0.25
# Интервал тика регенерации, мс (Ускоренный метаболизм делит вдвое)
REGEN_INTERVAL_MS = 5_000
WEAPON_SIZE_MULTIPLIER = 1.15  # прибавка размера оружия за апгрейд (+15%)

# Пассивка «Скорострельность»: −3% кулдаунов оружия за уровень
PASSIVE_COOLDOWN_REDUCTION = 0.03
# Пассивка «Боезапас»: +1 снаряд за уровень (макс. 2 уровня)
PASSIVE_BONUS_PROJECTILE = 1

# Слоты прокачки (всегда 6/6)
MAX_WEAPONS = 6
MAX_PASSIVES = 6
PASSIVE_MAX_LEVEL = 5
