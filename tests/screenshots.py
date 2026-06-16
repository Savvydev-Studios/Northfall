"""Render representative frames to PNGs for a visual sanity check."""
import os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame
import northfall.settings as S
from northfall.character import Character
from northfall.classes import CLASS_ORDER, CLASSES
from northfall.assets import build_paper_doll
from northfall import ui
from northfall.game import Game

pygame.init()
screen = pygame.display.set_mode((S.SCREEN_W, S.SCREEN_H))
OUT = os.path.join(os.path.dirname(__file__), "shots")
os.makedirs(OUT, exist_ok=True)

# 1. paper-doll grid: armor differs by class x gender
grid = pygame.Surface((S.SCREEN_W, S.SCREEN_H))
grid.fill((28, 36, 60))
ui.draw_text(grid, "Armor varies by class x gender (each in class starter gear)",
             (20, 16), size=26, color=S.UI_ACCENT)
for ci, cid in enumerate(CLASS_ORDER):
    for gi, g in enumerate(S.GENDERS):
        c = Character.new_player("X", g, cid, 2, "long" if g == "female" else "short",
                                 1, 2)
        doll = build_paper_doll(c, factor=5)
        x = 60 + ci * 165
        y = 90 + gi * 190
        r = doll.get_rect(); r.midtop = (x, y)
        pygame.draw.ellipse(grid, (40, 50, 80), (r.centerx-55, r.bottom-14, 110, 24))
        grid.blit(doll, r)
        ui.draw_text(grid, f"{CLASSES[cid].name} ({g})", (x-70, y+170), size=20)
pygame.image.save(grid, os.path.join(OUT, "01_paperdoll_grid.png"))

# 2. creator, overworld, battle frames via the real Game
clock = pygame.time.Clock()
game = Game(screen, clock)
game.update(0.016); game.draw()
pygame.image.save(screen, os.path.join(OUT, "00_title.png"))
game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode=""))
game.creator.class_idx = 0
game.creator._dirty = True
game.update(0.016); game.draw()
pygame.image.save(screen, os.path.join(OUT, "02_creator.png"))

# begin game
game.creator.on_finish(game.creator._make_char())
for _ in range(40):
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode=""))
    game.update(0.016); game.draw()
pygame.image.save(screen, os.path.join(OUT, "03_overworld.png"))

# battle
game._start_battle("snow_wolf")
for _ in range(60):
    game.update(0.016); game.draw()
pygame.image.save(screen, os.path.join(OUT, "04_battle.png"))

# status screen
game.mode = "overworld"; game.battle = None
game._open_menu(); game.menu_mode = "status"; game.draw()
pygame.image.save(screen, os.path.join(OUT, "05_status.png"))

pygame.quit()
print("wrote screenshots to", OUT)
