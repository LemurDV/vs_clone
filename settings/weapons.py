# Имена оружий - единый источник имён для оружий и апгрейдов
WEAPON_SCYTHE = "scythe"
WEAPON_MAGIC_BULLET = "magic_bullet"
WEAPON_RING_OF_FIRE = "ring_of_fire"
WEAPON_LIGHTNING_BALL = "lightning_ball"
WEAPON_LASER_BEAM = "laser_beam"
WEAPON_AXE = "axe"
WEAPON_KNIVES = "knives"
WEAPON_SPIKE_RING = "spike_ring"
WEAPON_FROST_AURA = "frost_aura"
WEAPON_RAILGUN = "railgun"

# Иконки оружий для UI
WEAPON_ICONS = {
    WEAPON_SCYTHE: "assets/upgrades/scythe.png",
    WEAPON_MAGIC_BULLET: "assets/upgrades/magic_bullet.png",
    WEAPON_RING_OF_FIRE: "assets/upgrades/aura.png",
    WEAPON_LIGHTNING_BALL: "assets/upgrades/ene_ball.png",
    WEAPON_LASER_BEAM: "assets/upgrades/laser_beam_1.png",
    WEAPON_AXE: "assets/upgrades/laser_beam_2.png",  # временная иконка
    WEAPON_KNIVES: "assets/upgrades/bleed.png",  # временная иконка
    WEAPON_SPIKE_RING: "assets/upgrades/spike_ring.png",
    WEAPON_FROST_AURA: "assets/upgrades/frost_aura.png",
    WEAPON_RAILGUN: "assets/upgrades/railgun.png",
}

# Настройки уровней оружий
RING_OF_FIRE_MULTIPLIER_DAMAGE = 2
RING_OF_FIRE_MULTIPLIER_RADIUS = 8

MAGIC_BULLET_MULTIPLIER_DAMAGE = 2
MAGIC_BULLET_MULTIPLIER_COOLDOWN = 30
MAGIC_BULLET_MULTIPLIER_BULLETS = 1

LIGHTNING_BALL_MULTIPLIER_COOLDOWN = 50
LIGHTNING_BALL_MULTIPLIER_DAMAGE = 1
LIGHTNING_BALL_MULTIPLIER_AOE = 10  # радиус пульса за каждый чётный уровень
LIGHTNING_BALL_PULSE_INTERVAL = 500  # период пульса шара, мс
LIGHTNING_BALL_AOE_RADIUS = 60  # радиус урона одного пульса

SCYTHE_MULTIPLIER_DAMAGE = 1
SCYTHE_MULTIPLIER_COOLDOWN = 30
SCYTHE_MULTIPLIER_RANGE = 10
SCYTHE_MULTIPLIER_ANGLE = 20

LASER_MULTIPLIER_DAMAGE = 5
LASER_MULTIPLIER_LENGTH = 50
LASER_MULTIPLIER_WIDTH = 2
LASER_MULTIPLIER_COOLDOWN = 50
LASER_BURN_DAMAGE = 2
LASER_BURN_DURATION = 3000

AXE_MULTIPLIER_DAMAGE = 3
AXE_MULTIPLIER_COOLDOWN = 100
AXE_MULTIPLIER_RANGE = 25  # прибавка радиуса сектора за уровень
AXE_INNER_RANGE = 35  # мёртвая зона (рукоятка) - урон не наносится

KNIVES_MULTIPLIER_DAMAGE = 2
KNIVES_MULTIPLIER_COOLDOWN = 100
KNIVES_MAX_PROJECTILES = 4  # максимум ножей в воздухе

# Шипастое кольцо: шипы крутятся по орбите вокруг игрока и бьют врагов
# при контакте; повторный удар по врагу не чаще hit_interval
SPIKE_RING_MULTIPLIER_DAMAGE = 2
SPIKE_RING_MULTIPLIER_SPIKES = 1  # +1 шип за уровень
SPIKE_RING_MULTIPLIER_RADIUS = 5  # прибавка орбиты за чётный уровень
SPIKE_RING_SPIKES = 2  # шипов на 1 уровне
SPIKE_RING_ORBIT_RADIUS = 60  # радиус орбиты от центра игрока
SPIKE_RING_SPIKE_RADIUS = 7  # радиус одного шипа (коллизия и отрисовка)
SPIKE_RING_ROTATION_PERIOD = 2500  # мс полного оборота кольца
SPIKE_RING_HIT_INTERVAL = 800  # мс между ударами по одному врагу

# Морозная позёмка: большое поле замедления вокруг игрока, внутри которого
# периодически вспыхивают зоны урона
FROST_SLOW_FACTOR = 0.6  # множитель скорости врагов в поле
FROST_SLOW_DURATION = 1000  # мс замедления после выхода из поля
FROST_MULTIPLIER_DAMAGE = 1  # прибавка урона зоны за уровень
FROST_MULTIPLIER_RADIUS = 10  # прибавка радиуса поля за уровень
FROST_MULTIPLIER_ZONES = 1  # +1 зона за каждый чётный уровень
FROST_SLOW_RADIUS = 90  # радиус поля замедления
FROST_ZONE_RADIUS = 24  # радиус одной зоны урона
FROST_ZONE_DAMAGE = 3  # урон за тик зоны
FROST_ZONE_TICK = 800  # мс между тиками урона зоны
FROST_ZONE_LIFETIME = 2000  # мс жизни зоны
FROST_ZONE_SPAWN_INTERVAL = 1200  # мс между попытками спавна зоны
FROST_MAX_ZONES = 2  # максимум зон на 1 уровне
FROST_ZONE_ENEMY_TARGET_CHANCE = 0.5  # шанс заспавнить зону на случайном враге в поле

# Рельсотрон: мгновенный пробивающий луч в сторону ближайшего врага,
# урон получают все враги на линии
RAILGUN_MULTIPLIER_DAMAGE = 4
RAILGUN_MULTIPLIER_WIDTH = 1  # прибавка ширины луча за каждый 3й уровень
RAILGUN_DAMAGE = 12
RAILGUN_COOLDOWN = 2500
RAILGUN_BEAM_LENGTH = 600  # длина луча от игрока
RAILGUN_BEAM_WIDTH = 6  # толщина луча
RAILGUN_BEAM_DURATION = 200  # мс жизни вспышки луча
RAILGUN_MAX_LEVEL = 5  # на последнем уровне - 2 луча
