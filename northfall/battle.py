"""
battle.py
---------
The turn-based battle scene. The player picks Attack / Skill / Item / Flee from a
command menu; speed decides turn order; bosses run a small AI. Damage scales with
attack/magic vs defense and respects elemental weaknesses (the frost-bound
enemies of Northfall recoil from fire and holy light).

A battle is created with a player Character and an EnemyCombatant, plus an
`on_finish(result)` callback where result is "win", "lose" or "flee".
"""

import random
import pygame

from . import settings as S
from . import ui
from .assets import build_paper_doll, battle_background
from .entities import build_enemy_sprite
from .skills import SKILLS
from .equipment import ITEMS


def compute_damage(power, atk_stat, defense, element, target_element, variance=True):
    raw = atk_stat * power / 10.0
    dmg = raw - defense * 0.5
    # elemental interactions vs frost-aligned foes
    if target_element == "frost" and element in ("fire", "holy"):
        dmg *= 1.6
    elif target_element == "frost" and element == "frost":
        dmg *= 0.5
    dmg = max(1, dmg)
    if variance:
        dmg *= random.uniform(0.85, 1.0)
    return int(round(dmg))


class Battle:
    def __init__(self, screen, player, enemy, on_finish, is_boss=False):
        self.screen = screen
        self.player = player
        self.enemy = enemy
        self.on_finish = on_finish
        self.is_boss = is_boss or enemy.etype.is_boss

        self.msg = ui.MessageBox()
        self.state = "intro"
        self.command_menu = ui.Menu(["Attack", "Skill", "Item", "Flee"],
                                    S.SCREEN_W - 250, S.SCREEN_H - 150,
                                    width=230, per_row=2, line_h=36)
        self.sub_menu = None

        # sprites
        self.player_doll = build_paper_doll(player, factor=5)
        self.enemy_sprite = build_enemy_sprite(enemy.etype)
        self.enemy_sprite = pygame.transform.scale(
            self.enemy_sprite,
            (self.enemy_sprite.get_width() * 4, self.enemy_sprite.get_height() * 4))
        snowy = enemy.etype.element == "frost"
        ground = (210, 224, 238) if snowy else (120, 184, 104)
        self.bg = battle_background(S.SCREEN_W, S.SCREEN_H,
                                    (96, 132, 196), (188, 212, 236), ground, snowy=snowy)

        # temporary battle buffs: stat -> [amount, turns]
        self.player_buffs = {}

        # animation bookkeeping
        self.shake = 0
        self.flash = 0
        self.player_hit = 0
        self.enemy_hit = 0
        self.finished = False

        intro = enemy.etype.intro or f"A wild {enemy.name} appears!"
        self.say(intro, then=self._to_command)

    # ---- helpers -------------------------------------------------------
    def say(self, text, then=None):
        self.state = "message"
        self._after_msg = then
        self.msg.show(text, on_done=self._msg_done)

    def _msg_done(self):
        cb, self._after_msg = getattr(self, "_after_msg", None), None
        if cb:
            cb()

    def _pstat(self, base, stat):
        return base + self.player_buffs.get(stat, [0, 0])[0]

    def _to_command(self):
        if not self.enemy.is_alive():
            return self._victory()
        if not self.player.is_alive():
            return self._defeat()
        self.state = "command"

    # ---- player actions ------------------------------------------------
    def _player_attack(self):
        weapon = self.player.equipped("weapon")
        dmg = compute_damage(10, self._pstat(self.player.attack, "attack"),
                             self.enemy.defense, "physical", self.enemy.etype.element)
        self.enemy.cur_hp -= dmg
        self.enemy_hit = 12
        self.shake = 10
        self.say(f"{self.player.name} attacks!\f{self.enemy.name} takes {dmg} damage!",
                 then=self._end_player_turn)

    def _player_skill(self, skill_id):
        sk = SKILLS[skill_id]
        if self.player.cur_mp < sk.mp_cost:
            self.say("Not enough MP!", then=self._to_command)
            return
        self.player.cur_mp -= sk.mp_cost
        text = f"{self.player.name} uses {sk.name}!"

        if sk.kind == "attack":
            hits = max(1, sk.amount) if sk.id == "twin_strike" else 1
            total = 0
            for _ in range(hits):
                d = compute_damage(sk.power, self._pstat(self.player.attack, "attack"),
                                   self.enemy.defense, "physical", self.enemy.etype.element)
                self.enemy.cur_hp -= d
                total += d
            self.enemy_hit = 12
            self.shake = 10
            text += f"\f{self.enemy.name} takes {total} damage!"
        elif sk.kind == "magic":
            d = compute_damage(sk.power, self._pstat(self.player.magic, "magic"),
                               self.enemy.defense, sk.element, self.enemy.etype.element)
            self.enemy.cur_hp -= d
            self.enemy_hit = 12
            self.flash = 8
            extra = ""
            if self.enemy.etype.element == "frost" and sk.element in ("fire", "holy"):
                extra = " It's super effective!"
            text += f"\f{self.enemy.name} takes {d} damage!{extra}"
        elif sk.kind == "heal":
            heal = sk.power + self.player.magic
            self.player.cur_hp = min(self.player.max_hp, self.player.cur_hp + heal)
            text += f"\fRestored {heal} HP."
        elif sk.kind == "restore_mp":
            self.player.cur_mp = min(self.player.max_mp, self.player.cur_mp + sk.power)
            text += f"\fRecovered {sk.power} MP."
        elif sk.kind == "buff":
            self.player_buffs[sk.stat] = [sk.amount, sk.duration]
            text += f"\f{self.player.name}'s {sk.stat} rose!"
        elif sk.kind == "debuff":
            self.enemy.buffs[sk.stat] = [sk.amount, sk.duration]
            text += f"\f{self.enemy.name}'s {sk.stat} fell!"

        self.say(text, then=self._end_player_turn)

    def _player_item(self, item_id):
        item = ITEMS[item_id]
        self.player.remove_item(item_id, 1)
        text = f"{self.player.name} uses {item.name}!"
        if item.heal_hp:
            self.player.cur_hp = min(self.player.max_hp, self.player.cur_hp + item.heal_hp)
            text += f"\fRestored {item.heal_hp} HP."
        if item.heal_mp:
            self.player.cur_mp = min(self.player.max_mp, self.player.cur_mp + item.heal_mp)
            text += f"\fRestored {item.heal_mp} MP."
        self.say(text, then=self._end_player_turn)

    def _player_flee(self):
        if self.is_boss:
            self.say("There is no running from this!", then=self._to_command)
            return
        if random.random() < 0.55 + self.player.speed * 0.01:
            self.say("Got away safely!", then=lambda: self._finish("flee"))
        else:
            self.say("Couldn't escape!", then=self._enemy_turn)

    # ---- turn flow -----------------------------------------------------
    def _end_player_turn(self):
        if not self.enemy.is_alive():
            return self._victory()
        # decay player buffs
        for stat in list(self.player_buffs.keys()):
            self.player_buffs[stat][1] -= 1
            if self.player_buffs[stat][1] <= 0:
                del self.player_buffs[stat]
        self._enemy_turn()

    def _enemy_turn(self):
        if not self.enemy.is_alive():
            return self._victory()
        kind, payload = self.enemy.choose_action()
        if kind == "skill" and payload in SKILLS:
            sk = SKILLS[payload]
            self.enemy.cur_mp -= sk.mp_cost
            if sk.kind in ("attack", "magic"):
                atk = self.enemy.magic if sk.kind == "magic" else self.enemy.attack
                pdef = self._pstat(self.player.defense, "defense")
                d = compute_damage(sk.power, atk, pdef, sk.element, "physical")
                self.player.cur_hp -= d
                self.player_hit = 12
                self.shake = 10
                self.say(f"{self.enemy.name} uses {sk.name}!\f"
                         f"{self.player.name} takes {d} damage!", then=self._after_enemy)
                return
            elif sk.kind == "buff":
                self.enemy.buffs[sk.stat] = [sk.amount, sk.duration]
                self.say(f"{self.enemy.name} uses {sk.name}!\fIts {sk.stat} rose!",
                         then=self._after_enemy)
                return
        # default attack
        pdef = self._pstat(self.player.defense, "defense")
        d = compute_damage(10, self.enemy.attack, pdef, "physical", "physical")
        self.player.cur_hp -= d
        self.player_hit = 12
        self.shake = 10
        self.say(f"{self.enemy.name} attacks!\f{self.player.name} takes {d} damage!",
                 then=self._after_enemy)

    def _after_enemy(self):
        self.enemy.tick_buffs()
        if not self.player.is_alive():
            return self._defeat()
        self._to_command()

    # ---- conclusion ----------------------------------------------------
    def _victory(self):
        et = self.enemy.etype
        levels = self.player.gain_xp(et.xp)
        self.player.gold += et.gold
        drops = list(et.drops)
        for iid in drops:
            self.player.add_item(iid)
        text = f"{self.enemy.name} was defeated!\f" \
               f"Gained {et.xp} XP and {et.gold} gold."
        if drops:
            names = ", ".join(ITEMS[i].name for i in drops)
            text += f"\fFound: {names}."
        if levels:
            text += f"\f{self.player.name} reached level {self.player.level}!"
        self.say(text, then=lambda: self._finish("win"))

    def _defeat(self):
        self.say(f"{self.player.name} has fallen...\fThe cold closes in.",
                 then=lambda: self._finish("lose"))

    def _finish(self, result):
        if self.finished:
            return
        self.finished = True
        self.on_finish(result)

    # ---- input ---------------------------------------------------------
    def handle_event(self, e):
        if e.type != pygame.KEYDOWN:
            return
        confirm = e.key in (pygame.K_RETURN, pygame.K_z, pygame.K_SPACE)
        cancel = e.key in (pygame.K_x, pygame.K_ESCAPE, pygame.K_BACKSPACE)

        if self.state == "message":
            if confirm:
                self.msg.advance()
            return

        if self.state == "command":
            if e.key in (pygame.K_UP, pygame.K_w):
                self.command_menu.move(0, -1)
            elif e.key in (pygame.K_DOWN, pygame.K_s):
                self.command_menu.move(0, 1)
            elif e.key in (pygame.K_LEFT, pygame.K_a):
                self.command_menu.move(-1, 0)
            elif e.key in (pygame.K_RIGHT, pygame.K_d):
                self.command_menu.move(1, 0)
            elif confirm:
                self._choose_command(self.command_menu.index)
            return

        if self.state in ("skill", "item"):
            if e.key in (pygame.K_UP, pygame.K_w):
                self.sub_menu.move(0, -1)
            elif e.key in (pygame.K_DOWN, pygame.K_s):
                self.sub_menu.move(0, 1)
            elif cancel:
                self.state = "command"
            elif confirm:
                self._choose_sub(self.sub_menu.index)
            return

    def _choose_command(self, idx):
        if idx == 0:
            self._player_attack()
        elif idx == 1:
            skills = self.player.skills
            labels = [f"{SKILLS[s].name} ({SKILLS[s].mp_cost})" for s in skills]
            self.sub_menu = ui.Menu(labels + ["Back"], S.SCREEN_W - 300,
                                    S.SCREEN_H - 230, width=280)
            self._sub_kind = "skill"
            self._sub_ids = skills
            self.state = "skill"
        elif idx == 2:
            usable = [iid for iid, n in self.player.inventory.items()
                      if ITEMS[iid].kind == "consumable" and n > 0]
            if not usable:
                self.say("No usable items!", then=self._to_command)
                return
            labels = [f"{ITEMS[i].name} x{self.player.inventory[i]}" for i in usable]
            self.sub_menu = ui.Menu(labels + ["Back"], S.SCREEN_W - 300,
                                    S.SCREEN_H - 230, width=280)
            self._sub_kind = "item"
            self._sub_ids = usable
            self.state = "item"
        elif idx == 3:
            self._player_flee()

    def _choose_sub(self, idx):
        ids = self._sub_ids
        if idx >= len(ids):     # Back
            self.state = "command"
            return
        if self._sub_kind == "skill":
            self._player_skill(ids[idx])
        else:
            self._player_item(ids[idx])

    # ---- update / draw -------------------------------------------------
    def update(self, dt):
        self.msg.update(dt)
        for v in ("shake", "flash", "player_hit", "enemy_hit"):
            setattr(self, v, max(0, getattr(self, v) - 1))

    def _draw_combatant_plate(self, name, level, hp, maxhp, mp, maxmp, x, y):
        ui.panel(self.screen, (x, y, 250, 86))
        ui.draw_text(self.screen, name, (x + 14, y + 8), size=22)
        if level:
            ui.draw_text(self.screen, f"Lv{level}", (x + 200, y + 8), size=20)
        ui.stat_bar(self.screen, x + 14, y + 40, 220, 10, hp / maxhp, (96, 200, 96))
        ui.draw_text(self.screen, f"HP {hp}/{maxhp}", (x + 14, y + 52), size=18)
        if maxmp:
            ui.stat_bar(self.screen, x + 14, y + 70, 220, 8, mp / maxmp, (96, 160, 240))

    def draw(self):
        sc = self.screen
        ox = random.randint(-self.shake, self.shake) if self.shake else 0
        sc.blit(self.bg, (ox, 0))
        if self.flash:
            f = pygame.Surface((S.SCREEN_W, S.SCREEN_H))
            f.fill((255, 255, 255))
            f.set_alpha(self.flash * 16)
            sc.blit(f, (0, 0))

        # enemy upper-right
        ex = S.SCREEN_W - self.enemy_sprite.get_width() - 80 + (self.enemy_hit and random.randint(-6, 6))
        ey = 70
        # platform shadow
        pygame.draw.ellipse(sc, (120, 150, 180),
                            (ex, ey + self.enemy_sprite.get_height() - 10,
                             self.enemy_sprite.get_width(), 24))
        es = self.enemy_sprite
        if self.enemy_hit:
            es = es.copy()
            es.fill((255, 120, 120, 0), special_flags=pygame.BLEND_RGBA_ADD)
        sc.blit(es, (ex, ey))

        # player lower-left (back-ish view = paper doll)
        px = 90 + (self.player_hit and random.randint(-6, 6))
        py = S.SCREEN_H - self.player_doll.get_height() - 150
        pygame.draw.ellipse(sc, (120, 150, 180),
                            (px - 6, py + self.player_doll.get_height() - 12,
                             self.player_doll.get_width() + 12, 26))
        sc.blit(self.player_doll, (px, py))

        # info plates
        self._draw_combatant_plate(self.enemy.name, None, max(0, self.enemy.cur_hp),
                                   self.enemy.max_hp, self.enemy.cur_mp, self.enemy.max_mp,
                                   40, 30)
        self._draw_combatant_plate(self.player.name, self.player.level,
                                   max(0, self.player.cur_hp), self.player.max_hp,
                                   self.player.cur_mp, self.player.max_mp,
                                   S.SCREEN_W - 290, 30)

        if self.state == "command":
            ui.draw_text(sc, "What will you do?", (40, S.SCREEN_H - 150), size=24)
            self.command_menu.draw(sc)
        elif self.state in ("skill", "item"):
            self.sub_menu.draw(sc)
            if self.state == "skill":
                ui.draw_text(sc, f"MP {self.player.cur_mp}/{self.player.max_mp}",
                             (S.SCREEN_W - 300, S.SCREEN_H - 260), size=20)
        self.msg.draw(sc)
