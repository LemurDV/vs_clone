import json

from meta.characters import Character
from meta.equipment import (
    ARMOR_MATERIALS,
    EQUIPMENT_SLOT_IDS,
    MAX_EQUIPMENT_LEVEL,
    upgrade_cost,
)
from meta.tree import META_UPGRADES
from meta.weapons import DEFAULT_WEAPON_ID, STARTER_WEAPONS, get_starter_weapon
from settings import FIRE_MAX_LEVEL, GEM_FIRE, GEM_IDS, gem_upgrade_cost


class MetaSave:
    """Текстовая (JSON) мини-бд мета-прогрессии.

    Единственная точка чтения/записи данных между забегами:
    накопленное золото, уровни улучшений дерева прокачки,
    купленные стартовые оружия, материалы и экипировка героев.
    """

    def __init__(self, path: str = "meta_save.json"):
        self.path = path
        self.gold = 0
        self.meta_levels: dict[str, int] = {}
        self.owned_weapons: set[str] = set()
        self.materials: dict[str, int] = {}
        self.gems: dict[str, int] = {}
        # Сокет самоцвета в оружии героя: {character_id: {gem_id: level}}
        self.sockets: dict[str, dict[str, int]] = {}
        self.equipment: dict[str, dict[str, int]] = {}
        self.load()

    def load(self):
        try:
            with open(self.path, encoding="utf-8") as file:
                data = json.load(file)
            self.gold = int(data.get("gold", 0))
            levels = data.get("meta_levels", {})
            self.meta_levels = {
                upgrade.id: int(levels.get(upgrade.id, 0))
                for upgrade in META_UPGRADES
            }
            self._load_owned_weapons(data.get("owned_weapons", []))
            self._load_materials(data.get("materials", {}))
            self._load_gems(data.get("gems", {}))
            self._load_sockets(data.get("sockets", {}))
            self._load_equipment(data.get("equipment", {}))
        except (FileNotFoundError, json.JSONDecodeError):
            self.gold = 0
            self.meta_levels = {upgrade.id: 0 for upgrade in META_UPGRADES}
            self._load_owned_weapons([])
            self.materials = {}
            self.gems = {}
            self.sockets = {}
            self.equipment = {}

    def _load_owned_weapons(self, owned):
        weapon_ids = {weapon.id for weapon in STARTER_WEAPONS}
        self.owned_weapons = {w for w in owned if w in weapon_ids}
        # Стартовое оружие по умолчанию доступно всегда
        self.owned_weapons.add(DEFAULT_WEAPON_ID)

    def _load_materials(self, materials):
        self.materials = {
            material_id: int(count)
            for material_id, count in materials.items()
            if material_id in ARMOR_MATERIALS
        }

    def _load_gems(self, gems):
        self.gems = {
            gem_id: int(count)
            for gem_id, count in gems.items()
            if gem_id in GEM_IDS
        }

    def _load_sockets(self, sockets):
        self.sockets = {
            character_id: {
                gem_id: int(level)
                for gem_id, level in slots.items()
                if gem_id in GEM_IDS and 1 <= int(level) <= FIRE_MAX_LEVEL
            }
            for character_id, slots in sockets.items()
        }

    def _load_equipment(self, equipment):
        self.equipment = {
            character_id: {
                slot_id: int(level)
                for slot_id, level in slots.items()
                if slot_id in EQUIPMENT_SLOT_IDS
            }
            for character_id, slots in equipment.items()
        }

    def save(self):
        data = {
            "gold": self.gold,
            "meta_levels": self.meta_levels,
            "owned_weapons": sorted(self.owned_weapons),
            "materials": self.materials,
            "gems": self.gems,
            "sockets": self.sockets,
            "equipment": self.equipment,
        }
        with open(self.path, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)

    def bank_gold(self, amount: int):
        """Сбросить золото забега в общий банк"""
        self.gold += amount

    def bank_materials(self, materials: dict[str, int]):
        """Сбросить собранные за забег материалы в общий банк"""
        for material_id, count in materials.items():
            self.materials[material_id] = (
                self.materials.get(material_id, 0) + count
            )

    def bank_gems(self, gems: dict[str, int]):
        """Сбросить собранные за забег самоцветы в общий банк"""
        for gem_id, count in gems.items():
            if gem_id in GEM_IDS:
                self.gems[gem_id] = self.gems.get(gem_id, 0) + count

    def is_weapon_owned(self, weapon_id: str) -> bool:
        return weapon_id in self.owned_weapons

    def buy_weapon(self, weapon_id: str) -> bool:
        """Купить стартовое оружие за золото мета-прогрессии"""
        weapon = get_starter_weapon(weapon_id)
        if self.is_weapon_owned(weapon.id):
            return False
        if self.gold < weapon.cost:
            return False
        self.gold -= weapon.cost
        self.owned_weapons.add(weapon.id)
        return True

    def equipment_level(self, character_id: str, slot_id: str) -> int:
        return self.equipment.get(character_id, {}).get(slot_id, 0)

    def can_upgrade_equipment(self, character_id: str, slot_id: str) -> bool:
        """Хватает ли золота и кусков на следующий уровень слота"""
        if slot_id not in EQUIPMENT_SLOT_IDS:
            return False
        level = self.equipment_level(character_id, slot_id)
        if level >= MAX_EQUIPMENT_LEVEL:
            return False
        material_id, count, gold = upgrade_cost(level)
        return (
            self.gold >= gold
            and self.materials.get(material_id, 0) >= count
        )

    def upgrade_equipment(self, character_id: str, slot_id: str) -> bool:
        """Проточить слот экипировки героя на следующий уровень"""
        if not self.can_upgrade_equipment(character_id, slot_id):
            return False
        level = self.equipment_level(character_id, slot_id)
        material_id, count, gold = upgrade_cost(level)
        self.gold -= gold
        self.materials[material_id] -= count
        self.equipment.setdefault(character_id, {})[slot_id] = level + 1
        return True

    def socketed_gem(self, character_id: str) -> tuple[str, int] | None:
        """Самоцвет в сокете оружия героя: (id самоцвета, уровень) или None"""
        slots = self.sockets.get(character_id)
        if not slots:
            return None
        gem_id, level = next(iter(slots.items()))
        return gem_id, level

    def socket_gem(self, character_id: str, gem_id: str) -> bool:
        """Вставить самоцвет в пустой сокет оружия героя (1 камень)"""
        if self.socketed_gem(character_id) is not None:
            return False
        if gem_id not in GEM_IDS:
            return False
        if self.gems.get(gem_id, 0) < 1:
            return False
        self.gems[gem_id] -= 1
        self.sockets[character_id] = {gem_id: 1}
        return True

    def gem_level(self, character_id: str) -> int:
        socketed = self.socketed_gem(character_id)
        return socketed[1] if socketed else 0

    def can_upgrade_gem(self, character_id: str) -> bool:
        """Хватает ли камней и золота на следующий уровень самоцвета"""
        socketed = self.socketed_gem(character_id)
        if not socketed:
            return False
        gem_id, level = socketed
        if level >= FIRE_MAX_LEVEL:
            return False
        count, gold = gem_upgrade_cost(level)
        return self.gems.get(gem_id, 0) >= count and self.gold >= gold

    def upgrade_gem(self, character_id: str) -> bool:
        """Проточить вставленный самоцвет героя на следующий уровень"""
        if not self.can_upgrade_gem(character_id):
            return False
        gem_id, level = self.socketed_gem(character_id)
        count, gold = gem_upgrade_cost(level)
        self.gold -= gold
        self.gems[gem_id] -= count
        self.sockets[character_id][gem_id] = level + 1
        return True

    def unsocket_gem(self, character_id: str) -> bool:
        """Снять самоцвет с героя, вернув вложенные камни.

        Возврат: 1 камень за вставку + по стоимости каждой прокачки
        (1+2+3+4 за уровни 2-5). Золото прокачки не возвращается.
        """
        socketed = self.socketed_gem(character_id)
        if not socketed:
            return False
        gem_id, level = socketed
        refund = 1 + sum(gem_upgrade_cost(step)[0] for step in range(1, level))
        self.gems[gem_id] = self.gems.get(gem_id, 0) + refund
        del self.sockets[character_id]
        return True

    def meta_level(self, upgrade_id: str) -> int:
        return self.meta_levels.get(upgrade_id, 0)

    def meta_cost(self, upgrade_id: str) -> int:
        """Цена следующего уровня улучшения"""
        upgrade = self._find_upgrade(upgrade_id)
        level = self.meta_level(upgrade_id)
        return upgrade.base_cost + upgrade.cost_growth * level

    def can_buy(self, upgrade_id: str) -> bool:
        upgrade = self._find_upgrade(upgrade_id)
        return self.meta_level(
            upgrade_id
        ) < upgrade.max_level and self.gold >= self.meta_cost(upgrade_id)

    def buy(self, upgrade_id: str) -> bool:
        if not self.can_buy(upgrade_id):
            return False
        self.gold -= self.meta_cost(upgrade_id)
        self.meta_levels[upgrade_id] += 1
        return True

    def _find_upgrade(self, upgrade_id: str):
        for upgrade in META_UPGRADES:
            if upgrade.id == upgrade_id:
                return upgrade
        raise KeyError(f"Неизвестное улучшение: {upgrade_id}")
