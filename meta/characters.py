from dataclasses import dataclass, field


@dataclass(frozen=True)
class Character:
    """Играбельный персонаж: у каждого своё стартовое оружие.

    Врождённые особенности героя (innate_bonuses) применяются в начале
    забега (game.apply_character_bonuses) и действуют весь забег:
    ключи - имена атрибутов Player, значения - прибавка к атрибуту.
    "health" идёт в паре с "max_health": герой входит в забег полным.
    """

    id: str
    name: str
    description: str
    sprite_path: str = "assets/characters/wizard.jpg"  # фолбэк-спрайт
    starter_weapon_id: str = "magic_bullet"  # оружие старта забега
    innate_bonuses: dict[str, float] = field(default_factory=dict)


CHARACTERS = [
    Character(
        id="barbarian",
        starter_weapon_id="axe",
        name="Варвар",
        description="Бьёт сильнее и живуч, но неповоротлив",
        sprite_path="assets/characters/barbarian.png",
        innate_bonuses={
            "base_damage": 1.0,  # 2.5 -> 3.5
            "critical_damage": 0.3,  # 1.5 -> 1.8
            "max_health": 15,  # 100 -> 115
            "health": 15,  # входит в забег с полным запасом
            "hp_regen": 1,  # регенерация, которой по умолчанию нет
            "speed": -0.2,  # 2 -> 1.8: тяжёлый
        },
    ),
    Character(
        id="wizard",
        starter_weapon_id="magic_bullet",
        name="Волшебник",
        description="Быстрые откаты, быстрый рост, крупнее заклинания",
        sprite_path="assets/characters/wizard.png",
        innate_bonuses={
            "cooldown_multiplier": -0.1,  # 1.0 -> 0.9
            "exp_boost": 0.2,  # 1 -> 1.2: +20% опыта
            "size_multiplier": 0.1,  # 1 -> 1.1: заклинания крупнее
            "bonus_projectiles": 1,  # +1 проджектейл
        },
    ),
    Character(
        id="rogue",
        starter_weapon_id="knives",
        name="Разбойник",
        description="Критует чаще и лечится критами",
        sprite_path="assets/characters/rogue.png",
        innate_bonuses={
            "critical_chance": 0.1,  # 0 -> 10%
            "crit_vampire": 1,  # крит лечит 1 HP
            "speed": 0.4,  # 2 -> 2.4
            "magnet_radius": 25,  # 50 -> 75
            "coin_multiplier": 0.1,  # 1.0 -> 1.1
        },
    ),
    Character(
        id="necromancer",
        starter_weapon_id="scythe",
        name="Некромант",
        description="Живёт за счёт убитых, но хрупок",
        sprite_path="assets/characters/reaper.png",
        innate_bonuses={
            "vampire": 1,  # лечение за каждого поражённого врага
            "max_health": -10,  # 100 -> 90
            "health": -10,  # входит в забег с 90 HP
            "magnet_radius": 15,  # 50 -> 65: души тянутся к хозяину
        },
    ),
    Character(
        id="cryomancer",
        starter_weapon_id="frost_aura",
        name="Криомант",
        description="Держит толпу во льду: крупная позёмка, живуч, но неповоротлив",
        sprite_path="assets/characters/wizard.png",  # TODO: заменить на свою артку
        innate_bonuses={
            "size_multiplier": 0.25,  # 1 -> 1.25: крупнее позёмка и зоны
            "max_health": 20,  # 100 -> 120
            "health": 20,  # входит в забег полным
            "hp_regen": 1,  # регенерация, которой по умолчанию нет
            "speed": -0.3,  # 2 -> 1.7: лёд тяжёлый
            "magnet_radius": 10,  # 50 -> 60
        },
    ),
    Character(
        id="artificer",
        starter_weapon_id="laser_beam",
        name="Артифекс",
        description="Стакает лучи и жмёт откаты, но хрупок",
        sprite_path="assets/characters/wizard.png",  # TODO: заменить на свою артку
        innate_bonuses={
            "cooldown_multiplier": -0.15,  # 1.0 -> 0.85
            "bonus_projectiles": 1,  # +1 луч в залпе
            "speed": 0.2,  # 2 -> 2.2
            "max_health": -10,  # 100 -> 90
            "health": -10,  # входит в забег с 90 HP
            "critical_chance": 0.05,  # точная наводка
        },
    ),
]

# Старые персонажи скрыты из меню, но оставлены в коде
CHARACTERS_LEGACY = [
    Character(
        id="wizard_legacy",
        name="Маг",
        description="Архивный персонаж",
    ),
    Character(
        id="priest",
        name="Жрица света",
        description="Архивный персонаж",
    ),
    Character(
        id="reaper",
        name="Жнец",
        description="Архивный персонаж",
    ),
    Character(
        id="stormcaller",
        name="Громозвон",
        description="Архивный персонаж",
    ),
    Character(
        id="berserker",
        name="Берсерк",
        description="Архивный персонаж",
    ),
]

