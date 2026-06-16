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

    # ---- serialization (for save/load) --------------------------------
    def to_dict(self):
        return {
            "name": self.name,
            "gender": self.gender,
            "class_id": self.class_id,
            "skin_idx": self.skin_idx,
            "hair_style": self.hair_style,
            "hair_color_idx": self.hair_color_idx,
            "eye_color_idx": self.eye_color_idx,
            "level": self.level,
            "xp": self.xp,
            "gold": self.gold,
            "equipment": dict(self.equipment),
            "inventory": dict(self.inventory),
            "cur_hp": self.cur_hp,
            "cur_mp": self.cur_mp,
        }

    @classmethod
    def from_dict(cls, d):
        """Rebuild a Character from a (possibly untrusted) save dict.

        Every field is validated/clamped so a hand-edited or corrupt save can
        never crash the game or smuggle in bogus item/class ids.
        """
        if not isinstance(d, dict):
            raise ValueError("save data is not an object")

        def _int(v, lo, hi, default):
            try:
                return max(lo, min(hi, int(v)))
            except (TypeError, ValueError):
                return default

        gender = d.get("gender") if d.get("gender") in S.GENDERS else "male"
        class_id = d.get("class_id") if d.get("class_id") in CLASSES else "knight"
        hair_style = d.get("hair_style") if d.get("hair_style") in S.HAIRSTYLES else "short"

        c = cls(
            name=d.get("name", "Ari"),
            gender=gender,
            class_id=class_id,
            skin_idx=_int(d.get("skin_idx"), 0, len(S.SKIN_TONES) - 1, 0),
            hair_style=hair_style,
            hair_color_idx=_int(d.get("hair_color_idx"), 0, len(S.HAIR_COLORS) - 1, 0),
            eye_color_idx=_int(d.get("eye_color_idx"), 0, len(S.EYE_COLORS) - 1, 0),
        )
        c.level = _int(d.get("level"), 1, 99, 1)
        c.xp = _int(d.get("xp"), 0, 10 ** 9, 0)
        c.gold = _int(d.get("gold"), 0, 10 ** 9, 50)

        # equipment: only accept ids that exist and fit the slot
        equip = d.get("equipment", {})
        if isinstance(equip, dict):
            for slot in c.equipment:
                iid = equip.get(slot)
                if iid in ITEMS and ITEMS[iid].slot == slot:
                    c.equipment[slot] = iid

        # inventory: only known items, positive counts
        inv = d.get("inventory", {})
        if isinstance(inv, dict):
            for iid, n in inv.items():
                if iid in ITEMS:
                    n = _int(n, 0, 999, 0)
                    if n > 0:
                        c.inventory[iid] = n

        c.cur_hp = _int(d.get("cur_hp"), 0, c.max_hp, c.max_hp)
        c.cur_mp = _int(d.get("cur_mp"), 0, c.max_mp, c.max_mp)
        return c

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
