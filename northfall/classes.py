"""
classes.py
----------
Playable classes for Northfall. Each class defines base stats, per-level growth,
a signature palette (used when an armor piece doesn't override it) and a list of
skills. Skills reference entries in battle.SKILLS by id.

Classes also carry an `armor_silhouette` hint that assets.py uses so a Knight in
plate looks bulky while a Mage in the same "slot" wears flowing robes.
"""

from dataclasses import dataclass, field


@dataclass
class CharacterClass:
    id: str
    name: str
    description: str
    # base stats
    hp: int
    mp: int
    attack: int
    defense: int
    magic: int
    speed: int
    # growth per level
    hp_growth: int
    mp_growth: int
    atk_growth: int
    def_growth: int
    mag_growth: int
    spd_growth: int
    skills: list = field(default_factory=list)
    # rendering hints
    cloth_color: tuple = (90, 90, 110)
    trim_color: tuple = (210, 210, 220)
    armor_silhouette: str = "medium"   # "bulky" | "medium" | "robe" | "light"
    weapon: str = "sword"              # sword | staff | dagger | bow | axe


CLASSES = {
    "knight": CharacterClass(
        id="knight", name="Knight",
        description="A steadfast warrior in heavy plate. High HP and defense; "
                    "protects allies and endures punishment.",
        hp=42, mp=8, attack=12, defense=11, magic=3, speed=6,
        hp_growth=9, mp_growth=2, atk_growth=3, def_growth=3, mag_growth=1, spd_growth=1,
        skills=["slash", "shield_bash", "guard", "rallying_cry"],
        cloth_color=(108, 116, 140), trim_color=(220, 200, 120),
        armor_silhouette="bulky", weapon="sword",
    ),
    "mage": CharacterClass(
        id="mage", name="Mage",
        description="A scholar of the old frost-runes. Fragile in body but "
                    "commands devastating elemental magic.",
        hp=26, mp=28, attack=5, defense=5, magic=13, speed=8,
        hp_growth=5, mp_growth=7, atk_growth=1, def_growth=1, mag_growth=4, spd_growth=2,
        skills=["firebolt", "frost_lance", "arcane_ward", "meditate"],
        cloth_color=(72, 64, 132), trim_color=(150, 200, 240),
        armor_silhouette="robe", weapon="staff",
    ),
    "ranger": CharacterClass(
        id="ranger", name="Ranger",
        description="A swift hunter of the northern wilds. Strikes first and "
                    "often, with keen aim and woodland tricks.",
        hp=32, mp=14, attack=10, defense=7, magic=6, speed=12,
        hp_growth=6, mp_growth=4, atk_growth=3, def_growth=2, mag_growth=2, spd_growth=3,
        skills=["aimed_shot", "twin_strike", "snare", "focus"],
        cloth_color=(70, 104, 72), trim_color=(150, 120, 80),
        armor_silhouette="light", weapon="bow",
    ),
    "cleric": CharacterClass(
        id="cleric", name="Cleric",
        description="A keeper of warm light. Heals wounds, banishes the cold "
                    "and smites the hollow with holy force.",
        hp=34, mp=22, attack=7, defense=8, magic=11, speed=7,
        hp_growth=6, mp_growth=6, atk_growth=2, def_growth=2, mag_growth=3, spd_growth=2,
        skills=["smite", "heal", "blessing", "purify"],
        cloth_color=(200, 196, 180), trim_color=(220, 180, 90),
        armor_silhouette="medium", weapon="staff",
    ),
}

CLASS_ORDER = ["knight", "ranger", "mage", "cleric"]
