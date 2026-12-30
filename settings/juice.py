"""Константы джус-пакета: частицы, флэши, тряска, хитстоп, серии.

Мастер-выключатель JUICE_ENABLED гасит все эффекты разом (тесты,
отладка производительности). Отдельные константы - тюнинг ощущений.
"""

# Мастер-выключатель: False - весь джус выключен
JUICE_ENABLED = True

# --- Частицы ---

# Жёсткий кап частиц в системе (защита FPS при массовых зачистках)
PARTICLE_MAX_COUNT = 300

# Смерть врага: брызги цвета типа моба
DEATH_BURST_COUNT = 8
DEATH_BURST_SPEED_MIN = 1.0
DEATH_BURST_SPEED_MAX = 3.5
DEATH_BURST_LIFETIME_MS = 450
DEATH_BURST_SIZE = 3

# Смерть элиты: брызг больше и жирнее
ELITE_DEATH_BURST_COUNT = 24
ELITE_DEATH_BURST_SIZE = 5

# Взрыв сферы силы: огненный бёрст в точке подбора
BOMB_BURST_COUNT = 30
BOMB_BURST_SPEED_MAX = 5.0
BOMB_BURST_LIFETIME_MS = 500
BOMB_BURST_SIZE = 5

# Попадание: короткая искра у точки урона
HIT_SPARK_COUNT = 2
HIT_SPARK_SPEED_MIN = 0.5
HIT_SPARK_SPEED_MAX = 2.0
HIT_SPARK_LIFETIME_MS = 200
HIT_SPARK_SIZE = 2

# Подбор золота/хила: мини-вспышка над лутом
PICKUP_SPARK_COUNT = 3
PICKUP_SPARK_SPEED_MIN = 0.5
PICKUP_SPARK_SPEED_MAX = 1.5
PICKUP_SPARK_LIFETIME_MS = 250
PICKUP_SPARK_SIZE = 2

# Левелап: кольцо частиц вокруг героя
LEVEL_UP_RING_COUNT = 16
LEVEL_UP_RING_SPEED = 2.5
LEVEL_UP_RING_LIFETIME_MS = 500
LEVEL_UP_RING_SIZE = 3

# --- Кольца-волны (AoE-пульсы) ---

# Сколько волн может жить одновременно (пульсы редки, кап с запасом)
WAVE_MAX_COUNT = 8
# Длительность жизни одной волны (рост и растворение)
PULSE_WAVE_DURATION_MS = 450

# --- Хит-флэш врага ---

# Длительность вспышки белым при получении урона
HIT_FLASH_DURATION_MS = 70

# --- Тряска камеры ---

# Интенсивности (макс. смещение в пикселях) и длительности (мс)
SHAKE_CRIT_INTENSITY = 2
SHAKE_CRIT_DURATION_MS = 90
SHAKE_ELITE_DEATH_INTENSITY = 5
SHAKE_ELITE_DEATH_DURATION_MS = 220
SHAKE_PLAYER_DAMAGE_INTENSITY = 4
SHAKE_PLAYER_DAMAGE_DURATION_MS = 180
SHAKE_BOMB_INTENSITY = 8
SHAKE_BOMB_DURATION_MS = 300

# --- Хитстоп ---

# Микро-заморозка игры при смерти элиты
HITSTOP_ELITE_DEATH_MS = 70
# При взрыве сферы силы
HITSTOP_BOMB_MS = 90

# --- Киллстрик (серия убийств) ---

# Окно серии: убийства чаще этого интервала продлевают серию
KILL_STREAK_WINDOW_MS = 2000
# Первая плашка серии и шаг между следующими
KILL_STREAK_FIRST = 5
KILL_STREAK_STEP = 10
# Цвета плашки по мере роста серии (белый -> жёлтый -> оранжевый)
KILL_STREAK_COLORS = [(255, 255, 255), (255, 220, 80), (255, 140, 40)]
