"""
entities.py
-----------
Enemies and bosses, plus the Enemy combatant wrapper used by battle.py. Enemies
are procedurally drawn (no art files) and bosses get larger, fancier sprites and
scripted move-sets.
"""

import math
import random
import pygame

from .assets import surface, _shade


# ----------------------------------------------------------------------------
# Enemy data
# ----------------------------------------------------------------------------
class EnemyType:
    def __init__(self, id, name, hp, attack, defense, magic, speed, xp, gold,
                 element="physical", color=(150, 150, 160), shape="blob",
                 skills=None, is_boss=False, drops=None, intro=""):
        self.id = id
        self.name = name
        self.hp = hp
        self.attack = attack
        self.defense = defense
        self.magic = magic
        self.speed = speed
        self.xp = xp
        self.gold = gold
        self.element = element
        self.color = color
        self.shape = shape
        self.skills = skills or []
        self.is_boss = is_boss
        self.drops = drops or []
        self.intro = intro


ENEMIES = {
    # --- common encounters ---------------------------------------------
    "frost_wisp": EnemyType("frost_wisp", "Frost Wisp", 18, 6, 2, 8, 9, 8, 6,
                            element="frost", color=(150, 200, 240), shape="wisp",
                            drops=["potion"]),
    "snow_wolf": EnemyType("snow_wolf", "Snow Wolf", 26, 9, 4, 1, 11, 12, 9,
                           color=(210, 220, 230), shape="wolf", drops=["warm_bread"]),
    "hollow_thrall": EnemyType("hollow_thrall", "Hollow Thrall", 30, 8, 6, 3, 5, 14, 11,
                               color=(90, 96, 110), shape="thrall", drops=["potion"]),
    "ice_golem": EnemyType("ice_golem", "Ice Golem", 48, 11, 10, 2, 4, 22, 18,
                           element="frost", color=(168, 208, 232), shape="golem",
                           drops=["ether"]),

    # --- bosses ---------------------------------------------------------
    "frostwarden": EnemyType(
        "frostwarden", "Frostwarden Kael", 120, 14, 9, 12, 10, 90, 120,
        element="frost", color=(120, 170, 220), shape="warden", is_boss=True,
        skills=["frost_lance", "guard"], drops=["glacier_key", "hi_potion"],
        intro="A knight sheathed in living ice blocks the falls. 'Turn back, "
              "marked one. The Long Winter must be allowed to finish.'"),
    "hollow_king": EnemyType(
        "hollow_king", "The Hollow King", 260, 19, 13, 18, 12, 300, 400,
        element="frost", color=(70, 78, 96), shape="king", is_boss=True,
        skills=["frost_lance", "firebolt", "rallying_cry"],
        drops=["hi_potion", "hi_potion"],
        intro="Beneath the glacier, a crowned shadow rises from the throne of "
              "ice. 'I was the first to be saved from death. Let me save you all.'"),
}


# ----------------------------------------------------------------------------
# combatant wrapper (mirrors the parts of Character battle.py touches)
# ----------------------------------------------------------------------------
class EnemyCombatant:
    def __init__(self, etype: EnemyType, level_bonus=0):
        self.etype = etype
        self.name = etype.name
        self.max_hp = etype.hp + level_bonus * 4
        self.cur_hp = self.max_hp
        self.cur_mp = 50
        self.max_mp = 50
        self._atk = etype.attack + level_bonus
        self._def = etype.defense + level_bonus
        self._mag = etype.magic + level_bonus
        self._spd = etype.speed
        self.buffs = {}  # stat -> [amount, turns]

    # battle.py reads these like Character properties
    @property
    def attack(self):
        return self._atk + self._buff("attack")

    @property
    def defense(self):
        return self._def + self._buff("defense")

    @property
    def magic(self):
        return self._mag

    @property
    def speed(self):
        return self._spd + self._buff("speed")

    def _buff(self, stat):
        return self.buffs.get(stat, [0, 0])[0]

    def is_alive(self):
        return self.cur_hp > 0

    def choose_action(self):
        """Simple AI: bosses use skills ~50% of the time, else attack."""
        if self.etype.skills and self.cur_mp >= 5 and random.random() < 0.5:
            return ("skill", random.choice(self.etype.skills))
        return ("attack", None)

    def tick_buffs(self):
        for stat in list(self.buffs.keys()):
            self.buffs[stat][1] -= 1
            if self.buffs[stat][1] <= 0:
                del self.buffs[stat]


# ----------------------------------------------------------------------------
# enemy sprites (procedural)
# ----------------------------------------------------------------------------
def build_enemy_sprite(etype: EnemyType):
    size = 48 if etype.is_boss else 32
    s = surface(size, size)
    c = etype.color
    cd = _shade(c, -35)
    ch = _shade(c, 35)
    cx = size // 2
    shape = etype.shape

    if shape == "wisp":
        pygame.draw.circle(s, c, (cx, cx), size // 3)
        pygame.draw.circle(s, ch, (cx - 2, cx - 2), size // 6)
        for a in range(0, 360, 45):
            x = cx + int(math.cos(math.radians(a)) * size // 3)
            y = cx + int(math.sin(math.radians(a)) * size // 3)
            pygame.draw.circle(s, ch, (x, y), 2)
    elif shape == "wolf":
        pygame.draw.ellipse(s, c, (4, cx, size - 8, size // 2 - 4))
        pygame.draw.circle(s, c, (size - 9, cx + 2), 6)            # head
        pygame.draw.polygon(s, cd, [(size - 12, cx - 3), (size - 9, cx - 6), (size - 7, cx - 2)])  # ear
        pygame.draw.circle(s, (220, 60, 60), (size - 7, cx + 1), 1)  # eye
        for lx in (8, 14, size - 16, size - 10):
            pygame.draw.rect(s, cd, (lx, size - 8, 2, 6))
    elif shape == "thrall":
        pygame.draw.rect(s, c, (cx - 6, 10, 12, 18))
        pygame.draw.circle(s, c, (cx, 8), 5)
        pygame.draw.circle(s, (180, 220, 255), (cx - 2, 8), 1)
        pygame.draw.circle(s, (180, 220, 255), (cx + 2, 8), 1)
        pygame.draw.line(s, cd, (cx - 6, 14), (cx - 10, 22), 2)
        pygame.draw.line(s, cd, (cx + 6, 14), (cx + 10, 22), 2)
    elif shape == "golem":
        pygame.draw.rect(s, c, (cx - 9, 10, 18, 20))
        pygame.draw.rect(s, ch, (cx - 9, 10, 18, 20), 1)
        pygame.draw.rect(s, c, (cx - 6, 4, 12, 8))
        pygame.draw.rect(s, (90, 150, 200), (cx - 4, 6, 3, 2))
        pygame.draw.rect(s, (90, 150, 200), (cx + 1, 6, 3, 2))
        pygame.draw.rect(s, cd, (cx - 12, 12, 4, 12))
        pygame.draw.rect(s, cd, (cx + 8, 12, 4, 12))
    elif shape == "warden":
        # armored ice-knight
        pygame.draw.rect(s, c, (cx - 9, 16, 18, 22))
        pygame.draw.polygon(s, ch, [(cx - 12, 18), (cx - 6, 16), (cx - 6, 24), (cx - 12, 24)])
        pygame.draw.polygon(s, ch, [(cx + 12, 18), (cx + 6, 16), (cx + 6, 24), (cx + 12, 24)])
        pygame.draw.rect(s, c, (cx - 5, 6, 10, 12))            # helm
        pygame.draw.rect(s, (40, 60, 90), (cx - 4, 11, 8, 2))   # visor
        pygame.draw.line(s, (200, 230, 255), (cx + 12, 6), (cx + 12, 34), 2)  # icy blade
    elif shape == "king":
        pygame.draw.polygon(s, c, [(cx - 12, size), (cx - 8, 14), (cx + 8, 14), (cx + 12, size)])  # cloak
        pygame.draw.rect(s, cd, (cx - 6, 12, 12, 16))
        pygame.draw.circle(s, c, (cx, 12), 6)
        # crown
        for dx in (-5, -2, 1, 4):
            pygame.draw.polygon(s, (220, 200, 120), [(cx + dx, 8), (cx + dx + 1, 3), (cx + dx + 3, 8)])
        pygame.draw.circle(s, (150, 200, 255), (cx - 2, 12), 1)
        pygame.draw.circle(s, (150, 200, 255), (cx + 2, 12), 1)
    else:  # blob
        pygame.draw.circle(s, c, (cx, cx), size // 3)
        pygame.draw.circle(s, cd, (cx, cx), size // 3, 1)
    return s


def make_enemy(enemy_id, level_bonus=0):
    return EnemyCombatant(ENEMIES[enemy_id], level_bonus)
