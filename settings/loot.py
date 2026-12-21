# Лут и сферы опыта
EXPERIENCE_ORB_LIFETIME = 5000  # ms
EXP_ORB_RADIUS = 5
EXP_ORB_SPEED = 5

# Лут-фид в HUD (слева под статами): живёт вдвое дольше всплывающего
# текста над головой (2500 мс), чтобы успеть рассмотреть, что выпало
LOOT_NOTIFICATION_LIFETIME = 5000  # ms
LOOT_NOTIFICATION_MAX = 5  # максимум строк фида на экране

# Дроп элитных врагов: ключи совпадают с RarityProfile.drop_key.
# Опыт элиты уже учтён в её experience_value; задел под будущий лут -
# новые ключи (materials, gear и т.д.) добавляются сюда без правки логики.
# scraps - тряпки для прокачки брони, качество совпадает с редкостью элитки.
# Шанс и количество тряпок одинаковы для всех редкостей.
ELITE_DROP_TABLE = {
    "rare": {"coins": (3, 5), "potion": 1.0, "scraps": (1, 2), "scraps_chance": 0.7},
    "epic": {"coins": (8, 12), "potion": 1.0, "scraps": (1, 2), "scraps_chance": 0.7},
    "legendary": {"coins": (20, 30), "potion": 1.0, "scraps": (1, 2), "scraps_chance": 0.7},
}

# Мимик - сундук: золото сыплется чаще и жирнее, чем с обычных мобов
MIMIC_COIN_CHANCE = 0.5
MIMIC_COIN_VALUE_MULTIPLIER = 2
