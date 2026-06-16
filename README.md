# Northfall

A 2D, turn-based RPG in the **Pokémon Emerald** art style, written in pure Python
with [pygame](https://www.pygame.org/). Northfall ships with **zero image files** —
every sprite, tile, character and boss is generated procedurally at runtime, so
your customization choices are reflected on screen instantly.

> *Northfall sits at the foot of the Whitefall glacier. For three hundred years
> the village was safe — until the Long Winter began to creep down the mountain.
> You wake to find a glowing Warding Mark seared into your palm...*

![paper dolls](docs/paperdoll_grid.png)

| Overworld | Battle |
|-----------|--------|
| ![overworld](docs/overworld.png) | ![battle](docs/battle.png) |

## Features

- **Turn-based battles** — Attack / Skill / Item / Flee, speed-based turn order,
  MP-costed skills, elemental weaknesses (frost-bound foes recoil from fire and
  holy light), and scripted **boss** fights.
- **Four classes** — Knight, Ranger, Mage, Cleric — each with unique base stats,
  growth curves, a signature silhouette and a four-skill kit.
- **Deep character customization** — gender, name, skin tone, hairstyle, hair
  color and eye color, all previewed live in the creator.
- **Gender- & class-aware armor** — the *same* armor piece is cut differently per
  gender and per class. A breastplate is broad and pauldroned on a Knight; a robe
  drapes to the ankles on a Mage where a leather vest stops at the hip. See
  [`assets.build_paper_doll`](northfall/assets.py).
- **Overworld exploration** — tile maps, NPCs, signs, warps and tall-grass random
  encounters with a scrolling camera.
- **An intriguing storyline** — three areas (Northfall, the Frostwood, the Glacier
  Deep), two bosses, a twist about the Mark in your hand, and a real ending.
- **Save & continue** — a validated JSON save (never `pickle`) written from the
  pause menu; pick **Continue** on the title screen to resume right where you
  stood, bosses-beaten and all.

| Title | Status |
|-------|--------|
| ![title](docs/title.png) | ![status](docs/status.png) |

## Install & run

```bash
pip install -r requirements.txt
python main.py
# or:  python -m northfall
```

Python 3.10+ recommended.

## Controls

| Action            | Keys                          |
|-------------------|-------------------------------|
| Move              | Arrow keys / **WASD**         |
| Confirm / Talk    | **Z** / Enter / Space         |
| Cancel / **Menu** | **X** / Esc                   |
| In creator        | Up/Down pick field, Left/Right change, type to name |
| On title screen    | Up/Down choose **New Game** / **Continue** / **Quit** |

The pause menu (X in the overworld) holds **Status**, **Items**, **Equip** and
**Save** — equipping a new piece of gear updates both your stats and your
on-screen sprite, and **Save** writes your progress so **Continue** can resume it.

## Project layout

Everything is split into small, single-responsibility modules for easy debugging:

| File | Responsibility |
|------|----------------|
| `main.py` / `northfall/__main__.py` | entry points |
| `northfall/settings.py` | constants, palettes, screen geometry |
| `northfall/classes.py`  | playable class definitions |
| `northfall/skills.py`   | battle skills |
| `northfall/equipment.py`| items, weapons, armor (data) |
| `northfall/assets.py`   | **procedural sprite & tile generation** |
| `northfall/character.py`| player model: customization + derived stats + gear |
| `northfall/entities.py` | enemies & bosses + their sprites |
| `northfall/battle.py`   | turn-based battle scene |
| `northfall/world.py`    | tile maps, NPCs, warps, encounters |
| `northfall/story.py`    | narrative: dialogue, flags, boss scripting |
| `northfall/save.py`     | validated JSON save / load (untrusted-input safe) |
| `northfall/creator.py`  | character creation screen |
| `northfall/ui.py`       | panels, message box, menus |
| `northfall/game.py`     | top-level state machine + overworld |

## The story (spoilers)

<details>
<summary>Click to reveal</summary>

The founders sealed something beneath the falls — the **Hollow King**, the first
person the ice ever "saved" from death and made deathless. The seal is failing,
and the Long Winter is his breath. You bear the founders' **Warding Mark**, which
is really the King's *own* old sigil — you are his heir. Cross the Frostwood, give
peace to **Frostwarden Kael** (once a villager, the smith's old apprentice), take
the Glacier Key, and descend to choose: seal the King away, or take his throne.

</details>

## Testing

A headless smoke test drives the whole game (sprites, world, dialogue, a normal
battle, a boss + its post-battle script, the menu/equip flow, and the ending)
with SDL's dummy driver — no window required:

```bash
python tests/smoke_test.py
```

## Art & attribution

**All art in Northfall is generated procedurally in code** (`northfall/assets.py`,
`northfall/entities.py`) — there are no image files in the repository. The look
is *inspired by* Pokémon Emerald's overworld and battle style, but no Nintendo /
Game Freak assets and no third-party sprite sheets were copied or bundled. Nothing
here requires attribution to a sprite artist, because nothing here was taken from
one. Pokémon and Pokémon Emerald are trademarks of Nintendo / Game Freak / The
Pokémon Company; this is an unofficial fan-style project and is not affiliated
with them.

## Security

See [SECURITY.md](SECURITY.md) for the input-hardening and secret-scan audit.
Short version: offline game, no network, no secrets, the one free-text field (the
name) is whitelisted and length-capped.

## License

MIT — see [LICENSE](LICENSE). Applies to the original code and procedural art in
this repository.
