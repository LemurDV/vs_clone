from dataclasses import dataclass
from typing import Dict, List, Type

from settings import (
    WEAPON_BLOOD_SCYTHE,
    WEAPON_DEMONIC_SCYTHE,
    WEAPON_MAGIC_BULLET,
    WEAPON_RING_OF_FIRE,
    WEAPON_SCYTHE,
)
from weapons import BloodScytheWeapon, DemonicScytheWeapon


@dataclass
class EvolutionRecipe:
    base_weapon: str
    result_weapon: str
    required_elements: List[str]
    required_level: int = 1


class WeaponEvolutionManager:
    def __init__(self):
        self.recipes: Dict[str, List[EvolutionRecipe]] = {}
        self.weapon_classes: Dict[str, Type] = {}
        self._setup_recipes()
        self._setup_weapon_classes()

    def _setup_recipes(self):
        recipes = [
            # (WEAPON_SCYTHE, "inferno_scythe", ["fire"], 3),
            (WEAPON_SCYTHE, WEAPON_BLOOD_SCYTHE, ["blood"], 1),
            (WEAPON_SCYTHE, WEAPON_DEMONIC_SCYTHE, ["fire", "blood"], 1),
            # (WEAPON_MAGIC_BULLET, "fire_bullet", ["fire"], 2),
            # (WEAPON_MAGIC_BULLET, "inferno_bullet", ["fire", "wind"], 4),
            # (WEAPON_RING_OF_FIRE, "blood_aura", ["blood"], 2),
            # (WEAPON_RING_OF_FIRE, "toxic_aura", ["toxic"], 2),
        ]

        for base, result, elements, level in recipes:
            if base not in self.recipes:
                self.recipes[base] = []
            self.recipes[base].append(
                EvolutionRecipe(base, result, elements, level)
            )

    def _setup_weapon_classes(self):
        self.weapon_classes = {
            # "inferno_scythe": InfernoScytheWeapon,
            WEAPON_BLOOD_SCYTHE: BloodScytheWeapon,
            WEAPON_DEMONIC_SCYTHE: DemonicScytheWeapon,
            # "fire_bullet": FireBulletWeapon,
            # "inferno_bullet": InfernoBulletWeapon,
            # "blood_aura": BloodAuraWeapon,
            # "toxic_aura": ToxicAuraWeapon,
        }

    def check_evolutions(self, player) -> List[tuple]:
        evolutions = []
        element_names = [e.name for e in player.elements]

        for weapon_name, weapon in player.weapons.items():
            if weapon_name not in self.recipes:
                continue

            for recipe in self.recipes[weapon_name]:
                if not all(
                    e in element_names for e in recipe.required_elements
                ):
                    continue

                if weapon.level < recipe.required_level:
                    continue

                if weapon.name == recipe.result_weapon:
                    continue

                evolutions.append((weapon, recipe))
                break

        return evolutions

    def apply_evolution(self, player, weapon, recipe) -> bool:
        if recipe.result_weapon not in self.weapon_classes:
            return False

        new_weapon_class = self.weapon_classes[recipe.result_weapon]
        new_weapon = new_weapon_class()
        new_weapon.owner = player
        new_weapon.level = weapon.level  # Сохраняем уровень

        del player.weapons[weapon.name]
        player.weapons[new_weapon.name] = new_weapon

        return True
