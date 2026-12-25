# Имена оружий - единый источник имён для оружий, апгрейдов и рецептов эволюции
WEAPON_SCYTHE = "scythe"
WEAPON_MAGIC_BULLET = "magic_bullet"
WEAPON_RING_OF_FIRE = "ring_of_fire"
WEAPON_LIGHTNING_BALL = "lightning_ball"
WEAPON_LASER_BEAM = "laser_beam"
WEAPON_BLOOD_SCYTHE = "blood_scythe"
WEAPON_DEMONIC_SCYTHE = "demonic_scythe"
WEAPON_AXE = "axe"
WEAPON_KNIVES = "knives"

# Иконки оружий для UI (у эволюций - иконка базовой косы)
WEAPON_ICONS = {
    WEAPON_SCYTHE: "assets/upgrades/scythe.png",
    WEAPON_MAGIC_BULLET: "assets/upgrades/magic_bullet.png",
    WEAPON_RING_OF_FIRE: "assets/upgrades/aura.png",
    WEAPON_LIGHTNING_BALL: "assets/upgrades/ene_ball.png",
    WEAPON_LASER_BEAM: "assets/upgrades/laser_beam_1.png",
    WEAPON_BLOOD_SCYTHE: "assets/upgrades/scythe.png",
    WEAPON_DEMONIC_SCYTHE: "assets/upgrades/scythe.png",
    WEAPON_AXE: "assets/upgrades/laser_beam_2.png",  # временная иконка
    WEAPON_KNIVES: "assets/upgrades/bleed.png",  # временная иконка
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
