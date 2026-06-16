"""
Headless smoke test for Northfall.

Runs the whole game with SDL's dummy video driver (no window) and drives it
through the major systems to make sure nothing raises:

    * procedural sprites for every class x gender, every tile, every enemy
    * the title -> create -> overworld flow
    * dialogue command execution (elder gives the mark)
    * a normal random-encounter battle to victory (xp / drops / level up)
    * a boss battle + its post-battle story script
    * the pause menu: status screen, equipping gear (sprite rebuild)
    * reaching the ending via the final boss

Run:  python tests/smoke_test.py
"""

import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame

import northfall.settings as S
from northfall.character import Character
from northfall.classes import CLASS_ORDER
from northfall.assets import (build_paper_doll, build_overworld_sprites,
                              build_npc_sprite, tile)
from northfall.entities import ENEMIES, make_enemy, build_enemy_sprite
from northfall.world import build_world, LEGEND
from northfall.game import Game


def section(name):
    print(f"  [..] {name}", end="", flush=True)


def ok():
    print("\r  [OK]")


def press(game, key):
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=key, unicode=""))


def drive(game, frames=4000, key=pygame.K_RETURN, stop=None):
    """Spam a key and tick the game until `stop()` is true or frames run out."""
    for _ in range(frames):
        press(game, key)
        game.update(0.016)
        game.draw()
        if stop and stop():
            return True
    return False


def main():
    pygame.init()
    pygame.display.set_mode((S.SCREEN_W, S.SCREEN_H))

    # ---- 0. input hardening -------------------------------------------
    section("security: name input sanitization (oversized / malformed)")
    from northfall.settings import sanitize_name, is_name_char, MAX_NAME_LEN
    assert sanitize_name("   ") == "Ari"                  # blank -> fallback
    assert sanitize_name("A" * 99) == "A" * MAX_NAME_LEN  # capped
    assert sanitize_name("Bob<script>") == "Bobscript"    # markup stripped
    assert sanitize_name("na\x00me") == "name"            # control char stripped
    assert sanitize_name(1234) == "Ari"                   # non-str -> fallback
    assert is_name_char("a") and not is_name_char("\n")
    ok()

    # ---- 1. sprites ----------------------------------------------------
    section("sprites: every class x gender paper doll + overworld set")
    for cid in CLASS_ORDER:
        for g in S.GENDERS:
            for hs in S.HAIRSTYLES:
                c = Character.new_player("Test", g, cid, 2, hs, 3, 1)
                assert build_paper_doll(c, factor=4).get_width() > 0
            sprites = build_overworld_sprites(c)
            assert set(sprites) == {"up", "down", "left", "right"}
    ok()

    section("sprites: all tiles, all enemies, npc sprites")
    for k, _ in LEGEND.items():
        kind = LEGEND[k][0]
        assert tile(kind).get_width() == S.TILE
    for eid in ENEMIES:
        assert build_enemy_sprite(ENEMIES[eid]).get_width() > 0
    build_npc_sprite((150, 150, 150), "person")
    build_npc_sprite((150, 150, 150), "boss")
    ok()

    # ---- 2. world ------------------------------------------------------
    section("world: maps build, warps land on walkable tiles")
    world = build_world()
    for mid, m in world.items():
        for (wx, wy), (dst, dx, dy) in m.warps.items():
            dmap = world[dst]
            assert not dmap.is_solid(dx, dy), f"{mid} warp -> {dst} ({dx},{dy}) is solid!"
        for npc in m.npcs:
            assert m.tile_at(npc.x, npc.y) != "T", f"{npc.id} stuck in a tree"
    ok()

    # ---- 3. game flow --------------------------------------------------
    clock = pygame.time.Clock()
    game = Game(pygame.display.get_surface(), clock)

    section("flow: title -> create -> begin game")
    press(game, pygame.K_RETURN)          # leave title
    assert game.mode == "create"
    game.creator.on_finish(game.creator._make_char())  # finish creation
    assert game.mode == "overworld"
    drive(game, frames=200, stop=lambda: not game.msg.active)  # flush intro
    ok()

    section("flow: talk to Elder -> receive Warding Mark")
    game.start_dialogue("elder")
    drive(game, frames=300, stop=lambda: not game.msg.active and not game.cmd_queue)
    assert game.flags["has_mark"], "elder did not grant the mark"
    assert "warding_mark" in game.player.inventory
    ok()

    # ---- 4. normal battle ---------------------------------------------
    section("battle: random encounter to victory (xp + level)")
    start_lvl = game.player.level
    game.player.gain_xp(200)              # ensure we out-level a wolf -> win
    game._start_battle("snow_wolf")
    assert game.mode == "battle"
    drive(game, stop=lambda: game.mode == "overworld")
    assert game.mode == "overworld"
    assert game.player.level >= start_lvl
    ok()

    # ---- 5. boss battle + post-battle script ---------------------------
    section("battle: Frostwarden boss + post-battle story")
    game.player.gain_xp(2000)             # power up so the test wins deterministically
    game.player.full_restore()
    game.current_map = world["frostwood"]
    game.maps = world
    game.start_dialogue("frostwarden")
    drive(game, stop=lambda: game.flags["frostwarden_defeated"])
    drive(game, frames=400, stop=lambda: not game.msg.active and not game.cmd_queue)
    assert game.flags["frostwarden_defeated"]
    ok()

    # ---- 6. pause menu + equipment ------------------------------------
    section("menu: open, status screen, equip a piece (sprite rebuild)")
    game._open_menu()
    assert game.menu_mode == "root"
    game.menu_mode = "status"
    game.draw()                            # render status without error
    game.menu_mode = "root"
    game._enter_equip()
    game.player.add_item("iron_plate", 1)
    game._enter_equip()
    # pick the body slot then equip first available
    game._slots and None
    game.menu.index = game._slots.index("body")
    game._pick_equip_slot()
    if game._equip_ids:
        game.menu.index = 0
        game._do_equip_from_menu()
    game.menu_mode = None
    ok()

    # ---- 6b. save / load ----------------------------------------------
    section("save/load: round-trip + tamper resistance")
    from northfall import save
    # move somewhere distinctive and save
    game.current_map = world["frostwood"]
    game.px, game.py, game.facing = 6, 7, "left"
    game.player.gold = 777
    assert save.save_game(game), "save_game failed"
    assert save.has_save()
    raw = save.load_raw()
    assert raw and raw["player"]["gold"] == 777
    # apply into a fresh game
    g2 = Game(pygame.display.get_surface(), clock)
    g2.maps = world
    g2.flags = dict(__import__("northfall.story", fromlist=["x"]).DEFAULT_FLAGS)
    assert save.apply_to_game(g2, raw, world)
    assert g2.player.gold == 777
    assert g2.current_map.id == "frostwood"
    assert (g2.px, g2.py, g2.facing) == (6, 7, "left")
    assert g2.flags["frostwarden_defeated"]  # flag persisted
    # tampered / malformed save must not crash
    Character.from_dict({"class_id": "wizard?!", "gender": "??",
                         "level": "abc", "equipment": {"body": "nonexistent"},
                         "inventory": {"hack": 999, "potion": -5}})
    bad = save.apply_to_game(g2, {"player": "not-a-dict"}, world)
    assert bad is False
    save.delete_save()
    assert not save.has_save()
    ok()

    # ---- 7. ending -----------------------------------------------------
    section("flow: defeat Hollow King -> ending")
    game.player.gain_xp(5000)
    game.player.full_restore()
    game.current_map = world["glacier"]
    game.start_dialogue("hollow_king")
    drive(game, stop=lambda: game.flags["hollow_king_defeated"])
    drive(game, frames=600, stop=lambda: game.mode == "ending")
    assert game.mode == "ending", f"expected ending, got {game.mode}"
    ok()

    pygame.quit()
    print("\nAll smoke tests passed.")


if __name__ == "__main__":
    main()
