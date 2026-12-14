#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Emit a melonds-headless script that plays Pokemon Platinum's new-game
intro from power-on and saves in the player's room, reacting only to what
is on screen (text arrows, touch prompts, menus, the naming keyboard).

usage: pt_intro.py END [SHOT_EVERY] [SAVE_AT]
"""
import sys

end = int(sys.argv[1])
shot_every = int(sys.argv[2]) if len(sys.argv) > 2 else 500
save_at = int(sys.argv[3]) if len(sys.argv) > 3 else 0

ARROW = "ifrect 239 170 248 184 413020 16"            # text box "more" arrow
ICON = "ifrect 212 170 228 178 fbbac3 24"              # "touch the screen" icon
YESNO = "ifnotpix 20 300 f3f3b2 30 ifrect 110 266 146 280 e05050 60"
NOTYESNO = "ifpix 20 300 f3f3b2 30"
TOPYN = "ifpix 50 40 fbfbfb 10 ifpix 12 40 496179 16"  # top-screen YES/NO
INFO = "ifpix 130 40 fbfbfb 10 ifpix 100 40 fbfbfb 10 ifpix 12 40 fbfbfb 10"
INFO_LAST = "ifpix 11 63 595951 20"                    # cursor on NO INFO NEEDED
INFO_NOT_LAST = "ifnotpix 11 63 595951 20"
KB = "ifpix 216 263 cb92fb 16 ifpix 20 300 f38271 16"  # naming keyboard
NOT_KB = "ifnotpix 216 263 cb92fb 16"
NOT_MENU = "ifnotpix 130 40 fbfbfb 10"

out = ["1620 press START 6"]
for f in range(1700, end, 6):
    out.append(f"{f} {ICON} {YESNO} touch 128 82 4")
    out.append(f"{f} {ICON} {NOTYESNO} touch 128 98 4")
for f in range(1700, end, 30):
    out.append(f"{f+3} {ARROW} press A 4")
for f in range(1700, end, 40):
    out.append(f"{f+17} {TOPYN} press A 4")
    out.append(f"{f+9} {INFO} {INFO_LAST} press A 4")
    out.append(f"{f+29} {INFO} {INFO_NOT_LAST} press DOWN 4")
for f in range(1700, end, 60):
    out.append(f"{f+11} {KB} touch 35 100 4")
    out.append(f"{f+41} {KB} touch 216 71 4")
# Scenes that wait for A without showing the arrow (gender pick, TV show).
for f in range(1700, end, 200):
    out.append(f"{f+97} {NOT_KB} {NOT_MENU} press A 4")
for f in range(0, end + 1, shot_every):
    out.append(f"{f} shot s_{f:05d}")
if save_at:
    out += [f"{save_at} press X 4", f"{save_at+40} press DOWN 4",
            f"{save_at+60} press DOWN 4", f"{save_at+80} press A 4",
            f"{save_at+300} press A 4"]
print("\n".join(sorted(out, key=lambda c: int(c.split()[0]))))
