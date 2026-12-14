#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Emit a melonds-headless script that plays a Gen 4 Pokemon new-game intro
from power-on and saves in the player's room, reacting only to what is on
screen (text arrows, touch prompts, menus, the naming keyboard).

usage: intro.py GAME [SHOT_EVERY]
  GAME: pt (Platinum), dp (Diamond), pe (Pearl) or hg (HeartGold/SoulSilver)

The script ends with "quit" once the save has been written.
"""
import sys

# Per-game screen colours (RRGGBB) used by the rules below.
GAMES = {
    'pt': dict(arrow='413020', ball_bg='f3f3b2', box_border='496179',
               cursor='595951', kb_ok='cb92fb', kb_bg='f38271'),
    'dp': dict(arrow='515959', ball_bg='bacbe3', box_border='496179',
               cursor='595951', kb_ok='cb92fb', kb_bg='f38271'),
    'pe': dict(arrow='515959', ball_bg='e3c3db', box_border='496179',
               cursor='595951', kb_ok='cb92fb', kb_bg='f38271'),
    'hg': dict(arrow='616161', arrow_rect='243 174 247 178', ball_bg='000000',
               box_border='496179', cursor='595951', kb_ok='cb92fb',
               kb_bg='f38271',
               # topic menu: touch NO INFO NEEDED
               extra=['ifpix 60 344 00bacb 40 touch 128 152 4']),
}

game = sys.argv[1]
c = GAMES[game]
shot_every = int(sys.argv[2]) if len(sys.argv) > 2 else 100000

ARROW = f"ifrect {c.get('arrow_rect', '239 170 248 184')} {c['arrow']} 16"  # "more" arrow
ICON = "ifrect 212 170 228 178 fbbac3 24"                # "touch the screen" icon
YESNO = f"ifnotpix 20 300 {c['ball_bg']} 30 ifrect 110 266 146 280 e05050 60"
NOTYESNO = f"ifpix 20 300 {c['ball_bg']} 30"
TOPYN = f"ifpix 50 40 fbfbfb 10 ifpix 12 40 {c['box_border']} 16"  # top YES/NO
INFO = "ifpix 130 40 fbfbfb 10 ifpix 100 40 fbfbfb 10 ifpix 12 40 fbfbfb 10"
INFO_LAST = f"ifpix 11 63 {c['cursor']} 20"             # cursor on the last item
INFO_NOT_LAST = f"ifnotpix 11 63 {c['cursor']} 20"
KB = f"ifpix 216 263 {c['kb_ok']} 16 ifpix 20 300 {c['kb_bg']} 16"  # naming keyboard
NOT_KB = f"ifnotpix 216 263 {c['kb_ok']} 16"
NOT_MENU = "ifnotpix 130 40 fbfbfb 10"

def rules(first, last):
    out = []
    for f in range(first, last, 6):
        out.append(f"{f} {ICON} {YESNO} touch 128 82 4")
        out.append(f"{f} {ICON} {NOTYESNO} touch 128 98 4")
    for f in range(first, last, 30):
        out.append(f"{f+3} {ARROW} press A 4")
    for f in range(first, last, 40):
        out.append(f"{f+17} {TOPYN} press A 4")
        out.append(f"{f+9} {INFO} {INFO_LAST} press A 4")
        out.append(f"{f+29} {INFO} {INFO_NOT_LAST} press DOWN 4")
    for f in range(first, last, 20):
        for rule in c.get('extra', []):
            out.append(f"{f+5} {rule}")
    for f in range(first, last, 60):
        out.append(f"{f+11} {KB} touch 35 100 4")
        out.append(f"{f+41} {KB} touch 216 71 4")
    # Scenes that wait for A without showing the arrow (gender pick, TV show);
    # not while the touch icon is up (A there counts as a wrong press).
    for f in range(first, last, 200):
        out.append(f"{f+97} {NOT_KB} {NOT_MENU} ifnotrect 212 170 228 178 fbbac3 24 press A 4")
    return out


# Per game: reactive window(s), then the scripted steps that reach the save.
if game in ('pt', 'dp', 'pe'):
    # In the player's room after the intro: X, SAVE (third item), YES.
    end, save_at, total = (13500, 14000, 16500) if game == 'pt' else (13000, 13500, 16000)
    out = ["1620 press START 6"] + rules(1700, end)
    out += [f"{save_at} press X 4", f"{save_at+40} press DOWN 4",
            f"{save_at+60} press DOWN 4", f"{save_at+80} press A 4",
            f"{save_at+300} press A 4", f"{total-100} press A 4"]
else:
    # HGSS only enables the menu after Mom's scene downstairs: walk from the
    # start tile (6,6) to the stairs at (3,4), let the scene play, then tap
    # SAVE on the touch menu and YES.
    total = 15500
    out = ["1620 press START 6"] + rules(1700, 8900)
    out += ["9000 press LEFT 50", "9070 press UP 40", "9130 press LEFT 24"]
    out += rules(9300, 12500)
    out += ["13010 touch 123 75 4", "13300 touch 232 96 4", f"{total-100} press A 4"]
out.append(f"{total} quit")
for f in range(0, total + 1, shot_every):
    out.append(f"{f} shot s_{f:05d}")
print("\n".join(sorted(out, key=lambda c: int(c.split()[0]))))
