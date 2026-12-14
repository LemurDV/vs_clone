# Враги и спавн
ENEMY_SPEED = 2
SPAWN_RATE = 1  # ms
MAX_ENEMIES_ON_SCREEN = 1000
BASE_ENEMIES_NUMBER = 100

# Спавн вокруг игрока за пределами экрана и деспавн ушедших далеко
SPAWN_MIN_DISTANCE = 460  # чуть больше половины ширины экрана
SPAWN_MAX_DISTANCE = 700
DESPAWN_DISTANCE = 1000

# Половина максимального размера врага - запас для broad-phase запросов сетки
ENEMY_HALF_SIZE_MARGIN = 24
