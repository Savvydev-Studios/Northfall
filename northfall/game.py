"""
game.py
-------
The top-level state machine and the overworld scene. Modes:

    title    -> press start
    create   -> Creator scene (character customization)
    overworld-> tile movement, NPCs, dialogue, random encounters, pause menu
    battle   -> Battle scene
    ending   -> closing crawl

The overworld interprets story command lists from story.py (say / flag / give /
heal / battle / warp / hide_npc / end) so dialogue can drive the whole plot.
"""

import pygame

from . import settings as S
from . import ui
from . import story
from . import save
from .assets import (tile, build_overworld_sprites, build_npc_sprite,
                     build_paper_doll, gradient_background)
from .world import build_world
from .entities import make_enemy, ENEMIES
from .battle import Battle
from .creator import Creator
from .classes import CLASSES
from .equipment import ITEMS

TILE_PX = S.TILE * S.SCALE
MOVE_TIME = 0.14
DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}


class Game:
    def __init__(self, screen, clock):
        self.screen = screen
        self.clock = clock
        self.running = True
        self.mode = "title"

        self.player = None
        self.flags = {}
        self.maps = None
        self.current_map = None

        self.msg = ui.MessageBox()
        self.creator = None
        self.battle = None
        self.battle_story = None
        self.cmd_queue = []
        self.cmd_story_id = None

        self._tile_cache = {}
        self._npc_cache = {}
        self.player_sprites = None

        self.title_bg = gradient_background(S.SCREEN_W, S.SCREEN_H, (24, 30, 60), (70, 110, 150))
        self.banner_timer = 0.0

        # menu
        self.menu_mode = None
        self.menu = None
        self._equip_slot = None

        # title menu (New Game / Continue / Quit)
        self.title_menu = None
        self._enter_title()

    # ================================================================
    # title
    # ================================================================
    def _enter_title(self):
        self.mode = "title"
        opts = ["New Game"]
        if save.has_save():
            opts.append("Continue")
        opts.append("Quit")
        self.title_menu = ui.Menu(opts, S.SCREEN_W // 2 - 120, 300,
                                  width=240, size=30, line_h=44)

    def _draw_title(self):
        sc = self.screen
        sc.blit(self.title_bg, (0, 0))
        # falling snow
        t = pygame.time.get_ticks() / 1000.0
        for i in range(60):
            x = (i * 53 + int(t * (15 + i % 7) * 4)) % S.SCREEN_W
            y = int((i * 91 + t * (40 + i % 5) * 12)) % S.SCREEN_H
            pygame.draw.circle(sc, (220, 235, 250), (x, y), 1 + (i % 2))
        ui.draw_text(sc, "NORTHFALL", (S.SCREEN_W // 2, 150), size=92,
                     color=S.UI_ACCENT, center=True)
        ui.draw_text(sc, "a tale of the Long Winter", (S.SCREEN_W // 2, 215),
                     size=26, color=(220, 230, 245), center=True)
        self.title_menu.draw(sc)
        ui.draw_text(sc, "Move: Arrows/WASD   Confirm: Z/Enter   "
                         "Cancel/Menu: X/Esc", (S.SCREEN_W // 2, S.SCREEN_H - 36),
                     size=20, color=(190, 200, 220), center=True)

    def _title_confirm(self):
        choice = self.title_menu.options[self.title_menu.index]
        if choice == "New Game":
            self.creator = Creator(self.screen, self._begin_game)
            self.mode = "create"
        elif choice == "Continue":
            self._continue_game()
        elif choice == "Quit":
            self.running = False

    # ================================================================
    # start a new game once the character exists
    # ================================================================
    def _begin_game(self, character):
        self.player = character
        self.flags = dict(story.DEFAULT_FLAGS)
        self.maps = build_world()
        self.current_map = self.maps["northfall"]
        self.px, self.py = 10, 11          # start near the south of the village
        self.facing = "up"
        self._enter_overworld(intro=story.intro_text(self.player))

    def _continue_game(self):
        data = save.load_raw()
        if not data:
            self.msg.show("No valid save was found.")
            return
        self.maps = build_world()
        self.flags = dict(story.DEFAULT_FLAGS)
        if not save.apply_to_game(self, data, self.maps):
            self.msg.show("That save file could not be read.")
            return
        # apply_to_game set player / flags / current_map / px,py,facing
        self._sync_defeated_bosses()
        self._enter_overworld(intro=None)

    def _enter_overworld(self, intro=None):
        self.moving = False
        self.move_progress = 0.0
        self.move_from = (self.px, self.py)
        self.move_to = (self.px, self.py)
        self.cam_x = 0
        self.cam_y = 0
        self.menu_mode = None
        self.menu = None
        self.cmd_queue = []
        self._npc_cache = {}
        self._rebuild_player_sprite()
        self._center_camera(snap=True)
        self.mode = "overworld"
        self.banner_timer = 2.5
        if intro:
            self.msg.show(intro)

    def _sync_defeated_bosses(self):
        """After loading, remove bosses the player has already beaten."""
        if self.flags.get("frostwarden_defeated"):
            self._hide_npc("frostwarden")
        if self.flags.get("hollow_king_defeated"):
            self._hide_npc("hollow_king")

    def _rebuild_player_sprite(self):
        raw = build_overworld_sprites(self.player)
        self.player_sprites = {
            d: [pygame.transform.scale(f, (f.get_width() * S.SCALE, f.get_height() * S.SCALE))
                for f in frames]
            for d, frames in raw.items()
        }

    # ================================================================
    # camera
    # ================================================================
    def _player_pixel(self):
        fx, fy = self.move_from
        tx, ty = self.move_to
        ix = fx + (tx - fx) * self.move_progress
        iy = fy + (ty - fy) * self.move_progress
        return ix * TILE_PX, iy * TILE_PX

    def _center_camera(self, snap=False):
        ppx, ppy = self._player_pixel()
        target_x = ppx - S.SCREEN_W // 2 + TILE_PX // 2
        target_y = ppy - S.SCREEN_H // 2 + TILE_PX // 2
        map_w = self.current_map.w * TILE_PX
        map_h = self.current_map.h * TILE_PX
        if map_w >= S.SCREEN_W:
            target_x = max(0, min(target_x, map_w - S.SCREEN_W))
        else:
            target_x = (map_w - S.SCREEN_W) // 2
        if map_h >= S.SCREEN_H:
            target_y = max(0, min(target_y, map_h - S.SCREEN_H))
        else:
            target_y = (map_h - S.SCREEN_H) // 2
        self.cam_x, self.cam_y = target_x, target_y

    # ================================================================
    # story command execution
    # ================================================================
    def enemy_intro(self, enemy_id):
        return ENEMIES[enemy_id].intro

    def start_dialogue(self, story_id):
        self.cmd_story_id = story_id
        self._run_commands(story.get_dialogue(story_id, self))

    def _run_commands(self, cmds):
        self.cmd_queue = list(cmds)
        self._next_command()

    def _next_command(self):
        if not self.cmd_queue:
            return
        cmd = self.cmd_queue.pop(0)
        op = cmd[0]
        if op == "say":
            self.msg.show(cmd[1], on_done=self._next_command)
            return
        elif op == "flag":
            self.flags[cmd[1]] = cmd[2]
        elif op == "give":
            count = cmd[2] if len(cmd) > 2 else 1
            self.player.add_item(cmd[1], count)
        elif op == "heal":
            self.player.full_restore()
        elif op == "hide_npc":
            self._hide_npc(cmd[1])
        elif op == "warp":
            self._do_warp(cmd[1], cmd[2], cmd[3])
        elif op == "battle":
            self._start_battle(cmd[1], story_id=self.cmd_story_id)
            return
        elif op == "end":
            self._start_ending()
            return
        self._next_command()

    def _hide_npc(self, npc_id):
        maps = self.maps.values() if self.maps else [self.current_map]
        for m in maps:
            for npc in m.npcs:
                if npc.id == npc_id:
                    npc.visible = False
                    npc.solid = False

    # ================================================================
    # battle
    # ================================================================
    def _start_battle(self, enemy_id, story_id=None):
        level_bonus = max(0, self.player.level - 1)
        enemy = make_enemy(enemy_id, level_bonus if not ENEMIES[enemy_id].is_boss else 0)
        self.battle_story = story_id
        self.battle = Battle(self.screen, self.player, enemy, self._battle_done)
        self.mode = "battle"

    def _battle_done(self, result):
        self.mode = "overworld"
        self.battle = None
        story_id = self.battle_story
        self.battle_story = None
        if result == "win" and story_id:
            self.cmd_story_id = story_id
            self._run_commands(story.get_post_battle(story_id, self))
        elif result == "lose":
            self._respawn()

    def _respawn(self):
        self.current_map = self.maps["northfall"]
        self.px, self.py = 9, 8
        self.move_from = self.move_to = (self.px, self.py)
        self.moving = False
        self.move_progress = 0.0
        self.facing = "down"
        self.player.full_restore()
        self._center_camera(snap=True)
        self.banner_timer = 2.0
        self.msg.show("You awaken back in Northfall, tended by Elder Maren.\f"
                      "'The cold nearly took you. Rest, then try again.'")

    # ================================================================
    # ending
    # ================================================================
    def _start_ending(self):
        self.mode = "ending"
        self.ending_done = False
        self.msg.show(story.ending_text(self.player), on_done=self._ending_finished)

    def _ending_finished(self):
        self.ending_done = True

    # ================================================================
    # warps
    # ================================================================
    def _do_warp(self, map_id, x, y):
        self.current_map = self.maps[map_id]
        self.px, self.py = x, y
        self.move_from = self.move_to = (x, y)
        self.moving = False
        self.move_progress = 0.0
        self._center_camera(snap=True)
        self.banner_timer = 2.0

    # ================================================================
    # overworld update
    # ================================================================
    def _busy(self):
        return self.msg.active or self.menu_mode is not None or self.cmd_queue

    def _update_overworld(self, dt):
        self.banner_timer = max(0.0, self.banner_timer - dt)
        if self.msg.active:
            return
        if self.cmd_queue:
            return
        if self.menu_mode is not None:
            return

        if self.moving:
            self.move_progress += dt / MOVE_TIME
            if self.move_progress >= 1.0:
                self.move_progress = 0.0
                self.moving = False
                self.px, self.py = self.move_to
                self._on_arrive()
            self._center_camera()
            return

        keys = pygame.key.get_pressed()
        d = None
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            d = "up"
        elif keys[pygame.K_DOWN] or keys[pygame.K_s]:
            d = "down"
        elif keys[pygame.K_LEFT] or keys[pygame.K_a]:
            d = "left"
        elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            d = "right"
        if d:
            self.facing = d
            dx, dy = DIRS[d]
            nx, ny = self.px + dx, self.py + dy
            if not self.current_map.is_solid(nx, ny):
                self.move_from = (self.px, self.py)
                self.move_to = (nx, ny)
                self.moving = True
                self.move_progress = 0.0

    def _on_arrive(self):
        # warp takes priority
        if (self.px, self.py) in self.current_map.warps:
            mid, x, y = self.current_map.warps[(self.px, self.py)]
            self._do_warp(mid, x, y)
            return
        # random encounter
        if self.current_map.is_encounter(self.px, self.py):
            eid = self.current_map.roll_encounter()
            if eid:
                self._start_battle(eid)

    # ================================================================
    # interaction
    # ================================================================
    def _interact(self):
        dx, dy = DIRS[self.facing]
        fx, fy = self.px + dx, self.py + dy
        npc = self.current_map.npc_at(fx, fy)
        if npc:
            # turn npc to face the player
            npc.facing = {"up": "down", "down": "up",
                          "left": "right", "right": "left"}[self.facing]
            self.start_dialogue(npc.story_id)
            return
        if self.current_map.kind_at(fx, fy) == "sign":
            self.msg.show("NORTHFALL\fFounded 300 winters ago at the foot of the "
                          "Whitefall glacier. 'Here the warm light holds.'")

    # ================================================================
    # pause menu
    # ================================================================
    def _open_menu(self):
        self.menu_mode = "root"
        self.menu = ui.Menu(["Status", "Items", "Equip", "Save", "Close"],
                            S.SCREEN_W - 240, 30, width=210)

    def _menu_event(self, e):
        if e.type != pygame.KEYDOWN:
            return
        confirm = e.key in (pygame.K_RETURN, pygame.K_z, pygame.K_SPACE)
        cancel = e.key in (pygame.K_x, pygame.K_ESCAPE, pygame.K_BACKSPACE)

        if self.menu_mode == "status":
            if cancel or confirm:
                self.menu_mode = "root"
            return

        if e.key in (pygame.K_UP, pygame.K_w):
            self.menu.move(0, -1)
        elif e.key in (pygame.K_DOWN, pygame.K_s):
            self.menu.move(0, 1)
        elif cancel:
            self._menu_back()
        elif confirm:
            self._menu_confirm()

    def _menu_back(self):
        if self.menu_mode == "root":
            self.menu_mode = None
            self.menu = None
        elif self.menu_mode in ("items", "equip"):
            self._open_menu()
        elif self.menu_mode == "equip_pick":
            self._enter_equip()

    def _menu_confirm(self):
        if self.menu_mode == "root":
            choice = self.menu.options[self.menu.index]
            if choice == "Status":
                self.menu_mode = "status"
            elif choice == "Items":
                self._enter_items()
            elif choice == "Equip":
                self._enter_equip()
            elif choice == "Save":
                ok = save.save_game(self)
                self.menu_mode = None
                self.menu = None
                self.msg.show("Game saved." if ok else "Could not save the game.")
            elif choice == "Close":
                self.menu_mode = None
                self.menu = None
        elif self.menu_mode == "items":
            self._use_item_from_menu()
        elif self.menu_mode == "equip":
            self._pick_equip_slot()
        elif self.menu_mode == "equip_pick":
            self._do_equip_from_menu()

    def _enter_items(self):
        self.menu_mode = "items"
        self._item_ids = [iid for iid, n in self.player.inventory.items()
                          if ITEMS[iid].kind == "consumable" and n > 0]
        labels = [f"{ITEMS[i].name} x{self.player.inventory[i]}" for i in self._item_ids]
        labels.append("Back")
        self.menu = ui.Menu(labels, S.SCREEN_W - 320, 30, width=290)

    def _use_item_from_menu(self):
        if self.menu.index >= len(self._item_ids):
            self._open_menu()
            return
        iid = self._item_ids[self.menu.index]
        item = ITEMS[iid]
        if item.heal_hp:
            self.player.cur_hp = min(self.player.max_hp, self.player.cur_hp + item.heal_hp)
        if item.heal_mp:
            self.player.cur_mp = min(self.player.max_mp, self.player.cur_mp + item.heal_mp)
        self.player.remove_item(iid, 1)
        self._enter_items()  # refresh list

    def _enter_equip(self):
        self.menu_mode = "equip"
        self._slots = ["weapon", "head", "body", "legs", "accessory"]
        labels = []
        for s in self._slots:
            it = self.player.equipped(s)
            labels.append(f"{s.capitalize():10} {it.name if it else '—'}")
        labels.append("Back")
        self.menu = ui.Menu(labels, S.SCREEN_W - 360, 30, width=330)

    def _pick_equip_slot(self):
        if self.menu.index >= len(self._slots):
            self._open_menu()
            return
        self._equip_slot = self._slots[self.menu.index]
        self.menu_mode = "equip_pick"
        self._equip_ids = [iid for iid, n in self.player.inventory.items()
                           if ITEMS[iid].slot == self._equip_slot and n > 0]
        labels = [f"{ITEMS[i].name}" for i in self._equip_ids]
        labels.append("(Unequip)")
        labels.append("Back")
        self.menu = ui.Menu(labels, S.SCREEN_W - 360, 30, width=330)

    def _do_equip_from_menu(self):
        idx = self.menu.index
        if idx == len(self._equip_ids):  # unequip
            cur = self.player.equipment.get(self._equip_slot)
            if cur:
                self.player.add_item(cur, 1)
                self.player.equipment[self._equip_slot] = None
            self._rebuild_player_sprite()
            self._enter_equip()
            return
        if idx > len(self._equip_ids):  # Back
            self._enter_equip()
            return
        self.player.equip(self._equip_ids[idx])
        self._rebuild_player_sprite()
        self._enter_equip()

    # ================================================================
    # overworld draw
    # ================================================================
    def _tile_img(self, kind):
        if kind not in self._tile_cache:
            self._tile_cache[kind] = pygame.transform.scale(tile(kind), (TILE_PX, TILE_PX))
        return self._tile_cache[kind]

    def _npc_img(self, npc):
        key = (npc.color, npc.sprite, npc.facing)
        if key not in self._npc_cache:
            raw = build_npc_sprite(npc.color, npc.sprite, npc.facing)
            self._npc_cache[key] = pygame.transform.scale(
                raw, (raw.get_width() * S.SCALE, raw.get_height() * S.SCALE))
        return self._npc_cache[key]

    def _draw_overworld(self):
        sc = self.screen
        m = self.current_map
        sc.fill((20, 24, 36))
        # visible tile range
        x0 = max(0, self.cam_x // TILE_PX)
        y0 = max(0, self.cam_y // TILE_PX)
        x1 = min(m.w, x0 + S.SCREEN_W // TILE_PX + 2)
        y1 = min(m.h, y0 + S.SCREEN_H // TILE_PX + 2)
        for ty in range(int(y0), int(y1)):
            for tx in range(int(x0), int(x1)):
                kind = m.kind_at(tx, ty)
                sx = tx * TILE_PX - self.cam_x
                sy = ty * TILE_PX - self.cam_y
                sc.blit(self._tile_img(kind), (sx, sy))

        # collect drawables (npcs + player) and sort by feet-y for overlap
        drawables = []
        for npc in m.npcs:
            if not npc.visible:
                continue
            img = self._npc_img(npc)
            sx = npc.x * TILE_PX - self.cam_x + (TILE_PX - img.get_width()) // 2
            sy = npc.y * TILE_PX - self.cam_y + TILE_PX - img.get_height()
            drawables.append((npc.y, img, sx, sy))

        ppx, ppy = self._player_pixel()
        # 0 = stand, 1 = left foot, 2 = right foot
        if self.moving:
            frame = 1 if self.move_progress < 0.5 else 2
        else:
            frame = 0
        pimg = self.player_sprites[self.facing][frame]
        psx = ppx - self.cam_x + (TILE_PX - pimg.get_width()) // 2
        psy = ppy - self.cam_y + TILE_PX - pimg.get_height()
        drawables.append((self.py + 0.5, pimg, psx, psy))

        for _, img, sx, sy in sorted(drawables, key=lambda d: d[0]):
            sc.blit(img, (sx, sy))

        self._draw_hud()
        if self.banner_timer > 0:
            self._draw_banner(m.name)
        self.msg.draw(sc)
        if self.menu_mode is not None:
            self._draw_menu()

    def _draw_hud(self):
        sc = self.screen
        p = self.player
        ui.panel(sc, (12, 12, 250, 70))
        ui.draw_text(sc, f"{p.name}  Lv{p.level} {p.cls.name}", (24, 18), size=20)
        ui.stat_bar(sc, 24, 44, 160, 9, p.cur_hp / p.max_hp, (96, 200, 96))
        ui.draw_text(sc, f"HP {p.cur_hp}/{p.max_hp}", (192, 40), size=16)
        ui.stat_bar(sc, 24, 60, 160, 7, p.cur_mp / max(1, p.max_mp), (96, 160, 240))
        ui.draw_text(sc, f"{p.gold}G", (192, 58), size=16, color=S.UI_ACCENT)

    def _draw_banner(self, name):
        sc = self.screen
        w = 360
        rect = pygame.Rect((S.SCREEN_W - w) // 2, 90, w, 44)
        ui.panel(sc, rect)
        ui.draw_text(sc, name, rect.center, size=28, color=S.UI_ACCENT, center=True)

    def _draw_menu(self):
        sc = self.screen
        if self.menu_mode == "status":
            self._draw_status()
            return
        # dim then draw active menu
        overlay = pygame.Surface((S.SCREEN_W, S.SCREEN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 90))
        sc.blit(overlay, (0, 0))
        title = {"root": "Menu", "items": "Items", "equip": "Equipment",
                 "equip_pick": f"Equip: {self._equip_slot}"}.get(self.menu_mode, "")
        ui.draw_text(sc, title, (self.menu.x, self.menu.y - 34), size=26,
                     color=S.UI_ACCENT)
        self.menu.draw(sc)
        ui.draw_text(sc, "Z: select   X: back", (self.menu.x, S.SCREEN_H - 30), size=18,
                     color=(200, 210, 230))

    def _draw_status(self):
        sc = self.screen
        p = self.player
        sc.fill((14, 18, 32))   # opaque full-screen status page
        ui.draw_text(sc, f"{p.name}", (60, 50), size=40, color=S.UI_ACCENT)
        ui.draw_text(sc, f"{p.gender.capitalize()} {p.cls.name}   Level {p.level}",
                     (60, 100), size=26)
        # paper doll (upper right, with equipment listed beneath it)
        doll = build_paper_doll(p, factor=5)
        rect = doll.get_rect()
        rect.midtop = (548, 40)
        pygame.draw.ellipse(sc, (30, 40, 70),
                            (rect.centerx - 60, rect.bottom - 14, 120, 26))
        sc.blit(doll, rect)
        stats = [
            ("HP", f"{p.cur_hp}/{p.max_hp}"),
            ("MP", f"{p.cur_mp}/{p.max_mp}"),
            ("Attack", p.attack), ("Defense", p.defense),
            ("Magic", p.magic), ("Speed", p.speed),
            ("XP", f"{p.xp}/{p.xp_to_next()}"), ("Gold", p.gold),
        ]
        for i, (k, v) in enumerate(stats):
            y = 150 + i * 34
            ui.draw_text(sc, k, (70, y), size=24)
            ui.draw_text(sc, str(v), (240, y), size=24, color=S.UI_ACCENT)
        # equipment (below the doll)
        ex = 440
        ui.draw_text(sc, "Equipment", (ex, 250), size=26, color=S.UI_ACCENT)
        for i, slot in enumerate(["weapon", "head", "body", "legs", "accessory"]):
            it = p.equipped(slot)
            ui.draw_text(sc, f"{slot.capitalize()}:", (ex, 286 + i * 30), size=22)
            ui.draw_text(sc, it.name if it else "—", (ex + 130, 286 + i * 30),
                         size=22, color=(210, 220, 235))
        ui.draw_text(sc, "Press X to close", (60, S.SCREEN_H - 40), size=20,
                     color=(200, 210, 230))

    # ================================================================
    # event handling per mode
    # ================================================================
    def handle_event(self, e):
        if e.type == pygame.QUIT:
            self.running = False
            return
        if e.type != pygame.KEYDOWN and self.mode not in ("battle",):
            # battles only care about keydown too, but keep uniform
            pass

        if self.mode == "title":
            if self.msg.active:
                if e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_z, pygame.K_SPACE):
                    self.msg.advance()
                return
            if e.type != pygame.KEYDOWN:
                return
            if e.key in (pygame.K_UP, pygame.K_w):
                self.title_menu.move(0, -1)
            elif e.key in (pygame.K_DOWN, pygame.K_s):
                self.title_menu.move(0, 1)
            elif e.key in (pygame.K_RETURN, pygame.K_z, pygame.K_SPACE):
                self._title_confirm()
        elif self.mode == "create":
            self.creator.handle_event(e)
        elif self.mode == "battle":
            self.battle.handle_event(e)
        elif self.mode == "ending":
            if e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_z, pygame.K_SPACE):
                if not self.msg.active:
                    self._enter_title()
                else:
                    self.msg.advance()
        elif self.mode == "overworld":
            if e.type != pygame.KEYDOWN:
                return
            if self.msg.active:
                if e.key in (pygame.K_RETURN, pygame.K_z, pygame.K_SPACE):
                    self.msg.advance()
                return
            if self.cmd_queue:
                return
            if self.menu_mode is not None:
                self._menu_event(e)
                return
            if e.key in (pygame.K_RETURN, pygame.K_z, pygame.K_SPACE):
                if not self.moving:
                    self._interact()
            elif e.key in (pygame.K_x, pygame.K_ESCAPE):
                if not self.moving:
                    self._open_menu()

    # ================================================================
    # main loop
    # ================================================================
    def update(self, dt):
        self.msg.update(dt)
        if self.mode == "create":
            self.creator.update(dt)
        elif self.mode == "overworld":
            self._update_overworld(dt)
        elif self.mode == "battle":
            self.battle.update(dt)

    def draw(self):
        if self.mode == "title":
            self._draw_title()
            self.msg.draw(self.screen)
        elif self.mode == "create":
            self.creator.draw()
        elif self.mode == "overworld":
            self._draw_overworld()
        elif self.mode == "battle":
            self.battle.draw()
        elif self.mode == "ending":
            self.screen.fill((10, 12, 22))
            ui.draw_text(self.screen, "NORTHFALL", (S.SCREEN_W // 2, 80), size=64,
                         color=S.UI_ACCENT, center=True)
            self.msg.draw(self.screen)

    def run(self):
        while self.running:
            dt = self.clock.tick(S.FPS) / 1000.0
            dt = min(dt, 0.05)
            for e in pygame.event.get():
                self.handle_event(e)
            self.update(dt)
            self.draw()
            pygame.display.flip()
