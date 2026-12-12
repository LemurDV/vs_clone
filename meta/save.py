import json

from meta.characters import Character
from meta.tree import META_UPGRADES


class MetaSave:
    """Текстовая (JSON) мини-бд мета-прогрессии.

    Единственная точка чтения/записи данных между забегами:
    накопленное золото и уровни улучшений дерева прокачки.
    """

    def __init__(self, path: str = "meta_save.json"):
        self.path = path
        self.gold = 0
        self.meta_levels: dict[str, int] = {}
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
        except (FileNotFoundError, json.JSONDecodeError):
            self.gold = 0
            self.meta_levels = {upgrade.id: 0 for upgrade in META_UPGRADES}

    def save(self):
        data = {"gold": self.gold, "meta_levels": self.meta_levels}
        with open(self.path, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)

    def bank_gold(self, amount: int):
        """Сбросить золото забега в общий банк"""
        self.gold += amount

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
