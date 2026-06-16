"""
ui.py
-----
Reusable UI primitives in the Emerald style: bordered panels, the bottom message
box with a typewriter effect, vertical menus with a blinking cursor and simple
stat bars. All scenes draw through these helpers for a consistent look.
"""

import pygame
from . import settings as S

_fonts = {}


def get_font(size):
    if size not in _fonts:
        # default pygame font; small sizes give a pixel-y look
        _fonts[size] = pygame.font.Font(None, size)
    return _fonts[size]


def draw_text(surf, text, pos, size=22, color=S.WHITE, shadow=True, center=False):
    font = get_font(size)
    img = font.render(text, True, color)
    rect = img.get_rect()
    if center:
        rect.center = pos
    else:
        rect.topleft = pos
    if shadow:
        sh = font.render(text, True, S.BLACK)
        srect = sh.get_rect()
        srect.topleft = (rect.left + 2, rect.top + 2)
        surf.blit(sh, srect)
    surf.blit(img, rect)
    return rect


def panel(surf, rect, bg=S.UI_BG, border=S.UI_BORDER, width=3, radius=8):
    r = pygame.Rect(rect)
    pygame.draw.rect(surf, S.UI_BG_DARK, r.move(3, 3), border_radius=radius)
    pygame.draw.rect(surf, bg, r, border_radius=radius)
    pygame.draw.rect(surf, border, r, width=width, border_radius=radius)


def stat_bar(surf, x, y, w, h, ratio, color, label=None, back=(40, 40, 56)):
    ratio = max(0.0, min(1.0, ratio))
    pygame.draw.rect(surf, S.BLACK, (x - 1, y - 1, w + 2, h + 2), border_radius=3)
    pygame.draw.rect(surf, back, (x, y, w, h), border_radius=3)
    if ratio > 0:
        pygame.draw.rect(surf, color, (x, y, int(w * ratio), h), border_radius=3)
    if label:
        draw_text(surf, label, (x, y - 18), size=18)


class MessageBox:
    """Bottom-of-screen text box with typewriter reveal and page queue."""

    def __init__(self):
        self.pages = []
        self.page_idx = 0
        self.reveal = 0.0
        self.speed = 38.0       # chars per second
        self.active = False
        self.on_done = None

    def show(self, text, on_done=None):
        # split into pages on '\f', wrap handled at draw time
        self.pages = text.split("\f")
        self.page_idx = 0
        self.reveal = 0.0
        self.active = True
        self.on_done = on_done

    @property
    def current(self):
        return self.pages[self.page_idx] if self.pages else ""

    def fully_revealed(self):
        return self.reveal >= len(self.current)

    def advance(self):
        """Player pressed confirm. Reveal instantly, or go to next page/close."""
        if not self.active:
            return
        if not self.fully_revealed():
            self.reveal = len(self.current)
            return
        if self.page_idx < len(self.pages) - 1:
            self.page_idx += 1
            self.reveal = 0.0
        else:
            self.active = False
            cb, self.on_done = self.on_done, None
            if cb:
                cb()

    def update(self, dt):
        if self.active and not self.fully_revealed():
            self.reveal += self.speed * dt

    def _wrap(self, text, font, max_w):
        words = text.split(" ")
        lines, cur = [], ""
        for w in words:
            if "\n" in w:
                parts = w.split("\n")
                for i, p in enumerate(parts):
                    test = (cur + " " + p).strip()
                    if font.size(test)[0] <= max_w:
                        cur = test
                    else:
                        lines.append(cur)
                        cur = p
                    if i < len(parts) - 1:
                        lines.append(cur)
                        cur = ""
                continue
            test = (cur + " " + w).strip()
            if font.size(test)[0] <= max_w:
                cur = test
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        return lines

    def draw(self, surf):
        if not self.active:
            return
        h = 120
        rect = pygame.Rect(20, S.SCREEN_H - h - 20, S.SCREEN_W - 40, h)
        panel(surf, rect)
        font = get_font(24)
        shown = self.current[:int(self.reveal)]
        lines = self._wrap(shown, font, rect.width - 36)
        for i, line in enumerate(lines[:4]):
            draw_text(surf, line, (rect.x + 18, rect.y + 14 + i * 26), size=24)
        if self.fully_revealed():
            # blinking advance arrow
            if (pygame.time.get_ticks() // 400) % 2 == 0:
                ax, ay = rect.right - 26, rect.bottom - 24
                pygame.draw.polygon(surf, S.UI_ACCENT,
                                    [(ax, ay), (ax + 12, ay), (ax + 6, ay + 8)])


class Menu:
    """Vertical selectable menu. Returns chosen index on confirm."""

    def __init__(self, options, x, y, width=220, size=24, per_row=1, line_h=34):
        self.options = options
        self.x, self.y = x, y
        self.width = width
        self.size = size
        self.index = 0
        self.per_row = per_row
        self.line_h = line_h

    def move(self, dx, dy):
        n = len(self.options)
        if self.per_row == 1:
            self.index = (self.index + dy) % n
        else:
            self.index = (self.index + dx + dy * self.per_row) % n

    def draw(self, surf, draw_panel=True, enabled=None):
        rows = (len(self.options) + self.per_row - 1) // self.per_row
        h = rows * self.line_h + 20
        if draw_panel:
            panel(surf, (self.x, self.y, self.width, h))
        col_w = (self.width - 20) // self.per_row
        for i, opt in enumerate(self.options):
            r = i // self.per_row
            c = i % self.per_row
            ox = self.x + 14 + c * col_w
            oy = self.y + 12 + r * self.line_h
            disabled = enabled is not None and not enabled[i]
            color = (120, 120, 140) if disabled else S.WHITE
            if i == self.index:
                pygame.draw.polygon(surf, S.UI_ACCENT,
                                    [(ox - 10, oy + 6), (ox - 10, oy + 18), (ox - 2, oy + 12)])
                color = S.UI_ACCENT if not disabled else color
            draw_text(surf, opt, (ox, oy), size=self.size, color=color)
        return h
