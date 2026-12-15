from dataclasses import dataclass


@dataclass(frozen=True)
class Character:
    """Играбельный персонаж: стартовое оружие выбирается отдельно"""

    id: str
    name: str
    description: str


CHARACTERS = [
    Character(
        id="barbarian",
        name="Варвар",
        description="Особенности: в разработке",
    ),
    Character(
        id="wizard",
        name="Волшебник",
        description="Особенности: в разработке",
    ),
    Character(
        id="rogue",
        name="Разбойник",
        description="Особенности: в разработке",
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
