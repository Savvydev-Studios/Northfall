"""
settings.py
-----------
Global constants for Northfall: screen geometry, colors, tile sizes and the
customization palettes the character creator reads from.

Keeping these in one place makes balancing and re-skinning easy and avoids
"magic numbers" scattered across the codebase.
"""

# ----------------------------------------------------------------------------
# Display
# ----------------------------------------------------------------------------
TILE = 16                  # base tile size in virtual pixels (GBA / Emerald feel)
SCALE = 3                  # integer upscale so pixels stay crisp
VIRTUAL_W = 240            # GBA width
VIRTUAL_H = 160            # GBA height
SCREEN_W = VIRTUAL_W * SCALE
SCREEN_H = VIRTUAL_H * SCALE
FPS = 60
TITLE = "Northfall"

# ----------------------------------------------------------------------------
# A small Emerald-ish palette
# ----------------------------------------------------------------------------
BLACK = (16, 16, 24)
WHITE = (248, 248, 248)
UI_BG = (40, 56, 88)
UI_BG_DARK = (24, 32, 56)
UI_BORDER = (216, 224, 240)
UI_SHADOW = (96, 112, 152)
UI_ACCENT = (248, 208, 96)
# Emerald-style overworld palette
GRASS = (112, 176, 96)
GRASS_DARK = (80, 144, 80)
GRASS_LIGHT = (144, 200, 120)
PATH = (216, 192, 148)
PATH_DARK = (188, 160, 116)
PATH_LIGHT = (232, 212, 168)
WATER = (96, 160, 224)
WATER_DARK = (64, 120, 200)
WATER_LIGHT = (160, 208, 240)
TREE = (72, 144, 72)
TREE_DARK = (44, 104, 56)
TREE_LIGHT = (128, 188, 96)
TRUNK = (120, 84, 56)
SNOW = (232, 240, 248)
SNOW_DARK = (196, 210, 226)
ICE = (172, 212, 236)
WALL = (224, 200, 160)        # warm plaster
WALL_DARK = (168, 132, 96)    # timber frame
WINDOW = (128, 184, 208)
ROOF = (224, 152, 88)         # orange shingle
ROOF_DARK = (184, 104, 56)
ROOF_LIGHT = (244, 196, 140)

# ----------------------------------------------------------------------------
# Character customization palettes (creator iterates over these)
# ----------------------------------------------------------------------------
SKIN_TONES = [
    (255, 219, 172), (241, 194, 158), (224, 172, 138),
    (198, 134, 96), (161, 102, 71), (122, 75, 50), (86, 53, 38),
]

HAIR_COLORS = [
    (40, 30, 28),    # near black
    (92, 58, 40),    # brown
    (150, 95, 50),   # auburn
    (210, 170, 90),  # blonde
    (200, 60, 60),   # red
    (180, 180, 190), # silver
    (90, 120, 200),  # blue (fantasy)
    (150, 80, 180),  # violet (fantasy)
    (88, 168, 104),  # green (fantasy)
]

EYE_COLORS = [
    (70, 50, 40),    # brown
    (60, 110, 60),   # green
    (70, 110, 180),  # blue
    (120, 110, 120), # grey
    (160, 110, 40),  # amber
    (150, 60, 60),   # crimson
]

# Hairstyles are keyed by id; assets.py knows how to draw each id.
HAIRSTYLES = [
    "short", "long", "ponytail", "spiky", "bob", "buzz", "bald",
]

GENDERS = ["male", "female"]

# ----------------------------------------------------------------------------
# Input hardening
# ----------------------------------------------------------------------------
import re as _re

MAX_NAME_LEN = 12
_NAME_ALLOWED = _re.compile(r"[^A-Za-z0-9 .'\-]")   # whitelist of safe chars


def sanitize_name(raw, fallback="Ari"):
    """Reject oversized / malformed names: strip control & non-whitelisted
    characters, collapse whitespace, cap length, and fall back if empty.

    The character name is the only free-form text the player can enter, so it is
    the only input that needs sanitizing — everything else is fixed menu choices.
    """
    if not isinstance(raw, str):
        return fallback
    cleaned = _NAME_ALLOWED.sub("", raw)          # drop anything not whitelisted
    cleaned = _re.sub(r"\s+", " ", cleaned).strip()
    cleaned = cleaned[:MAX_NAME_LEN]
    return cleaned or fallback


def is_name_char(ch):
    """True if a single typed character is allowed in a name field."""
    return bool(ch) and ch.isprintable() and not _NAME_ALLOWED.search(ch)
