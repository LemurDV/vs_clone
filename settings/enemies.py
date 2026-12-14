# Враги и спавн
ENEMY_SPEED = 2
SPAWN_RATE = 400  # ms
MAX_ENEMIES_ON_SCREEN = 150
BASE_ENEMIES_NUMBER = 100

# Спавн вокруг игрока за пределами экрана и деспавн ушедших далеко
SPAWN_MIN_DISTANCE = 460  # чуть больше половины ширины экрана
SPAWN_MAX_DISTANCE = 700
DESPAWN_DISTANCE = 1000

# Элитные враги (в стиле Diablo III): редкие, эпические, легендарные
ELITE_SPAWN_INTERVAL = 25_000  # ms между спавнами элит
ELITE_AGGRO_RADIUS = 200  # радиус агрессии элиты
ELITE_DESPAWN_DISTANCE = 2000  # элиты живут дольше обычных
ELITE_MAX_ON_MAP = 5

# Дальнобойные враги (стреляют только летучие мыши)
RANGED_ENEMY_EVERY = 10  # каждый N-й спавн - дальнобойный
RANGED_SHOOT_RANGE = 250  # дистанция стрельбы
RANGED_SHOOT_COOLDOWN = 1500  # ms между выстрелами
ENEMY_PROJECTILE_SPEED = 4  # px за кадр
ENEMY_PROJECTILE_MAX_DISTANCE = 600
ENEMY_PROJECTILE_LIFETIME = 3000  # ms

# Тиры сложности: каждые DIFFICULTY_TIER_INTERVAL мс мир становится злее -
# мобы жирнее, элитки редче, золото с элит обильнее
DIFFICULTY_TIER_INTERVAL = 120_000  # ms между тирами
DIFFICULTY_TIER_HEALTH_BONUS = 0.4  # разовый бамп множителя HP мобов за тир
DIFFICULTY_TIER_DAMAGE_BONUS = 0.2  # разовый бамп множителя урона за тир
ELITE_RARE_WEIGHT_DROP = 10  # вес редких элиток падает за тир
ELITE_EPIC_WEIGHT_RISE = 6  # вес эпических растёт за тир
ELITE_LEGENDARY_WEIGHT_RISE = 4  # вес легендарных растёт за тир
ELITE_COIN_BONUS_PER_TIER = 0.25  # +25% золота с элит за тир

# Половина максимального размера врага - запас для broad-phase запросов сетки
ENEMY_HALF_SIZE_MARGIN = 24
