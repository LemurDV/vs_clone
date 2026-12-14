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

# Половина максимального размера врага - запас для broad-phase запросов сетки
ENEMY_HALF_SIZE_MARGIN = 24
