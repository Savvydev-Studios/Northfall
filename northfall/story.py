"""
story.py
--------
The narrative layer. Dialogue is expressed as small command lists the game loop
interprets, so NPCs can talk, set flags, hand over items and trigger boss
battles. Branching is driven by `game.flags`.

THE STORY OF NORTHFALL
======================
Northfall sits at the foot of the Whitefall glacier. For three hundred years the
village was safe — until the Long Winter began to creep down the mountain.
Wanderers are found frozen with hollow, silver eyes... and then they are gone.

You wake to find a glowing Warding Mark seared into your palm — the founders'
sigil, unseen since the village was raised. Elder Maren tells the truth the
village forgot: something was sealed beneath the falls, and the seal is failing.

To reach it you must cross the Frostwood and face Frostwarden Kael — once a
villager, now an ice-bound guardian who believes the Winter is a mercy. Beyond
him, in the glacier deep, waits the Hollow King: the first person the ice ever
"saved" from death, who now means to save everyone by freezing them into hollow
immortality. The twist is in your hand — the Mark is *his* old sigil. You are his
heir, and the Mark can either seal him away forever or take his throne.
"""


DEFAULT_FLAGS = {
    "intro_done": False,
    "talked_elder": False,
    "has_mark": False,
    "frostwarden_defeated": False,
    "hollow_king_defeated": False,
    "knows_truth": False,
}


def intro_text(player):
    return (
        f"The cold woke you before dawn.\f"
        f"{player.name}... your right hand is glowing. A sigil you have never "
        f"seen is burned into your palm — and it does not hurt.\f"
        f"Outside, frost climbs the windows of Northfall though it is not yet "
        f"winter. Elder Maren is calling your name in the square.\f"
        f"(Use ARROW KEYS / WASD to move. Press Z or ENTER to talk and confirm. "
        f"Walk into the tall grass to the north to leave the village.)"
    )


def get_dialogue(story_id, g):
    """Return a list of command tuples for talking to `story_id`."""
    f = g.flags
    p = g.player

    if story_id == "elder":
        if not f["talked_elder"]:
            return [
                ("say",
                 "Elder Maren: So it is true. The Mark has chosen you.\f"
                 "Three hundred years ago the founders sealed something beneath "
                 "the Whitefall — a thing that offered our people a terrible "
                 "mercy. The seal is failing. The Long Winter you feel is its "
                 "breath.\f"
                 "Only one who bears the Warding Mark can renew the seal. That "
                 "is you, now. I am sorry to lay this on one so young."),
                ("flag", "talked_elder", True),
                ("flag", "has_mark", True),
                ("give", "warding_mark", 1),
                ("give", "potion", 2),
                ("say",
                 "Take these. Cross the Frostwood to the north and find the "
                 "falls. But beware — the Frostwarden guards the way, and he was "
                 "once one of us.\f"
                 "Come to me if your wounds are deep; I will tend them."),
                ("heal",),
            ]
        if f["hollow_king_defeated"]:
            return [("say",
                     "Elder Maren: The frost is melting from the eaves. Children "
                     "are playing in the square again.\f"
                     "You renewed the seal, and paid a price no elder should ask. "
                     "Northfall will remember your name for another three hundred "
                     "years, and longer.")]
        if f["frostwarden_defeated"]:
            return [("say",
                     "Elder Maren: You bested the Frostwarden? Then the falls lie "
                     "open. Go gently — and remember, the Mark is meant to seal, "
                     "not to take. Rest first; let me heal you."),
                    ("heal",)]
        return [("say",
                 "Elder Maren: The way north lies through the tall grass. The "
                 "Frostwood is no longer safe — keep your blade ready. Rest here "
                 "if you must."),
                ("heal",)]

    if story_id == "mother":
        if not f["talked_elder"]:
            return [("say",
                     "Mother: You're shivering, dear. That mark on your hand... "
                     "your grandfather had one just like it, near the end.\f"
                     "Go and see Elder Maren. She has been waiting in the square "
                     "since the frost came.")]
        if not f.get("_mom_gift"):
            return [("say",
                     "Mother: Be careful out there. Come home to me.\f"
                     "Here — I baked this morning."),
                    ("flag", "_mom_gift", True),
                    ("give", "warm_bread", 2)]
        return [("say", "Mother: Come home to me, my child.")]

    if story_id == "smith":
        if p.gold >= 80 and not f.get("_smith_gift"):
            return [("say",
                     "Smith Bramm: Heading up the mountain? You'll want steel you "
                     "can trust. Take this — call it a village blessing.\f"
                     "If you find the old Frostwarden up there... he was my "
                     "apprentice, long ago. Bring him peace if you can."),
                    ("flag", "_smith_gift", True),
                    ("give", "iron_sword", 1),
                    ("give", "iron_plate", 1)]
        return [("say",
                 "Smith Bramm: My hammer's been cold for weeks. Can't work iron "
                 "when the forge keeps freezing over.\f"
                 "Equip your gear from the MENU — press X or ESC out in the world.")]

    if story_id == "guard":
        if not f["talked_elder"]:
            return [("say",
                     "Gate Guard: No one leaves until the Elder says so. Go speak "
                     "with her first.")]
        return [("say",
                 "Gate Guard: The Mark-bearer, going north alone... May the warm "
                 "light keep you. The gate is open.")]

    if story_id == "kid":
        return [("say",
                 "Village Child: My friend walked into the Frostwood and came "
                 "back all silver-eyed and quiet. Then one morning his bed was "
                 "just... frost.\f"
                 "Are you gonna make the cold stop?")]

    if story_id == "hermit":
        if not f["knows_truth"]:
            return [("say",
                     "Old Hermit: Heh. The Mark. I wondered who'd carry it next.\f"
                     "Listen, child. The thing below is no monster. He was the "
                     "first the ice ever 'saved' — pulled back from death's door "
                     "and made deathless. Hollow. He only wants to share the gift.\f"
                     "Your Mark is HIS old sigil, from before the cold took him. "
                     "Same blood. That's why it chose you. You can seal him... or "
                     "you can take his throne and become what he is.\f"
                     "Fire and holy light bite the frost-bound deepest. Remember "
                     "it down there."),
                    ("flag", "knows_truth", True)]
        return [("say",
                 "Old Hermit: Seal him, don't join him. Easy to say from out "
                 "here in the snow, I know.")]

    if story_id == "frostwarden":
        if f["frostwarden_defeated"]:
            return [("say",
                     "The ice where the Frostwarden stood has melted to clear "
                     "water. The way to the falls is open.")]
        return [("say", g.enemy_intro("frostwarden")),
                ("battle", "frostwarden")]

    if story_id == "hollow_king":
        if f["hollow_king_defeated"]:
            return [("say", "Only meltwater and a fading crown remain.")]
        return [("say", g.enemy_intro("hollow_king")),
                ("battle", "hollow_king")]

    return [("say", "...")]


def get_post_battle(story_id, g):
    """Commands to run after WINNING a story battle against `story_id`."""
    if story_id == "frostwarden":
        return [
            ("flag", "frostwarden_defeated", True),
            ("hide_npc", "frostwarden"),
            ("say",
             "Frostwarden Kael: ...Warm. I had forgotten warm.\f"
             "Kael's ice cracks and sloughs away. For a moment a tired, human "
             "face looks out at you.\f"
             "Kael: He's down there still... the King. He took my fear of dying "
             "and called it a gift. Don't let him do the same to Northfall.\f"
             "Use the key. End it.") ,
            ("say",
             "You received the GLACIER KEY. The bridge north is clear."),
        ]
    if story_id == "hollow_king":
        return [
            ("flag", "hollow_king_defeated", True),
            ("hide_npc", "hollow_king"),
            ("say",
             "The Hollow King: You... you have the Mark, and yet you do not "
             "kneel. You would refuse deathlessness?\f"
             "You raise your glowing hand. The sigil flares — recognizing its "
             "first bearer, and answering to its last.\f"
             "Hollow King: Then seal me, heir. Bury the mercy no one asked for. "
             "Perhaps... perhaps that is its own kind of warmth.\f"
             "Light pours from your palm. The throne of ice shudders, dims, and "
             "goes still. Far above, in Northfall, the first warm rain in months "
             "begins to fall."),
            ("end",),
        ]
    return []


def ending_text(player):
    return (
        f"~ NORTHFALL ~\f"
        f"The Long Winter broke that day.\f"
        f"{player.name} the {player.cls.name} climbed back down the Whitefall "
        f"with frost in their hair and the Mark gone quiet at last — a faint "
        f"silver scar, nothing more.\f"
        f"The hollowed did not return. But the frozen springs ran again, the "
        f"smith's forge roared back to life, and the children of Northfall grew "
        f"up telling stories of the one who went up the mountain and chose, for "
        f"all of them, to come home.\f"
        f"Thank you for playing Northfall.\f"
        f"( Press Z or ENTER to return to the title. )"
    )
