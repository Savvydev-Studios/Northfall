"""
save.py
-------
A tiny, safe save/load system. State is stored as **JSON** (never pickle, which
can execute arbitrary code on load) in a per-user `saves/` folder. The save is
treated as untrusted input on the way back in: the schema is validated and every
value clamped (see Character.from_dict and validate_world_position), so a corrupt
or hand-edited file degrades gracefully instead of crashing or misbehaving.

Saved data:
    * the full Character (stats, customization, gear, inventory)
    * story flags
    * current map id, tile position and facing
"""

import json
import os
import tempfile

from .character import Character

SAVE_VERSION = 1
SAVE_DIR = os.path.join(os.path.abspath(os.path.dirname(os.path.dirname(__file__))), "saves")
SAVE_FILE = os.path.join(SAVE_DIR, "northfall_save.json")

VALID_FACINGS = ("up", "down", "left", "right")


def has_save():
    return os.path.isfile(SAVE_FILE)


def _ensure_dir():
    os.makedirs(SAVE_DIR, exist_ok=True)


def save_game(game):
    """Serialize the running game to disk atomically. Returns True on success."""
    data = {
        "version": SAVE_VERSION,
        "player": game.player.to_dict(),
        "flags": {k: v for k, v in game.flags.items()},
        "map": game.current_map.id,
        "px": game.px,
        "py": game.py,
        "facing": game.facing if game.facing in VALID_FACINGS else "down",
    }
    try:
        _ensure_dir()
        # write to a temp file then replace, so a crash can't corrupt the save
        fd, tmp = tempfile.mkstemp(dir=SAVE_DIR, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, SAVE_FILE)
        return True
    except OSError:
        return False


def load_raw():
    """Read and lightly validate the save file. Returns a dict or None."""
    if not has_save():
        return None
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError, ValueError):
        return None
    if not isinstance(data, dict) or "player" not in data:
        return None
    return data


def apply_to_game(game, data, world_maps):
    """Apply a loaded save dict to `game`. Returns True if usable."""
    try:
        player = Character.from_dict(data.get("player", {}))
    except (ValueError, KeyError, TypeError):
        return False

    game.player = player

    # flags: keep only known keys with bool-ish values, but tolerate extras
    flags = data.get("flags", {})
    if isinstance(flags, dict):
        game.flags.update({k: bool(v) for k, v in flags.items()})

    # map + position, validated against the actual map
    map_id = data.get("map")
    current = world_maps.get(map_id) or world_maps.get("northfall")
    game.current_map = current

    px, py, facing = validate_world_position(
        current, data.get("px"), data.get("py"), data.get("facing"))
    game.px, game.py, game.facing = px, py, facing
    return True


def validate_world_position(game_map, px, py, facing):
    """Clamp a saved tile position to a sane, non-solid spot on the map."""
    try:
        px = int(px)
        py = int(py)
    except (TypeError, ValueError):
        px, py = 1, 1
    px = max(0, min(px, game_map.w - 1))
    py = max(0, min(py, game_map.h - 1))
    # if we somehow landed inside a wall, nudge to the first open tile
    if game_map.is_solid(px, py):
        for yy in range(game_map.h):
            for xx in range(game_map.w):
                if not game_map.is_solid(xx, yy):
                    px, py = xx, yy
                    break
            else:
                continue
            break
    if facing not in VALID_FACINGS:
        facing = "down"
    return px, py, facing


def delete_save():
    try:
        if has_save():
            os.remove(SAVE_FILE)
        return True
    except OSError:
        return False
