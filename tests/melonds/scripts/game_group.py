#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Print the ARM7 group (pt, dp, hgss) and game code of a ROM listed in
patch/games.json, e.g. "dp APAE".

usage: game_group.py ROM GAMES_JSON
"""
import hashlib
import json
import sys

h = hashlib.sha1(open(sys.argv[1], 'rb').read()).hexdigest()
for g in json.load(open(sys.argv[2]))['games']:
    if g['sha1'] == h:
        print(g['arm7'], g['code'])
        break
else:
    sys.exit('unsupported ROM (SHA-1 %s)' % h)
