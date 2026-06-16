"""
Northfall — a 2D, turn-based RPG in the Pokémon Emerald style.

Package layout
--------------
    settings.py   constants, palettes, screen geometry
    classes.py    playable classes (Knight / Ranger / Mage / Cleric)
    skills.py     battle skills referenced by classes
    equipment.py  items, weapons and armor (data only)
    assets.py     procedural sprite & tile generation (the customization engine)
    character.py  the player model: customization + derived stats + gear
    entities.py   enemies and bosses + their procedural sprites
    battle.py     the turn-based battle scene
    world.py      tile maps, NPCs, warps, encounter zones
    story.py      the narrative: dialogue, flags and boss scripting
    save.py       validated JSON save / load (treats saves as untrusted input)
    creator.py    the character creation screen
    ui.py         shared UI: panels, message box, menus
    game.py       the top-level state machine and overworld

Run with:  python -m northfall      (or  python main.py)
"""

__version__ = "1.0.0"
__all__ = ["run"]


def run():
    """Initialize pygame and start the game loop."""
    import pygame
    from . import settings as S
    from .game import Game

    pygame.init()
    pygame.display.set_caption(S.TITLE)
    screen = pygame.display.set_mode((S.SCREEN_W, S.SCREEN_H))
    clock = pygame.time.Clock()
    try:
        Game(screen, clock).run()
    finally:
        pygame.quit()
