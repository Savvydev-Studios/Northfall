"""
creator.py
----------
The character creation scene. Pick a name, gender, class and the full set of
appearance options (skin tone, hairstyle, hair color, eye color) and watch a live
paper-doll update — already wearing the class's starting gear so you can see how
armor is cut differently per gender and class before you ever start.

Controls: Up/Down choose a field, Left/Right change it, type to name your hero,
Enter on "Begin Adventure" to start.
"""

import pygame

from . import settings as S
from . import ui
from .assets import build_paper_doll
from .character import Character
from .classes import CLASSES, CLASS_ORDER


class Creator:
    FIELDS = ["Name", "Gender", "Class", "Skin", "Hairstyle", "Hair Color",
              "Eye Color", "Begin Adventure"]

    def __init__(self, screen, on_finish):
        self.screen = screen
        self.on_finish = on_finish
        self.field = 0

        self.name = "Ari"
        self.gender_idx = 0
        self.class_idx = 0
        self.skin_idx = 0
        self.hair_idx = 0
        self.hair_color_idx = 1
        self.eye_idx = 0

        self._preview = None
        self._dirty = True

    # ---- preview -------------------------------------------------------
    def _make_char(self):
        return Character.new_player(
            self.name or "Ari",
            S.GENDERS[self.gender_idx],
            CLASS_ORDER[self.class_idx],
            self.skin_idx,
            S.HAIRSTYLES[self.hair_idx],
            self.hair_color_idx,
            self.eye_idx,
        )

    def _refresh_preview(self):
        char = self._make_char()
        self._preview = build_paper_doll(char, factor=6)
        self._preview_char = char
        self._dirty = False

    # ---- input ---------------------------------------------------------
    def handle_event(self, e):
        if e.type != pygame.KEYDOWN:
            return
        nav_keys = (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT,
                    pygame.K_RETURN)
        if self.field == 0:  # name editing
            if e.key == pygame.K_BACKSPACE:
                self.name = self.name[:-1]
                self._dirty = True
                return
            # let the real arrow keys / Enter navigate; only whitelisted
            # characters are accepted into the name (rejects control codes,
            # emoji, paste bombs, etc.) and length is hard-capped.
            if e.key not in nav_keys and S.is_name_char(e.unicode):
                if len(self.name) < S.MAX_NAME_LEN:
                    self.name += e.unicode
                    self._dirty = True
                return

        if e.key in (pygame.K_UP, pygame.K_w):
            self.field = (self.field - 1) % len(self.FIELDS)
        elif e.key in (pygame.K_DOWN, pygame.K_s):
            self.field = (self.field + 1) % len(self.FIELDS)
        elif e.key in (pygame.K_LEFT, pygame.K_a):
            self._cycle(-1)
        elif e.key in (pygame.K_RIGHT, pygame.K_d):
            self._cycle(1)
        elif e.key in (pygame.K_RETURN, pygame.K_z, pygame.K_SPACE):
            if self.field == len(self.FIELDS) - 1:
                self.on_finish(self._make_char())

    def _cycle(self, d):
        f = self.field
        if f == 1:
            self.gender_idx = (self.gender_idx + d) % len(S.GENDERS)
        elif f == 2:
            self.class_idx = (self.class_idx + d) % len(CLASS_ORDER)
        elif f == 3:
            self.skin_idx = (self.skin_idx + d) % len(S.SKIN_TONES)
        elif f == 4:
            self.hair_idx = (self.hair_idx + d) % len(S.HAIRSTYLES)
        elif f == 5:
            self.hair_color_idx = (self.hair_color_idx + d) % len(S.HAIR_COLORS)
        elif f == 6:
            self.eye_idx = (self.eye_idx + d) % len(S.EYE_COLORS)
        self._dirty = True

    def update(self, dt):
        if self._dirty:
            self._refresh_preview()

    # ---- draw ----------------------------------------------------------
    def _value_text(self, f):
        if f == 0:
            return self.name + ("_" if (pygame.time.get_ticks() // 400) % 2 else " ")
        if f == 1:
            return S.GENDERS[self.gender_idx].capitalize()
        if f == 2:
            return CLASSES[CLASS_ORDER[self.class_idx]].name
        if f == 3:
            return f"Tone {self.skin_idx + 1}"
        if f == 4:
            return S.HAIRSTYLES[self.hair_idx].capitalize()
        if f == 5:
            return f"Shade {self.hair_color_idx + 1}"
        if f == 6:
            return f"Shade {self.eye_idx + 1}"
        return ""

    def draw(self):
        sc = self.screen
        sc.fill((28, 36, 60))
        ui.draw_text(sc, "Create Your Hero", (40, 24), size=40, color=S.UI_ACCENT)

        # left: option list
        panel_x, panel_y = 40, 90
        ui.panel(sc, (panel_x, panel_y, 360, 360))
        for i, label in enumerate(self.FIELDS):
            y = panel_y + 18 + i * 42
            selected = (i == self.field)
            color = S.UI_ACCENT if selected else S.WHITE
            if selected:
                pygame.draw.polygon(sc, S.UI_ACCENT,
                                    [(panel_x + 8, y + 6), (panel_x + 8, y + 18),
                                     (panel_x + 16, y + 12)])
            ui.draw_text(sc, label, (panel_x + 24, y), size=24, color=color)
            if i < len(self.FIELDS) - 1:
                val = self._value_text(i)
                vx = panel_x + 180
                if i != 0:
                    ui.draw_text(sc, "<", (vx - 16, y), size=24,
                                 color=(200, 200, 120) if selected else (120, 120, 140))
                    ui.draw_text(sc, ">", (panel_x + 330, y), size=24,
                                 color=(200, 200, 120) if selected else (120, 120, 140))
                ui.draw_text(sc, val, (vx, y), size=24, color=color)

        # right: preview + class blurb
        prev_x = 470
        ui.panel(sc, (prev_x, 90, S.SCREEN_W - prev_x - 40, 360))
        if self._preview:
            rect = self._preview.get_rect()
            rect.midtop = (prev_x + (S.SCREEN_W - prev_x - 40) // 2, 110)
            # soft platform
            pygame.draw.ellipse(sc, (40, 50, 80),
                                (rect.centerx - 70, rect.bottom - 16, 140, 30))
            sc.blit(self._preview, rect)

        cls = CLASSES[CLASS_ORDER[self.class_idx]]
        ui.draw_text(sc, cls.name, (prev_x + 20, 316), size=24, color=S.UI_ACCENT)
        # wrap class description (kept inside the panel)
        words = cls.description.split(" ")
        line, ly = "", 346
        font = ui.get_font(18)
        maxw = S.SCREEN_W - prev_x - 64
        for w in words:
            if font.size((line + " " + w).strip())[0] <= maxw:
                line = (line + " " + w).strip()
            else:
                ui.draw_text(sc, line, (prev_x + 20, ly), size=18)
                ly += 20
                line = w
        if line:
            ui.draw_text(sc, line, (prev_x + 20, ly), size=18)

        ui.draw_text(sc, "Up/Down: field   Left/Right: change   Type: name   "
                         "Enter: begin", (40, S.SCREEN_H - 34), size=20,
                     color=(180, 190, 210))
