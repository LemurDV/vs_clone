import json

from meta.characters import Character
from meta.equipment import ARMOR_MATERIALS, EQUIPMENT_SLOT_IDS
from meta.items import (
    Item,
    item_from_dict,
    item_to_dict,
    roll_single_affix,
    seed_uid_counter,
)
from meta.weapons import (
    DEFAULT_WEAPON_ID,
    STARTER_WEAPONS,
    WEAPON_ID_MIGRATIONS,
    get_starter_weapon,
)
from settings import (
    FIRE_MAX_LEVEL,
    GEM_FIRE,
    GEM_IDS,
    ITEM_RARITY_IDS,
    MATERIAL_SYNTHESIS_CHAIN,
    MATERIAL_SYNTHESIS_RATE,
    REROLL_COST,
    SALVAGE_REWARDS,
    gem_upgrade_cost,
)


class MetaSave:
    """Текстовая (JSON) мини-бд мета-прогрессии.

    Единственная точка чтения/записи данных между забегами:
    накопленное золото, купленные стартовые оружия, материалы,
    самоцветы и предметы героев.
    """

    def __init__(self, path: str = "meta_save.json"):
        self.path = path
        self.gold = 0
        self.owned_weapons: set[str] = set()
        self.materials: dict[str, int] = {}
        self.gems: dict[str, int] = {}
        # Сокет самоцвета в оружии героя: {character_id: {gem_id: level}}
        self.sockets: dict[str, dict[str, int]] = {}
        # Общий пул предметов между ранами
        self.inventory: list[Item] = []
        # Надетые предметы героя: {character_id: {slot_id: Item}}
        self.item_equipped: dict[str, dict[str, Item]] = {}
        # Редкости, которые разбираются на тряпки сразу при подборе
        self.auto_salvage: set[str] = set()
        self.load()

    def load(self):
        try:
            with open(self.path, encoding="utf-8") as file:
                data = json.load(file)
            self.gold = int(data.get("gold", 0))
            self._load_owned_weapons(data.get("owned_weapons", []))
            self._load_materials(data.get("materials", {}))
            self._load_gems(data.get("gems", {}))
            self._load_sockets(data.get("sockets", {}))
            self._load_inventory(data.get("inventory", []))
            self._load_equipped_items(data.get("equipped_items", {}))
            self._load_auto_salvage(data.get("auto_salvage", []))
            self._seed_uid_counter()
        except (FileNotFoundError, json.JSONDecodeError):
            self.gold = 0
            self._load_owned_weapons([])
            self.materials = {}
            self.gems = {}
            self.sockets = {}
            self.inventory = []
            self.item_equipped = {}
            self.auto_salvage = set()

    def _load_owned_weapons(self, owned):
        weapon_ids = {weapon.id for weapon in STARTER_WEAPONS}
        migrated = (WEAPON_ID_MIGRATIONS.get(w, w) for w in owned)
        self.owned_weapons = {w for w in migrated if w in weapon_ids}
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

    def _load_inventory(self, items):
        """Пул предметов; битые записи молча пропускаются"""
        inventory = []
        for item_data in items:
            try:
                inventory.append(item_from_dict(item_data))
            except (KeyError, TypeError, ValueError):
                continue
        self.inventory = inventory

    def _load_equipped_items(self, equipped):
        """Надетые предметы героя; битые записи молча пропускаются"""
        item_equipped: dict[str, dict[str, Item]] = {}
        if not isinstance(equipped, dict):
            self.item_equipped = item_equipped
            return
        for character_id, slots in equipped.items():
            if not isinstance(slots, dict):
                continue
            for slot_id, item_data in slots.items():
                if slot_id not in EQUIPMENT_SLOT_IDS:
                    continue
                try:
                    item = item_from_dict(item_data)
                except (KeyError, TypeError, ValueError):
                    continue
                if item.slot_id != slot_id:
                    continue
                item_equipped.setdefault(character_id, {})[slot_id] = item
        self.item_equipped = item_equipped

    def _load_auto_salvage(self, rarity_ids):
        self.auto_salvage = {
            rarity_id for rarity_id in rarity_ids
            if rarity_id in ITEM_RARITY_IDS
        }

    def toggle_auto_salvage(self, rarity_id: str):
        """Включить/выключить авторазбор редкости при подборе"""
        if rarity_id not in ITEM_RARITY_IDS:
            return
        if rarity_id in self.auto_salvage:
            self.auto_salvage.discard(rarity_id)
        else:
            self.auto_salvage.add(rarity_id)

    def _seed_uid_counter(self):
        """Сдвинуть счётчик uid за предметы сейва, чтобы не было коллизий"""
        uids = [item.uid for item in self.inventory]
        uids.extend(
            item.uid
            for slots in self.item_equipped.values()
            for item in slots.values()
        )
        if uids:
            seed_uid_counter(max(uids) + 1)

    def save(self):
        data = {
            "gold": self.gold,
            "owned_weapons": sorted(self.owned_weapons),
            "materials": self.materials,
            "gems": self.gems,
            "sockets": self.sockets,
            "inventory": [item_to_dict(item) for item in self.inventory],
            "equipped_items": {
                character_id: {
                    slot_id: item_to_dict(item)
                    for slot_id, item in slots.items()
                }
                for character_id, slots in self.item_equipped.items()
            },
            "auto_salvage": sorted(self.auto_salvage),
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

    def bank_items(self, items: list[Item]):
        """Сбросить подобранные за забег предметы в общий пул"""
        for item in items:
            if isinstance(item, Item):
                self.inventory.append(item)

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

    def equipped_item(self, character_id: str, slot_id: str) -> Item | None:
        """Надетый предмет героя в слоте или None"""
        return self.item_equipped.get(character_id, {}).get(slot_id)

    def legendary_count(self, character_id: str) -> int:
        """Сколько легендарных предметов надето на героя"""
        return sum(
            1
            for item in self.item_equipped.get(character_id, {}).values()
            if item.legendary_power
        )

    def equip_item(self, character_id: str, uid: int) -> bool:
        """Надеть предмет из пула в его собственный слот.

        Прежний предмет слота возвращается в пул инвентаря.
        Лимита по количеству легендарок нет (как в D3), но свойство
        уникально: вторая легендарка с тем же эффектом не надевается.
        Свап легендарки в её собственном слоте разрешён (старая уходит
        из слота и в проверке дубля не участвует).
        """
        index = next(
            (
                i
                for i, item in enumerate(self.inventory)
                if item.uid == uid
            ),
            None,
        )
        if index is None:
            return False
        if self.inventory[index].slot_id not in EQUIPMENT_SLOT_IDS:
            return False
        item = self.inventory[index]
        if item.legendary_power:
            slots = self.item_equipped.get(character_id, {})
            duplicate = any(
                other.legendary_power == item.legendary_power
                for other in slots.values()
                if other.slot_id != item.slot_id
            )
            if duplicate:
                return False
        item = self.inventory.pop(index)
        previous = self.equipped_item(character_id, item.slot_id)
        if previous is not None:
            self.inventory.append(previous)
        self.item_equipped.setdefault(character_id, {})[
            item.slot_id
        ] = item
        return True

    def salvage_item(self, uid: int) -> bool:
        """Разобрать предмет из пула инвентаря на материалы брони.

        Предмет исчезает из пула, а его редкость определяет, какой
        материал и сколько начисляется (см. SALVAGE_REWARDS).
        Надетые предметы не разбираются: они не в пуле инвентаря.
        """
        index = next(
            (
                i
                for i, item in enumerate(self.inventory)
                if item.uid == uid
            ),
            None,
        )
        if index is None:
            return False
        reward = SALVAGE_REWARDS.get(self.inventory[index].rarity)
        if reward is None:
            return False
        material_id, count = reward
        self.inventory.pop(index)
        self.materials[material_id] = (
            self.materials.get(material_id, 0) + count
        )
        return True

    def reroll_affix(self, uid: int, stat_id: str) -> bool:
        """Перероллить один аффикс предмета из пула за тряпки (как в D3).

        Первый реролл зачаровывает выбранный стат: дальше меняется
        только он, прочие аффиксы заперты навсегда. Слот, редкость и
        uid сохраняются, новый стат не совпадает с прочими аффиксами
        предмета, значение роллится заново (цена - REROLL_COST по
        редкости). Надетые предметы не рероллятся: они не в пуле
        инвентаря.
        """
        index = next(
            (
                i
                for i, item in enumerate(self.inventory)
                if item.uid == uid
            ),
            None,
        )
        if index is None:
            return False
        cost = REROLL_COST.get(self.inventory[index].rarity)
        if cost is None:
            return False
        old = self.inventory[index]
        if stat_id not in (affix.stat_id for affix in old.affixes):
            return False
        # Зачарован другой аффикс - этот заперт навсегда
        if old.enchanted is not None and stat_id != old.enchanted:
            return False
        material_id, count = cost
        if self.materials.get(material_id, 0) < count:
            return False
        self.materials[material_id] -= count
        replacement = roll_single_affix(
            old.slot_id,
            old.rarity,
            tuple(
                affix.stat_id
                for affix in old.affixes
                if affix.stat_id != stat_id
            ),
        )
        affixes = tuple(
            replacement if affix.stat_id == stat_id else affix
            for affix in old.affixes
        )
        self.inventory[index] = Item(
            uid=old.uid,
            slot_id=old.slot_id,
            rarity=old.rarity,
            affixes=affixes,
            # Зачаровывается слот аффикса: если стат сменился, зачарован
            # новый стат этого слота (как в D3)
            enchanted=replacement.stat_id,
            # Легендарный эффект запечатан навсегда: реролл его не трогает
            legendary_power=old.legendary_power,
        )
        return True

    def synthesize_material(self, material_id: str, times: int = 1) -> bool:
        """Сплавить тряпки низкого качества в тряпки выше (D3-куб).

        times обменов за один вызов (кнопка «Всё» передаёт максимум):
        MATERIAL_SYNTHESIS_RATE нижних тряпок → 1 верхняя за обмен
        (см. MATERIAL_SYNTHESIS_CHAIN). Тряпки верхнего качества
        (легендарные) - вершина цепочки, ни во что не сплавляются.
        """
        if times < 1:
            return False
        target_id = MATERIAL_SYNTHESIS_CHAIN.get(material_id)
        if target_id is None:
            return False
        cost = MATERIAL_SYNTHESIS_RATE * times
        if self.materials.get(material_id, 0) < cost:
            return False
        self.materials[material_id] -= cost
        self.materials[target_id] = self.materials.get(target_id, 0) + times
        return True

    def unequip_item(self, character_id: str, slot_id: str) -> bool:
        """Снять предмет героя в слоте, вернув его в пул инвентаря"""
        slots = self.item_equipped.get(character_id)
        if not slots or slot_id not in slots:
            return False
        self.inventory.append(slots.pop(slot_id))
        if not slots:
            del self.item_equipped[character_id]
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
