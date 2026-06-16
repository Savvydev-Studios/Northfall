"""
skills.py
---------
Skill definitions referenced by classes.py and used by battle.py. A skill is
pure data describing cost, power and effect; battle.py interprets `kind`.

kind:
    "attack"  -> physical, scales with attack vs defense
    "magic"   -> elemental, scales with magic
    "heal"    -> restores HP to the user
    "buff"    -> temporary stat change on the user
    "debuff"  -> temporary stat change on the enemy
"""

from dataclasses import dataclass


@dataclass
class Skill:
    id: str
    name: str
    mp_cost: int
    kind: str
    power: int = 0
    element: str = "physical"
    desc: str = ""
    # buff/debuff helpers
    stat: str = ""
    amount: int = 0
    duration: int = 3


SKILLS = {
    # --- Knight ---------------------------------------------------------
    "slash": Skill("slash", "Slash", 0, "attack", power=10, desc="A basic sword strike."),
    "shield_bash": Skill("shield_bash", "Shield Bash", 4, "attack", power=14,
                         desc="Heavy blow that can stagger."),
    "guard": Skill("guard", "Guard", 2, "buff", stat="defense", amount=6, duration=2,
                   desc="Raise defense for 2 turns."),
    "rallying_cry": Skill("rallying_cry", "Rallying Cry", 5, "buff", stat="attack",
                          amount=5, duration=3, desc="Raise attack for 3 turns."),

    # --- Mage -----------------------------------------------------------
    "firebolt": Skill("firebolt", "Firebolt", 5, "magic", power=16, element="fire",
                      desc="Hurl a bolt of flame."),
    "frost_lance": Skill("frost_lance", "Frost Lance", 7, "magic", power=20, element="frost",
                         desc="A spear of piercing ice."),
    "arcane_ward": Skill("arcane_ward", "Arcane Ward", 4, "buff", stat="defense",
                         amount=5, duration=3, desc="Shield of force."),
    "meditate": Skill("meditate", "Meditate", 0, "restore_mp", power=12,
                      desc="Recover some MP."),

    # --- Ranger ---------------------------------------------------------
    "aimed_shot": Skill("aimed_shot", "Aimed Shot", 3, "attack", power=15,
                        desc="A precise, powerful arrow."),
    "twin_strike": Skill("twin_strike", "Twin Strike", 5, "attack", power=9,
                         desc="Two quick hits.", amount=2),  # amount = number of hits
    "snare": Skill("snare", "Snare", 4, "debuff", stat="speed", amount=-5, duration=3,
                   desc="Slow the enemy."),
    "focus": Skill("focus", "Focus", 2, "buff", stat="attack", amount=4, duration=3,
                   desc="Sharpen your aim."),

    # --- Cleric ---------------------------------------------------------
    "smite": Skill("smite", "Smite", 5, "magic", power=15, element="holy",
                   desc="Holy light burns the wicked."),
    "heal": Skill("heal", "Heal", 6, "heal", power=35, desc="Mend your wounds."),
    "blessing": Skill("blessing", "Blessing", 5, "buff", stat="defense", amount=5,
                      duration=3, desc="A protective prayer."),
    "purify": Skill("purify", "Purify", 8, "magic", power=22, element="holy",
                    desc="Banish the hollow with radiance."),
}
