"""
character.py
------------
The player Character: customization choices, class, level/xp, equipment and
inventory. Stats are derived on the fly from class base + growth-per-level +
equipped gear, so equipping a breastplate immediately changes defense and the
rendered silhouette (see assets.build_paper_doll).
"""

from . import settings as S
from .classes import CLASSES
from .equipment import ITEMS, starter_kit


class Character:
    def __init__(self, name, gender, class_id,
                 skin_idx=0, hair_style="short", hair_color_idx=0, eye_color_idx=0):
        self.name = S.sanitize_name(name)
        self.gender = gender
        self.class_id = class_id

        # customization (store indices so the creator can cycle them)
        self.skin_idx = skin_idx
        self.hair_style = hair_style
        self.hair_color_idx = hair_color_idx
        self.eye_color_idx = eye_color_idx

        # progression
        self.level = 1
        self.xp = 0
        self.gold = 50

        # equipment slots
        self.equipment = {"head": None, "body": None, "legs": None,
                          "weapon": None, "accessory": None}
        self.inventory = {}   # item_id -> count

        # combat state
        self.cur_hp = self.max_hp
        self.cur_mp = self.max_mp

        self._sprite_dirty = True

    # ---- customization color accessors --------------------------------
    @property
    def skin(self):
        return S.SKIN_TONES[self.skin_idx % len(S.SKIN_TONES)]

    @property
    def hair_color(self):
        return S.HAIR_COLORS[self.hair_color_idx % len(S.HAIR_COLORS)]

    @property
    def eye_color(self):
        return S.EYE_COLORS[self.eye_color_idx % len(S.EYE_COLORS)]

    # ---- equipment / inventory ----------------------------------------
    def equipped(self, slot):
        item_id = self.equipment.get(slot)
        return ITEMS[item_id] if item_id else None

    def add_item(self, item_id, count=1):
        self.inventory[item_id] = self.inventory.get(item_id, 0) + count

    def remove_item(self, item_id, count=1):
        if item_id in self.inventory:
            self.inventory[item_id] -= count
            if self.inventory[item_id] <= 0:
                del self.inventory[item_id]

    def equip(self, item_id):
        item = ITEMS[item_id]
        if item.kind not in ("armor", "weapon") or not item.slot:
            return False
        # swap out anything currently in that slot back to the bag
        prev = self.equipment.get(item.slot)
        self.equipment[item.slot] = item_id
        self.remove_item(item_id, 1)
        if prev:
            self.add_item(prev, 1)
        self._sprite_dirty = True
        # keep current hp/mp within new maxima
        self.cur_hp = min(self.cur_hp, self.max_hp)
        self.cur_mp = min(self.cur_mp, self.max_mp)
        return True

    def _equip_bonus(self, attr):
        total = 0
        for slot, iid in self.equipment.items():
            if iid:
                total += getattr(ITEMS[iid], attr, 0)
        return total

    # ---- derived stats -------------------------------------------------
    def _base(self, attr, growth_attr):
        cls = CLASSES[self.class_id]
        return getattr(cls, attr) + getattr(cls, growth_attr) * (self.level - 1)

    @property
    def max_hp(self):
        return self._base("hp", "hp_growth") + self._equip_bonus("hp")

    @property
    def max_mp(self):
        return self._base("mp", "mp_growth") + self._equip_bonus("mp")

    @property
    def attack(self):
        return self._base("attack", "atk_growth") + self._equip_bonus("attack")

    @property
    def defense(self):
        return self._base("defense", "def_growth") + self._equip_bonus("defense")

    @property
    def magic(self):
        return self._base("magic", "mag_growth") + self._equip_bonus("magic")

    @property
    def speed(self):
        return self._base("speed", "spd_growth") + self._equip_bonus("speed")

    @property
    def cls(self):
        return CLASSES[self.class_id]

    @property
    def skills(self):
        return list(self.cls.skills)

    # ---- leveling ------------------------------------------------------
    def xp_to_next(self):
        return 20 + (self.level - 1) * 18

    def gain_xp(self, amount):
        """Add xp; return number of levels gained."""
        gained = 0
        self.xp += amount
        while self.xp >= self.xp_to_next():
            self.xp -= self.xp_to_next()
            self.level += 1
            gained += 1
        if gained:
            # heal to full on level up, Emerald-style generosity
            self.cur_hp = self.max_hp
            self.cur_mp = self.max_mp
        return gained

    def is_alive(self):
        return self.cur_hp > 0

    def full_restore(self):
        self.cur_hp = self.max_hp
        self.cur_mp = self.max_mp

    # ---- factory -------------------------------------------------------
    @classmethod
    def new_player(cls, name, gender, class_id, skin_idx, hair_style,
                   hair_color_idx, eye_color_idx):
        c = cls(name, gender, class_id, skin_idx, hair_style,
                hair_color_idx, eye_color_idx)
        # give and auto-equip the class starter kit
        for iid in starter_kit(class_id):
            c.add_item(iid)
        for iid in list(c.inventory.keys()):
            item = ITEMS[iid]
            if item.kind in ("armor", "weapon") and c.equipment.get(item.slot) is None:
                c.equip(iid)
        c.full_restore()
        return c
