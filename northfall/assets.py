"""
assets.py
---------
All art in Northfall is generated procedurally with pygame draw calls, so the
game ships with zero external image files and every customization choice is
reflected on screen.

The headline feature is `build_paper_doll`, which layers a character from the
skin up. Crucially the *armor* layer is resolved from THREE inputs at once:

    1. the equipped piece's `style` (plate / robe / vest / helm / hood ...)
    2. the character's gender (changes the silhouette and cut)
    3. the character's class silhouette (bulky knight vs slender mage)

That means the same Iron Breastplate renders broad and angular on a male Knight
but is re-cut and slimmer on a female Mage, and a Frostweave Robe drapes to the
ankles instead of stopping at the hip like a leather vest.
"""

import math
import pygame

from . import settings as S
from .classes import CLASSES
from .equipment import ITEMS


# ----------------------------------------------------------------------------
# small helpers
# ----------------------------------------------------------------------------
def surface(w, h):
    return pygame.Surface((w, h), pygame.SRCALPHA)


def _shade(color, amt):
    """Lighten (amt>0) or darken (amt<0) a color, clamped."""
    return tuple(max(0, min(255, c + amt)) for c in color[:3])


def scale(surf, factor):
    return pygame.transform.scale(
        surf, (int(surf.get_width() * factor), int(surf.get_height() * factor)))


# Paper-doll canvas is 32 wide x 44 tall (feet near bottom).
DOLL_W, DOLL_H = 32, 44


# ----------------------------------------------------------------------------
# body metrics derived from gender + class
# ----------------------------------------------------------------------------
def _metrics(gender, class_id):
    cls = CLASSES[class_id]
    sil = cls.armor_silhouette
    cx = DOLL_W // 2
    m = {
        "cx": cx,
        "head_top": 4,
        "head_w": 11,
        "head_h": 11,
        "neck_y": 15,
        "shoulder_y": 17,
        "waist_y": 28,
        "hip_y": 30,
        "leg_bottom": 41,
    }
    # gender silhouette
    if gender == "female":
        m["shoulder_w"] = 13
        m["waist_w"] = 9
        m["hip_w"] = 13
        m["head_w"] = 10
    else:
        m["shoulder_w"] = 15
        m["waist_w"] = 12
        m["hip_w"] = 11
    # class silhouette overrides
    if sil == "bulky":
        m["shoulder_w"] += 3
        m["waist_w"] += 1
    elif sil == "light":
        m["shoulder_w"] -= 1
    elif sil == "robe":
        m["waist_w"] = max(m["waist_w"], 11)
    m["silhouette"] = sil
    return m


# ----------------------------------------------------------------------------
# layer: skin / body
# ----------------------------------------------------------------------------
def _draw_base_body(surf, char, m):
    skin = char.skin
    skin_d = _shade(skin, -25)
    cx = m["cx"]

    # legs (skin, will usually be covered by legwear)
    leg_w = 4
    pygame.draw.rect(surf, skin, (cx - leg_w - 1, m["hip_y"], leg_w, m["leg_bottom"] - m["hip_y"]))
    pygame.draw.rect(surf, skin, (cx + 1, m["hip_y"], leg_w, m["leg_bottom"] - m["hip_y"]))
    # feet
    pygame.draw.rect(surf, skin_d, (cx - leg_w - 1, m["leg_bottom"], leg_w + 1, 2))
    pygame.draw.rect(surf, skin_d, (cx + 1, m["leg_bottom"], leg_w + 1, 2))

    # torso trapezoid (shoulders -> waist), drawn as a polygon
    sw, ww = m["shoulder_w"], m["waist_w"]
    torso = [
        (cx - sw // 2, m["shoulder_y"]),
        (cx + sw // 2, m["shoulder_y"]),
        (cx + ww // 2, m["waist_y"]),
        (cx - ww // 2, m["waist_y"]),
    ]
    pygame.draw.polygon(surf, skin, torso)

    # arms
    pygame.draw.rect(surf, skin, (cx - sw // 2 - 2, m["shoulder_y"] + 1, 3, 11))
    pygame.draw.rect(surf, skin, (cx + sw // 2 - 1, m["shoulder_y"] + 1, 3, 11))

    # neck + head
    pygame.draw.rect(surf, skin, (cx - 2, m["neck_y"], 4, 3))
    hw, hh = m["head_w"], m["head_h"]
    pygame.draw.ellipse(surf, skin, (cx - hw // 2, m["head_top"], hw, hh))
    # subtle cheek shading
    pygame.draw.ellipse(surf, _shade(skin, 12), (cx - hw // 2 + 1, m["head_top"] + 2, hw - 2, hh - 4))


def _draw_face(surf, char, m):
    cx = m["cx"]
    eye_y = m["head_top"] + m["head_h"] // 2
    eye = char.eye_color
    white = (245, 245, 245)
    # eyes
    for dx in (-3, 2):
        pygame.draw.rect(surf, white, (cx + dx, eye_y, 2, 2))
        pygame.draw.rect(surf, eye, (cx + dx + (1 if dx < 0 else 0), eye_y, 1, 2))
    # brows tint by gender (subtle)
    brow = _shade(char.hair_color, -10)
    pygame.draw.rect(surf, brow, (cx - 3, eye_y - 1, 2, 1))
    pygame.draw.rect(surf, brow, (cx + 2, eye_y - 1, 2, 1))
    # mouth
    pygame.draw.rect(surf, _shade(char.skin, -40), (cx - 1, eye_y + 4, 3, 1))


# ----------------------------------------------------------------------------
# layer: hair (drawn before head armor; helms can hide it)
# ----------------------------------------------------------------------------
def _draw_hair(surf, char, m, behind=False):
    style = char.hair_style
    if style == "bald":
        return
    col = char.hair_color
    cold = _shade(col, -28)
    cx = m["cx"]
    top = m["head_top"]
    hw = m["head_w"]
    if behind:
        # back hair for long styles, drawn first so it sits behind the body
        if style in ("long",):
            pygame.draw.rect(surf, cold, (cx - hw // 2 - 1, top + 3, hw + 2, 18))
        elif style == "ponytail":
            pygame.draw.rect(surf, cold, (cx + hw // 2 - 2, top + 2, 4, 16))
        elif style == "bob":
            pygame.draw.rect(surf, cold, (cx - hw // 2 - 1, top + 3, hw + 2, 9))
        return

    # front / top hair
    if style == "buzz":
        pygame.draw.ellipse(surf, col, (cx - hw // 2, top - 1, hw, 6))
    elif style == "short":
        pygame.draw.ellipse(surf, col, (cx - hw // 2 - 1, top - 2, hw + 2, 8))
        pygame.draw.rect(surf, col, (cx - hw // 2 - 1, top + 1, 3, 5))
        pygame.draw.rect(surf, col, (cx + hw // 2 - 2, top + 1, 3, 5))
    elif style == "spiky":
        base = top - 3
        for i, dx in enumerate(range(-hw // 2, hw // 2 + 1, 3)):
            h = 5 if i % 2 == 0 else 3
            pygame.draw.polygon(surf, col, [
                (cx + dx, top + 4), (cx + dx + 2, base - h), (cx + dx + 4, top + 4)])
        pygame.draw.ellipse(surf, col, (cx - hw // 2, top, hw, 5))
    elif style == "long":
        pygame.draw.ellipse(surf, col, (cx - hw // 2 - 1, top - 2, hw + 2, 8))
        pygame.draw.rect(surf, col, (cx - hw // 2 - 1, top + 2, 3, 14))
        pygame.draw.rect(surf, col, (cx + hw // 2 - 2, top + 2, 3, 14))
    elif style == "ponytail":
        pygame.draw.ellipse(surf, col, (cx - hw // 2 - 1, top - 2, hw + 2, 7))
        pygame.draw.rect(surf, col, (cx - hw // 2 - 1, top + 1, 2, 5))
    elif style == "bob":
        pygame.draw.ellipse(surf, col, (cx - hw // 2 - 1, top - 2, hw + 2, 9))
        pygame.draw.rect(surf, col, (cx - hw // 2 - 1, top + 1, 3, 8))
        pygame.draw.rect(surf, col, (cx + hw // 2 - 2, top + 1, 3, 8))
    # highlight
    pygame.draw.line(surf, _shade(col, 35), (cx - 2, top), (cx + 2, top), 1)


# ----------------------------------------------------------------------------
# layer: legwear
# ----------------------------------------------------------------------------
def _draw_legs_armor(surf, char, m):
    item = char.equipped("legs")
    cx, hip = m["cx"], m["hip_y"]
    bottom = m["leg_bottom"]
    if item is None:
        return
    col, trim = item.color, item.trim
    cold = _shade(col, -30)
    style = item.style
    for sign in (-1, 1):
        x = cx - 5 if sign < 0 else cx + 1
        if style == "greaves":
            pygame.draw.rect(surf, col, (x, hip, 4, bottom - hip))
            pygame.draw.rect(surf, _shade(col, 30), (x, hip, 1, bottom - hip))
            pygame.draw.rect(surf, cold, (x, bottom - 3, 4, 3))
        elif style in ("leggings", "pants"):
            pygame.draw.rect(surf, col, (x, hip, 4, bottom - hip))
            pygame.draw.rect(surf, cold, (x + 1, hip, 1, bottom - hip))


# ----------------------------------------------------------------------------
# layer: body armor — the gender x class x piece showcase
# ----------------------------------------------------------------------------
def _draw_body_armor(surf, char, m):
    cx = m["cx"]
    sy, wy = m["shoulder_y"], m["waist_y"]
    sw, ww = m["shoulder_w"], m["waist_w"]
    gender = char.gender
    sil = m["silhouette"]

    item = char.equipped("body")
    cls = CLASSES[char.class_id]
    if item is None:
        # plain class shirt
        col = cls.cloth_color
        style = "shirt"
        trim = cls.trim_color
    else:
        col, trim, style = item.color, item.trim, item.style

    cold = _shade(col, -30)
    colh = _shade(col, 28)

    def torso_poly(extra_w=0, top=None, bot=None):
        top = sy if top is None else top
        bot = wy if bot is None else bot
        return [
            (cx - sw // 2 - extra_w, top),
            (cx + sw // 2 + extra_w, top),
            (cx + ww // 2 + extra_w // 2, bot),
            (cx - ww // 2 - extra_w // 2, bot),
        ]

    if style == "robe":
        # robe drapes well below the waist; women's cut flares wider at the hem
        hem = m["leg_bottom"] - 1
        flare = 9 if gender == "female" else 7
        robe = [
            (cx - sw // 2, sy),
            (cx + sw // 2, sy),
            (cx + flare, hem),
            (cx - flare, hem),
        ]
        pygame.draw.polygon(surf, col, robe)
        pygame.draw.polygon(surf, cold, robe, 1)
        # center seam + trim
        pygame.draw.line(surf, trim, (cx, sy + 2), (cx, hem - 1), 1)
        pygame.draw.rect(surf, trim, (cx - flare, hem - 2, flare * 2, 2))
        # sleeves
        pygame.draw.rect(surf, col, (cx - sw // 2 - 2, sy + 1, 3, 13))
        pygame.draw.rect(surf, col, (cx + sw // 2 - 1, sy + 1, 3, 13))

    elif style == "plate":
        extra = 2 if sil == "bulky" else 0
        body = torso_poly(extra_w=extra)
        pygame.draw.polygon(surf, col, body)
        pygame.draw.polygon(surf, colh, body, 1)
        # pauldrons — bigger for bulky/male
        pr = 4 if (sil == "bulky" or gender == "male") else 3
        for sign in (-1, 1):
            px = cx + sign * (sw // 2 + extra)
            pygame.draw.ellipse(surf, colh, (px - pr, sy - 1, pr * 2, pr + 2))
            pygame.draw.ellipse(surf, cold, (px - pr, sy - 1, pr * 2, pr + 2), 1)
        # chest detailing differs by gender cut
        if gender == "female":
            pygame.draw.arc(surf, trim, (cx - 5, sy + 3, 10, 8), math.pi, 2 * math.pi, 1)
        else:
            pygame.draw.line(surf, trim, (cx, sy + 2), (cx, wy - 1), 1)
        pygame.draw.rect(surf, trim, (cx - ww // 2, wy - 2, ww, 2))  # belt

    elif style == "garb":
        # cleric: mid-length tunic + sash, modest cut both genders
        hem = (wy + m["leg_bottom"]) // 2 + 2
        garb = [
            (cx - sw // 2, sy), (cx + sw // 2, sy),
            (cx + ww // 2 + 2, hem), (cx - ww // 2 - 2, hem),
        ]
        pygame.draw.polygon(surf, col, garb)
        pygame.draw.polygon(surf, cold, garb, 1)
        # diagonal sash colored by trim
        pygame.draw.line(surf, trim, (cx - sw // 2 + 1, sy + 1), (cx + ww // 2, wy + 2), 2)
        pygame.draw.rect(surf, col, (cx - sw // 2 - 2, sy + 1, 3, 12))
        pygame.draw.rect(surf, col, (cx + sw // 2 - 1, sy + 1, 3, 12))

    elif style == "vest":
        # short leather; women's cut is slightly nipped at the waist
        body = torso_poly()
        pygame.draw.polygon(surf, col, body)
        pygame.draw.polygon(surf, cold, body, 1)
        pygame.draw.line(surf, _shade(col, -10), (cx, sy + 1), (cx, wy - 1), 1)
        pygame.draw.rect(surf, _shade(col, -40), (cx - ww // 2, wy - 2, ww, 2))
        # shoulder straps
        pygame.draw.rect(surf, col, (cx - sw // 2 - 2, sy + 1, 3, 10))
        pygame.draw.rect(surf, col, (cx + sw // 2 - 1, sy + 1, 3, 10))

    else:  # plain shirt
        body = torso_poly()
        pygame.draw.polygon(surf, col, body)
        pygame.draw.rect(surf, col, (cx - sw // 2 - 2, sy + 1, 3, 10))
        pygame.draw.rect(surf, col, (cx + sw // 2 - 1, sy + 1, 3, 10))
        if gender == "female":
            pygame.draw.line(surf, cold, (cx, sy + 2), (cx, wy - 1), 1)


# ----------------------------------------------------------------------------
# layer: headwear (may hide hair)
# ----------------------------------------------------------------------------
def head_armor_hides_hair(char):
    item = char.equipped("head")
    return item is not None and item.style in ("helm", "hood")


def _draw_head_armor(surf, char, m):
    item = char.equipped("head")
    if item is None:
        return
    cx, top, hw = m["cx"], m["head_top"], m["head_w"]
    col, trim, style = item.color, item.trim, item.style
    cold = _shade(col, -30)
    colh = _shade(col, 30)
    if style == "helm":
        pygame.draw.ellipse(surf, col, (cx - hw // 2 - 1, top - 2, hw + 2, m["head_h"] + 2))
        pygame.draw.rect(surf, cold, (cx - hw // 2 - 1, top + 4, hw + 2, 3))  # visor slot
        pygame.draw.line(surf, colh, (cx, top - 1), (cx, top + 4), 1)         # ridge
        if char.gender == "male":  # a small crest plume for the brave
            pygame.draw.rect(surf, trim, (cx - 1, top - 4, 2, 3))
    elif style == "hood":
        pygame.draw.ellipse(surf, col, (cx - hw // 2 - 2, top - 3, hw + 4, m["head_h"] + 3))
        # open face
        pygame.draw.ellipse(surf, _shade(char.skin, 0),
                            (cx - hw // 2 + 1, top + 2, hw - 2, m["head_h"] - 2))
        pygame.draw.arc(surf, trim, (cx - hw // 2 - 2, top - 3, hw + 4, m["head_h"] + 6),
                        0.2, math.pi - 0.2, 1)
    elif style == "cap":
        pygame.draw.ellipse(surf, col, (cx - hw // 2 - 1, top - 1, hw + 2, 6))
        pygame.draw.rect(surf, cold, (cx - hw // 2 - 1, top + 3, hw + 2, 1))
    elif style == "circlet":
        pygame.draw.rect(surf, col, (cx - hw // 2, top + 2, hw, 2))
        pygame.draw.rect(surf, colh, (cx - 1, top, 2, 3))  # gem mount


# ----------------------------------------------------------------------------
# layer: weapon
# ----------------------------------------------------------------------------
def _draw_weapon(surf, char, m):
    item = char.equipped("weapon")
    style = item.style if item else CLASSES[char.class_id].weapon
    col = item.color if item else (180, 180, 190)
    cx = m["cx"]
    hx = cx + m["shoulder_w"] // 2 + 2   # right hand
    hy = m["shoulder_y"] + 9
    if style == "sword":
        pygame.draw.line(surf, col, (hx, hy + 4), (hx, hy - 10), 2)
        pygame.draw.line(surf, (90, 70, 40), (hx - 2, hy + 4), (hx + 2, hy + 4), 2)
    elif style == "staff":
        pygame.draw.line(surf, _shade(col, -20), (hx, hy + 6), (hx, hy - 10), 2)
        pygame.draw.circle(surf, (150, 200, 240), (hx, hy - 11), 2)
        pygame.draw.circle(surf, (245, 245, 255), (hx, hy - 11), 1)
    elif style == "bow":
        pygame.draw.arc(surf, col, (hx - 4, hy - 10, 8, 18), -1.4, 1.4, 2)
        pygame.draw.line(surf, (230, 230, 230), (hx + 2, hy - 9), (hx + 2, hy + 6), 1)
    elif style == "axe":
        pygame.draw.line(surf, (110, 80, 50), (hx, hy + 5), (hx, hy - 10), 2)
        pygame.draw.polygon(surf, col, [(hx, hy - 9), (hx + 5, hy - 11), (hx + 5, hy - 5), (hx, hy - 7)])


# ----------------------------------------------------------------------------
# public: build the full character
# ----------------------------------------------------------------------------
def build_paper_doll(char, factor=1):
    """Return a Surface portrait of the character with all layers composed."""
    surf = surface(DOLL_W, DOLL_H)
    m = _metrics(char.gender, char.class_id)

    _draw_hair(surf, char, m, behind=True)
    _draw_base_body(surf, char, m)
    _draw_legs_armor(surf, char, m)
    _draw_body_armor(surf, char, m)
    _draw_face(surf, char, m)
    if not head_armor_hides_hair(char):
        _draw_hair(surf, char, m, behind=False)
    _draw_head_armor(surf, char, m)
    _draw_weapon(surf, char, m)

    if factor != 1:
        surf = scale(surf, factor)
    return surf


# ----------------------------------------------------------------------------
# overworld sprite — Emerald-style 16x24, big head, 4 directions x 3 walk frames
# (frame 0 = stand, 1 = left foot forward, 2 = right foot forward)
# ----------------------------------------------------------------------------
OW_W, OW_H = 16, 24


def _draw_overworld_figure(s, *, skin, hair, hair_style, eye, shirt, pants,
                           shoe, direction, step, hide_hair=False, head_cap=None,
                           outline=(40, 36, 48)):
    cx = 8
    skin_sh = _shade(skin, -25)
    shirt_sh = _shade(shirt, -28)
    # ---- legs / feet (animate) ----
    # step: 0 stand, +1 / -1 lift
    la = -1 if step == 1 else (1 if step == 2 else 0)
    ra = -la
    pygame.draw.rect(s, pants, (cx - 3, 18, 3, 4))
    pygame.draw.rect(s, pants, (cx + 1, 18, 3, 4))
    pygame.draw.rect(s, shoe, (cx - 3, 21 + max(0, la), 3, 2))
    pygame.draw.rect(s, shoe, (cx + 1, 21 + max(0, ra), 3, 2))
    # ---- torso ----
    pygame.draw.rect(s, shirt, (cx - 4, 13, 9, 6))
    pygame.draw.rect(s, shirt_sh, (cx - 4, 17, 9, 2))
    pygame.draw.rect(s, outline, (cx - 4, 13, 9, 6), 1)
    # arms
    swing = 1 if step else 0
    pygame.draw.rect(s, skin, (cx - 5, 13 + (swing if step == 1 else 0), 2, 4))
    pygame.draw.rect(s, skin, (cx + 4, 13 + (swing if step == 2 else 0), 2, 4))
    # ---- head (big, Emerald proportion) ----
    pygame.draw.ellipse(s, skin, (cx - 5, 2, 11, 11))
    pygame.draw.ellipse(s, outline, (cx - 5, 2, 11, 11), 1)
    pygame.draw.ellipse(s, skin_sh, (cx - 5, 9, 11, 4))      # jaw shade
    # ---- hair / cap ----
    if hide_hair and head_cap:
        pygame.draw.ellipse(s, head_cap, (cx - 6, 1, 13, 8))
        pygame.draw.ellipse(s, _shade(head_cap, -30), (cx - 6, 1, 13, 8), 1)
    elif not hide_hair:
        hsh = _shade(hair, -28)
        if direction == "up":
            pygame.draw.ellipse(s, hair, (cx - 6, 1, 13, 11))     # back of head
            pygame.draw.ellipse(s, hsh, (cx - 6, 1, 13, 11), 1)
        else:
            pygame.draw.ellipse(s, hair, (cx - 6, 0, 13, 7))      # top/fringe
            pygame.draw.rect(s, hair, (cx - 6, 2, 3, 5))
            pygame.draw.rect(s, hair, (cx + 4, 2, 3, 5))
            pygame.draw.line(s, _shade(hair, 35), (cx - 3, 1), (cx + 2, 1), 1)
        # long styles spill down the sides
        if hair_style in ("long", "ponytail", "bob"):
            pygame.draw.rect(s, hsh, (cx - 6, 4, 2, 7))
            pygame.draw.rect(s, hsh, (cx + 5, 4, 2, 7))
    # ---- face ----
    if direction == "down":
        pygame.draw.rect(s, eye, (cx - 3, 7, 2, 2))
        pygame.draw.rect(s, eye, (cx + 2, 7, 2, 2))
        s.set_at((cx - 2, 7), (250, 250, 250))
        s.set_at((cx + 3, 7), (250, 250, 250))
    elif direction in ("right", "left"):
        pygame.draw.rect(s, eye, (cx + 2, 7, 2, 2))
        s.set_at((cx + 3, 7), (250, 250, 250))


def build_overworld_sprites(char):
    body = char.equipped("body")
    shirt = body.color if body else CLASSES[char.class_id].cloth_color
    legs = char.equipped("legs")
    pants = legs.color if legs else (84, 72, 60)
    shoe = _shade(pants, -40)
    skin = char.skin
    hair = char.hair_color
    eye = char.eye_color
    hide = head_armor_hides_hair(char)
    head = char.equipped("head")
    head_cap = head.color if head else None

    def frame(direction, step):
        s = surface(OW_W, OW_H)
        _draw_overworld_figure(s, skin=skin, hair=hair, hair_style=char.hair_style,
                               eye=eye, shirt=shirt, pants=pants, shoe=shoe,
                               direction=direction, step=step,
                               hide_hair=hide, head_cap=head_cap)
        if direction == "left":
            s = pygame.transform.flip(s, True, False)
        return s

    sprites = {}
    for d in ("down", "up", "left", "right"):
        sprites[d] = [frame(d, 0), frame(d, 1), frame(d, 2)]
    return sprites


def build_npc_sprite(color, kind="person", facing="down"):
    """Overworld sprite for an NPC ('person' matches the player size) or 'boss'."""
    cd = _shade(color, -30)
    if kind == "boss":
        s = surface(24, 30)
        cx = 12
        pygame.draw.polygon(s, color, [(cx - 10, 29), (cx - 6, 12), (cx + 6, 12), (cx + 10, 29)])
        pygame.draw.polygon(s, cd, [(cx - 10, 29), (cx - 6, 12), (cx + 6, 12), (cx + 10, 29)], 1)
        pygame.draw.rect(s, cd, (cx - 6, 10, 12, 9))
        pygame.draw.ellipse(s, color, (cx - 6, 2, 12, 11))
        pygame.draw.ellipse(s, cd, (cx - 6, 2, 12, 11), 1)
        for dx in (-5, -2, 1, 4):
            pygame.draw.polygon(s, (224, 200, 120), [(cx + dx, 4), (cx + dx + 1, 0), (cx + dx + 2, 4)])
        pygame.draw.rect(s, (180, 224, 255), (cx - 4, 7, 2, 2))
        pygame.draw.rect(s, (180, 224, 255), (cx + 2, 7, 2, 2))
        return s
    # person — reuse the player figure builder with fixed features
    s = surface(OW_W, OW_H)
    _draw_overworld_figure(s, skin=(232, 200, 168), hair=(74, 54, 40),
                           hair_style="short", eye=(60, 46, 40), shirt=color,
                           pants=_shade(color, -50), shoe=(60, 50, 44),
                           direction=facing, step=0)
    if facing == "left":
        s = pygame.transform.flip(s, True, False)
    return s


# ----------------------------------------------------------------------------
# world tiles
# ----------------------------------------------------------------------------
_TILE_CACHE = {}


def _grass_base(t):
    """Lay down the Emerald-style speckled grass that most tiles sit on."""
    t.fill(S.GRASS)
    for (x, y) in ((2, 3), (5, 9), (9, 5), (12, 11), (7, 13), (14, 7)):
        t.set_at((x, y), S.GRASS_LIGHT)
        t.set_at((x + 1, y), S.GRASS_LIGHT)
    for (x, y) in ((4, 6), (11, 4), (8, 10), (13, 13), (3, 12)):
        t.set_at((x, y), S.GRASS_DARK)


def tile(kind):
    if kind in _TILE_CACHE:
        return _TILE_CACHE[kind]
    t = surface(S.TILE, S.TILE)
    if kind == "grass":
        _grass_base(t)
    elif kind == "path":
        t.fill(S.PATH)
        for (x, y) in ((3, 4), (10, 8), (6, 12), (13, 3), (8, 14)):
            t.set_at((x, y), S.PATH_DARK)
        for (x, y) in ((5, 7), (12, 11), (2, 10)):
            t.set_at((x, y), S.PATH_LIGHT)
    elif kind == "water":
        t.fill(S.WATER)
        pygame.draw.line(t, S.WATER_LIGHT, (2, 4), (7, 4), 1)
        pygame.draw.line(t, S.WATER_LIGHT, (9, 9), (14, 9), 1)
        pygame.draw.line(t, S.WATER_DARK, (4, 7), (10, 7), 1)
        pygame.draw.line(t, S.WATER_DARK, (3, 12), (12, 12), 1)
    elif kind == "tree":
        # full-canopy tile so rows of trees read as a leafy forest wall
        t.fill(S.TREE)
        for (x, y) in ((3, 3), (8, 2), (12, 4), (5, 7), (10, 8), (13, 11), (2, 10), (7, 12)):
            pygame.draw.circle(t, S.TREE_LIGHT, (x, y), 2)
        for (x, y) in ((5, 5), (11, 6), (9, 12), (3, 13), (14, 8)):
            pygame.draw.circle(t, S.TREE_DARK, (x, y), 1)
        pygame.draw.line(t, S.TREE_LIGHT, (1, 1), (6, 1), 1)     # top highlight
        pygame.draw.line(t, S.TREE_DARK, (0, 15), (15, 15), 1)  # bottom shadow
    elif kind == "snow":
        t.fill(S.SNOW)
        for (x, y) in ((4, 5), (11, 9), (7, 12), (13, 3)):
            t.set_at((x, y), S.SNOW_DARK)
    elif kind == "ice":
        t.fill(S.ICE)
        pygame.draw.line(t, (224, 244, 255), (2, 2), (8, 8), 1)
        pygame.draw.line(t, (140, 184, 214), (10, 3), (14, 9), 1)
        pygame.draw.line(t, (224, 244, 255), (5, 13), (11, 13), 1)
    elif kind == "wall":
        # warm plaster with a timber frame and a window
        t.fill(S.WALL)
        pygame.draw.rect(t, S.WALL_DARK, (0, 0, S.TILE, S.TILE), 1)
        pygame.draw.rect(t, S.WINDOW, (4, 4, 8, 7))
        pygame.draw.rect(t, S.WALL_DARK, (4, 4, 8, 7), 1)
        pygame.draw.line(t, S.WALL_DARK, (8, 4), (8, 10), 1)
        pygame.draw.line(t, S.WALL_DARK, (4, 7), (11, 7), 1)
        pygame.draw.line(t, (245, 250, 255), (5, 5), (7, 5), 1)  # glass glint
    elif kind == "roof":
        # orange shingle rows with an overhanging eave at the bottom
        t.fill(S.ROOF)
        for y in (1, 6, 11):
            pygame.draw.line(t, S.ROOF_LIGHT, (0, y), (15, y), 1)
            pygame.draw.line(t, S.ROOF_DARK, (0, y + 1), (15, y + 1), 1)
        pygame.draw.rect(t, S.ROOF_DARK, (0, 14, 16, 2))        # eave
    elif kind == "door":
        t.fill(S.WALL)
        pygame.draw.rect(t, S.WALL_DARK, (0, 0, S.TILE, S.TILE), 1)
        pygame.draw.rect(t, S.TRUNK, (3, 2, 10, 14))
        pygame.draw.rect(t, _shade(S.TRUNK, -25), (3, 2, 10, 14), 1)
        pygame.draw.line(t, _shade(S.TRUNK, -25), (8, 3), (8, 15), 1)
        pygame.draw.circle(t, S.UI_ACCENT, (6, 9), 1)
    elif kind == "flower":
        _grass_base(t)
        for (x, y, c) in ((4, 5, (244, 208, 96)), (11, 10, (236, 132, 168)),
                          (8, 12, (208, 120, 224)), (13, 4, (244, 208, 96))):
            pygame.draw.circle(t, c, (x, y), 1)
            t.set_at((x, y), (255, 250, 220))
    elif kind == "sign":
        _grass_base(t)
        pygame.draw.rect(t, S.TRUNK, (2, 2, 12, 8))
        pygame.draw.rect(t, _shade(S.TRUNK, -30), (2, 2, 12, 8), 1)
        for yy in (4, 6):
            pygame.draw.line(t, _shade(S.TRUNK, 25), (3, yy), (12, yy), 1)
        pygame.draw.rect(t, _shade(S.TRUNK, -30), (7, 10, 2, 5))
    elif kind == "tallgrass":
        # Emerald tall grass: two rows of little tufts over darker ground
        t.fill(S.GRASS_DARK)
        for x in range(0, S.TILE, 4):
            pygame.draw.line(t, S.GRASS, (x + 1, 15), (x + 1, 9), 2)
            pygame.draw.line(t, S.GRASS_LIGHT, (x + 1, 12), (x + 1, 9), 1)
            pygame.draw.line(t, S.GRASS, (x + 3, 8), (x + 3, 3), 2)
            pygame.draw.line(t, S.GRASS_LIGHT, (x + 3, 6), (x + 3, 3), 1)
    elif kind == "bridge":
        t.fill(S.TRUNK)
        for y in range(0, S.TILE, 4):
            pygame.draw.line(t, _shade(S.TRUNK, -25), (0, y), (S.TILE, y), 1)
            pygame.draw.line(t, _shade(S.TRUNK, 25), (0, y + 1), (S.TILE, y + 1), 1)
        pygame.draw.line(t, _shade(S.TRUNK, -35), (0, 0), (0, S.TILE), 1)
        pygame.draw.line(t, _shade(S.TRUNK, -35), (S.TILE - 1, 0), (S.TILE - 1, S.TILE), 1)
    else:
        t.fill((255, 0, 255))
    _TILE_CACHE[kind] = t
    return t


def gradient_background(w, h, top_color, bottom_color):
    surf = pygame.Surface((w, h))
    for y in range(h):
        ratio = y / max(1, h - 1)
        col = tuple(int(top_color[i] + (bottom_color[i] - top_color[i]) * ratio) for i in range(3))
        pygame.draw.line(surf, col, (0, y), (w, y))
    return surf


def battle_background(w, h, sky_top, sky_bottom, ground, snowy=False):
    """An Emerald-style battle field: sky gradient over a textured ground band
    with a soft horizon line. `ground` tints the field (grassy or snowy)."""
    horizon = int(h * 0.60)
    surf = gradient_background(w, h, sky_top, sky_bottom)
    # ground band
    g_dark = _shade(ground, -28)
    g_light = _shade(ground, 26)
    for y in range(horizon, h):
        ratio = (y - horizon) / max(1, h - horizon)
        col = tuple(int(ground[i] + (g_dark[i] - ground[i]) * ratio * 0.6) for i in range(3))
        pygame.draw.line(surf, col, (0, y), (w, y))
    # horizon highlight
    pygame.draw.line(surf, g_light, (0, horizon), (w, horizon), 2)
    pygame.draw.line(surf, _shade(ground, 40), (0, horizon - 1), (w, horizon - 1), 1)
    # speckle / footprints texture
    import random as _r
    rng = _r.Random(1234)
    spec = (235, 245, 255) if snowy else g_light
    for _ in range(140):
        x = rng.randint(0, w - 1)
        y = rng.randint(horizon + 2, h - 1)
        surf.set_at((x, y), spec if rng.random() < 0.5 else g_dark)
    return surf
