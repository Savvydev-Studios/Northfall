"""
equipment.py
------------
Items, weapons and armor. Armor pieces carry a `style` tag plus colors; the
actual on-body appearance is resolved in assets.py, which combines:

    armor piece   x  character gender  x  character class silhouette

so the *same* breastplate sits differently on a broad Knight than on a slender
Mage, and a "robe" body slot drapes to the ankles for women's cuts while a
"tunic" stops at the hip. This module only holds *data*; drawing lives in assets.
"""

from dataclasses import dataclass, field


@dataclass
class Item:
    id: str
    name: str
    description: str
    kind: str                       # "consumable" | "armor" | "weapon" | "key"
    slot: str = ""                  # head/body/legs/weapon/accessory (equipment)
    style: str = ""                 # rendering style tag (assets.py reads this)
    color: tuple = (160, 160, 170)
    trim: tuple = (220, 220, 230)
    # stat bonuses
    hp: int = 0
    mp: int = 0
    attack: int = 0
    defense: int = 0
    magic: int = 0
    speed: int = 0
    # consumable effect
    heal_hp: int = 0
    heal_mp: int = 0
    price: int = 0


ITEMS = {
    # ---- consumables ----------------------------------------------------
    "potion": Item("potion", "Potion", "Restores 30 HP.", "consumable",
                   heal_hp=30, price=20),
    "hi_potion": Item("hi_potion", "Hi-Potion", "Restores 80 HP.", "consumable",
                      heal_hp=80, price=60),
    "ether": Item("ether", "Ether", "Restores 25 MP.", "consumable",
                  heal_mp=25, price=50),
    "warm_bread": Item("warm_bread", "Warm Bread", "A Northfall staple. Heals 15 HP.",
                       "consumable", heal_hp=15, price=8),

    # ---- weapons --------------------------------------------------------
    "iron_sword": Item("iron_sword", "Iron Sword", "A reliable blade.", "weapon",
                       slot="weapon", style="sword", color=(190, 196, 210),
                       attack=4, price=80),
    "oak_staff": Item("oak_staff", "Oak Staff", "Channels frost-runes.", "weapon",
                      slot="weapon", style="staff", color=(120, 86, 56),
                      magic=4, mp=4, price=80),
    "hunters_bow": Item("hunters_bow", "Hunter's Bow", "Light and quick.", "weapon",
                        slot="weapon", style="bow", color=(140, 100, 60),
                        attack=3, speed=3, price=80),
    "warhammer": Item("warhammer", "Warhammer", "Crushing two-hander.", "weapon",
                      slot="weapon", style="axe", color=(150, 150, 160),
                      attack=7, speed=-2, price=140),

    # ---- head -----------------------------------------------------------
    "leather_cap": Item("leather_cap", "Leather Cap", "Simple protection.", "armor",
                        slot="head", style="cap", color=(120, 84, 52),
                        defense=1, price=30),
    "iron_helm": Item("iron_helm", "Iron Helm", "Full visored helm.", "armor",
                      slot="head", style="helm", color=(176, 182, 196),
                      defense=3, price=90),
    "mage_hood": Item("mage_hood", "Mage Hood", "Rune-stitched hood.", "armor",
                      slot="head", style="hood", color=(78, 70, 140), trim=(150, 200, 240),
                      magic=2, mp=3, price=90),
    "circlet": Item("circlet", "Holy Circlet", "A band of warm gold.", "armor",
                    slot="head", style="circlet", color=(220, 180, 90),
                    magic=2, defense=1, price=110),

    # ---- body -----------------------------------------------------------
    "leather_vest": Item("leather_vest", "Leather Vest", "Flexible armor.", "armor",
                         slot="body", style="vest", color=(132, 92, 56),
                         defense=2, speed=1, price=60),
    "iron_plate": Item("iron_plate", "Iron Breastplate", "Heavy and sturdy.", "armor",
                       slot="body", style="plate", color=(182, 188, 202), trim=(220, 200, 120),
                       defense=5, speed=-1, hp=8, price=150),
    "mage_robe": Item("mage_robe", "Frostweave Robe", "Flowing enchanted cloth.", "armor",
                      slot="body", style="robe", color=(70, 62, 130), trim=(150, 200, 240),
                      magic=4, mp=6, price=150),
    "cleric_garb": Item("cleric_garb", "Cleric's Garb", "Blessed vestments.", "armor",
                        slot="body", style="garb", color=(208, 204, 188), trim=(220, 180, 90),
                        magic=3, defense=2, price=140),

    # ---- legs -----------------------------------------------------------
    "cloth_pants": Item("cloth_pants", "Cloth Trousers", "Basic legwear.", "armor",
                        slot="legs", style="pants", color=(92, 80, 68),
                        defense=1, price=20),
    "iron_greaves": Item("iron_greaves", "Iron Greaves", "Plated leg guards.", "armor",
                         slot="legs", style="greaves", color=(168, 174, 188),
                         defense=3, speed=-1, price=80),
    "leather_leggings": Item("leather_leggings", "Leather Leggings", "Quiet and supple.",
                             "armor", slot="legs", style="leggings", color=(116, 80, 50),
                             defense=2, speed=1, price=60),

    # ---- accessory ------------------------------------------------------
    "warding_charm": Item("warding_charm", "Warding Charm", "Wards off the frost.",
                          "armor", slot="accessory", style="charm", color=(150, 200, 240),
                          magic=2, defense=1, price=120),

    # ---- key items ------------------------------------------------------
    "warding_mark": Item("warding_mark", "Warding Mark", "A glowing sigil burned "
                         "into your palm. It hums near the cold.", "key"),
    "glacier_key": Item("glacier_key", "Glacier Key", "Carved from blue ice; opens "
                        "the door beneath the falls.", "key"),
}


def starter_kit(class_id: str):
    """Return a list of item ids a new character of `class_id` begins with."""
    common = ["potion", "potion", "warm_bread", "cloth_pants"]
    by_class = {
        "knight": ["iron_sword", "leather_vest", "leather_cap"],
        "ranger": ["hunters_bow", "leather_vest", "leather_leggings"],
        "mage":   ["oak_staff", "mage_robe", "mage_hood", "ether"],
        "cleric": ["oak_staff", "cleric_garb", "circlet"],
    }
    return common + by_class.get(class_id, [])
