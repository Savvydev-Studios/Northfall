"""
world.py
--------
Tile maps, NPCs, warps and random-encounter zones. Maps are plain text grids so
they're easy to read and edit; the LEGEND maps each character to a tile kind plus
its solid / encounter flags. NPCs (including bosses) live in a separate list so
they can stand on walkable tiles and carry a story id that story.py resolves.
"""

import random

# tile char -> (asset kind, solid, is_encounter)
LEGEND = {
    "G": ("grass", False, False),
    ".": ("path", False, False),
    "S": ("snow", False, False),
    "I": ("ice", False, False),
    "F": ("flower", False, False),
    "g": ("tallgrass", False, True),
    "s": ("snow", False, True),     # snowy encounter ground
    "T": ("tree", True, False),
    "W": ("water", True, False),
    "#": ("wall", True, False),
    "R": ("roof", True, False),
    "D": ("door", False, False),
    "N": ("sign", True, False),
    "=": ("bridge", False, False),
}


class NPC:
    def __init__(self, npc_id, x, y, color, name="", facing="down",
                 sprite="person", story_id=None, wander=False, solid=True):
        self.id = npc_id
        self.x, self.y = x, y
        self.color = color
        self.name = name
        self.facing = facing
        self.sprite = sprite           # "person" | "boss" | "object"
        self.story_id = story_id or npc_id
        self.wander = wander
        self.solid = solid
        self.visible = True


class GameMap:
    def __init__(self, map_id, name, rows, npcs=None, warps=None,
                 encounters=None, encounter_rate=0.10, music_tone=(60, 80, 130),
                 on_enter=None):
        self.id = map_id
        self.name = name
        self.rows = rows
        self.w = max(len(r) for r in rows)
        self.h = len(rows)
        # pad rows so the grid is rectangular
        self.grid = [r.ljust(self.w, "T") for r in rows]
        self.npcs = npcs or []
        self.warps = warps or {}          # (x, y) -> (map_id, dx, dy)
        self.encounters = encounters or []
        self.encounter_rate = encounter_rate
        self.music_tone = music_tone
        self.on_enter = on_enter          # optional story flag/event id

    def tile_at(self, x, y):
        if 0 <= y < self.h and 0 <= x < self.w:
            return self.grid[y][x]
        return "T"

    def kind_at(self, x, y):
        return LEGEND.get(self.tile_at(x, y), ("grass", False, False))[0]

    def is_solid(self, x, y):
        ch = self.tile_at(x, y)
        if LEGEND.get(ch, ("", True, False))[1]:
            return True
        for npc in self.npcs:
            if npc.visible and npc.solid and npc.x == x and npc.y == y:
                return True
        return False

    def is_encounter(self, x, y):
        return LEGEND.get(self.tile_at(x, y), ("", False, False))[2]

    def npc_at(self, x, y):
        for npc in self.npcs:
            if npc.visible and npc.x == x and npc.y == y:
                return npc
        return None

    def roll_encounter(self):
        if self.encounters and random.random() < self.encounter_rate:
            return random.choice(self.encounters)
        return None


# ----------------------------------------------------------------------------
# Map: Northfall town
# ----------------------------------------------------------------------------
NORTHFALL_ROWS = [
    "TTTTTTTTTgggTTTTTTTT",
    "TTTTTTTTTg.gTTTTTTTT",
    "TGGGGGGGGG.GGGGGGGGT",
    "TGRRRGGGGG.GGGRRRGGT",
    "TG#D#GGFGG.GGF#D#GGT",
    "TG###GGGGG.GGG###GGT",
    "TGGGGGGGG..GGGGGGGGT",
    "TGGFGGG....GGGGFFGGT",
    "TGGGGGG.NG.GGGGGGGGT",
    "TGRRRGG.GG.GGRRRRGGT",
    "TG#D#GG.GG.GGD###RGT",
    "TG###GG.GG.GG####RGT",
    "TGGGGGGGGGGGGGGGGGGT",
    "TGGGGGGGGGGGGGGGGGGT",
    "TTTTTTTTTTTTTTTTTTTT",
]

# ----------------------------------------------------------------------------
# Map: Frostwood (the wilds north of town)
# ----------------------------------------------------------------------------
FROSTWOOD_ROWS = [
    "TTTTTTTTT=TTTTTTTTTT",   # bridge to the glacier (col 9)
    "TsssssssWsWssssssssT",   # 1-wide choke; Frostwarden stands on col 9
    "TssssssssssssssssssT",
    "TssTssssssssssssTssT",
    "TssssssssssssssssssT",
    "TsssssTssssssTsssssT",
    "TssssssssssssssssssT",
    "TssssssssssssssssssT",
    "TssTssssssssssssTssT",
    "TssssssssssssssssssT",
    "TssssssTssssTssssssT",
    "TssssssssssssssssssT",
    "TssssssssssssssssssT",
    "TssssssssssssssssssT",
    "TTTTTTTTT..TTTTTTTTT",   # gate back to Northfall (cols 9-10)
]

# ----------------------------------------------------------------------------
# Map: The Glacier (beneath the falls)
# ----------------------------------------------------------------------------
GLACIER_ROWS = [
    "####################",
    "#IIIIIIIIIIIIIIIIII#",
    "#IIssIIIIIIIIIIssII#",
    "#IIssIIIIIIIIIIssII#",
    "#IIIIIIII..IIIIIIII#",
    "#IIIIIIII..IIIIIIII#",
    "#IIssIIII..IIIIssII#",
    "#IIssIIII..IIIIssII#",
    "#IIIIIIII..IIIIIIII#",
    "#IIIIIIII..IIIIIIII#",
    "#IIIIssIIIIIIssIIII#",
    "#IIIIssIIIIIIssIIII#",
    "#IIIIIIII..IIIIIIII#",
    "#IIIIIIII..IIIIIIII#",
    "####################",
]


def build_world():
    """Construct and return {map_id: GameMap}. NPC story ids resolve in story.py."""
    maps = {}

    northfall = GameMap(
        "northfall", "Northfall Village", NORTHFALL_ROWS,
        npcs=[
            NPC("elder", 9, 8, (210, 200, 160), "Elder Maren", sprite="person",
                story_id="elder"),
            NPC("mother", 3, 6, (200, 150, 170), "Mother", story_id="mother"),
            NPC("smith", 15, 6, (150, 120, 90), "Smith Bramm", story_id="smith"),
            NPC("guard", 8, 2, (120, 140, 200), "Gate Guard", facing="down",
                story_id="guard"),
            NPC("kid", 6, 12, (160, 200, 160), "Village Child", wander=True,
                story_id="kid"),
        ],
        warps={
            (10, 1): ("frostwood", 9, 13),
        },
        encounter_rate=0.0,
        music_tone=(70, 96, 150),
    )

    frostwood = GameMap(
        "frostwood", "The Frostwood", FROSTWOOD_ROWS,
        npcs=[
            # The Frostwarden blocks the bridge to the glacier.
            NPC("frostwarden", 9, 1, (120, 170, 220), "Frostwarden Kael",
                sprite="boss", facing="down", story_id="frostwarden"),
            NPC("hermit", 5, 9, (170, 160, 140), "Old Hermit", story_id="hermit"),
        ],
        warps={
            (9, 14): ("northfall", 10, 2),
            (10, 14): ("northfall", 10, 2),
            (9, 0): ("glacier", 9, 12),
        },
        encounters=["frost_wisp", "snow_wolf", "snow_wolf", "hollow_thrall"],
        encounter_rate=0.12,
        music_tone=(60, 78, 120),
    )

    glacier = GameMap(
        "glacier", "The Glacier Deep", GLACIER_ROWS,
        npcs=[
            NPC("hollow_king", 9, 2, (70, 78, 96), "The Hollow King",
                sprite="boss", facing="down", story_id="hollow_king"),
        ],
        warps={
            (9, 13): ("frostwood", 9, 2),
            (10, 13): ("frostwood", 9, 2),
        },
        encounters=["hollow_thrall", "ice_golem", "snow_wolf"],
        encounter_rate=0.14,
        music_tone=(50, 60, 100),
    )

    maps["northfall"] = northfall
    maps["frostwood"] = frostwood
    maps["glacier"] = glacier
    return maps
