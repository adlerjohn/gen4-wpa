# Testing in melonDS

The test setup is in [tests/melonds/](../../tests/melonds/) (GPL-3.0): a
patch series for melonDS commit 068ef39 and a runner. This page collects what
was learned while building it.

## Booting a DS game in DSi mode

melonDS normally boots DS cartridges in DS mode. The direct-boot patch
(`MELONDS_NTR_DSI_MODE`, `--ntr-dsi`) keeps the DSi state instead: SCFG_EXT9
0x8307D100, SCFG_EXT7 0x93FFFB06, 16 MB RAM. One catch: the direct boot
writes the system area (cartridge header copy, chip IDs, ...) while RAM is
still mirrored at 4 MB, so it lands at physical 0x3FF000. After switching to
16 MB the game reads 0x027FFxxx = physical 0x7FF000 and finds nothing; the
symptom is a white screen right after boot. Copying 0x3FF000-0x3FFFFF to
0x7FF000 fixes it.

## The DSi Wi-Fi model

melonDS emulates the Atheros module at the WMI level (`src/DSi_NWifi.cpp`)
with one open access point, "melonAP" (BSSID 00:F0:77:77:77:77, channel 6).
For this project it lacked:

- WPA: the beacon has no RSN IE, connect rejects anything but open, and
  WMI_ADD_CIPHER_KEY is unknown.
- Association info: the CONNECT event announced non-zero IE lengths but
  carried no IE bytes.

The patch series adds a WPA2-PSK mode (`MELONDS_AP_WPA2=<passphrase>`) with
an independent authenticator (melonDS's own SHA-1 and AES, not the payload's
crypto) that checks the handshake MICs, the message 2 RSN IE and the
installed keys, and only then lets data through. Frames are not encrypted,
so CCMP/TKIP themselves are not exercised.

Harmless messages from the model: `unknown SDIO read/write 04004AFC/AFE`
(undocumented registers the driver sets like DSWiFi does) and `WMI: unknown
ext cmd 002E:2009` (dbglog config).

## Two radios: make sure the right one passed

melonDS also emulates the DS (NTR) Wi-Fi with its own open "melonAP". A test
that only checks "the connection test succeeded" can pass through the game's
original NTR code. That is how a fallback bug was found: after a failed WPA
handshake the game silently connected over the NTR radio. The patched melonDS
logs which radio carried the first data frame (`[path] ...`), and the test
checker requires the expected one.

## Saves and savestates

The games need a save to show the main menu (without one they go straight
to the new-game intro). Writing a save failed every time in a state reached
through a chain of savestate loads in DSi mode: the ARM9 sent the backup
request (PXI tag 11), and the ARM7 card thread never answered. A single load
early in boot was fine. The runner therefore plays the intro in one
continuous run (in DS mode, on the clean ROM) and saves there; the save works
for both modes. Diagnosing this needed the harness's `threads` (NitroSDK
thread list; ARM9 `OSThread.next` at +0x68, ARM7 at +0x4C; thread info
pointers at 0x027FFFA0 and 0x027FFFA4) and `stack9` commands and the
`MELONDS_TRACE_PXI` / `MELONDS_TRACE_AUXSPI` traces.

## Getting through the games by script

`tests/melonds/scripts/intro.py` reacts to pixels instead of fixed timings
(text arrow, touch prompt, menus, naming keyboard; colours per game).
Game-specific facts:

- Platinum, Diamond, Pearl: after the controls/adventure info menu choose
  "No info needed"; the Poké Ball must be touched (pressing A there only
  repeats "Not that button!"); two naming keyboards (player, rival). The
  start menu in the bedroom is X, SAVE is the third item.
- HeartGold/SoulSilver: the opening topic menu is touch-only. The menu,
  and with it SAVE, only unlocks after Mom's scene downstairs (her script
  sets the bag and save-button flags). The player starts on tile (6,6) of the
  bedroom; the stairs warp is at (3,4) and triggers when walking left into it
  from the tile beside it. Save is on the bottom-screen menu, then YES.
- Main menus: Platinum CONTINUE / NEW GAME / NINTENDO WFC SETTINGS / Wii
  MESSAGE SETTINGS; Diamond/Pearl the first three; HGSS has CONNECT TO
  POKéWALKER third and NINTENDO WI-FI CONNECTION SETTINGS fourth.
- The Wi-Fi utility is the same in all games. Touch points used:
  "Nintendo Wi-Fi Connection Settings" (90,95), "Connection 1" (45,62),
  "Test Connection" (190,36).

Without JIT the headless runner does about 175 frames per second; an intro
takes 2-4 minutes, a connection test about one.
