# gen4-wpa

WPA/WPA2 Wi-Fi for Generation IV Pokémon games running in **DSi mode** on a
DSi or 3DS, for example through TWiLight Menu++ with nds-bootstrap's
"DSi mode" option.

> Status: patches for all six US releases pass end-to-end tests in a modified
> melonDS (open DSi and DS connections, WPA2-PSK, wrong passphrase, DS mode).
> **Not yet tested on real hardware.**

## What it does

- In DSi mode, Nintendo WFC connections in the game go through the
  DSi/3DS Atheros Wi-Fi module and support open, WEP, WPA and WPA2-PSK
  (TKIP/AES).
- The game uses the connections set up in the **DSi/3DS System Settings**
  (connections 4-6, plus 1-3).
- In DS mode (DS/DS Lite, flashcarts, or DSi with "DS mode") the game is
  unchanged.
- Local wireless (Union Room, trades/battles with nearby DSes, Mystery Gift
  over local wireless) still uses the original DS wireless code.

See [docs/DESIGN.md](docs/DESIGN.md) for how it works.

## Targets

| Game | Code | Patch | Emulator tests |
| --- | --- | --- | --- |
| Pokémon Diamond (US, rev 5) | ADAE | [ADAE.bps](patches/ADAE.bps) | pass |
| Pokémon Pearl (US, rev 5) | APAE | [APAE.bps](patches/APAE.bps) | pass |
| Pokémon Platinum (US) | CPUE | [CPUE_rev0.bps](patches/CPUE_rev0.bps) | pass |
| Pokémon Platinum (US, rev 1) | CPUE | [CPUE_rev1.bps](patches/CPUE_rev1.bps) | pass |
| Pokémon HeartGold (US) | IPKE | [IPKE.bps](patches/IPKE.bps) | pass |
| Pokémon SoulSilver (US) | IPGE | [IPGE.bps](patches/IPGE.bps) | pass |

Checksums are in [patches/README.md](patches/README.md).

## Using it

1. Apply the matching patch to your own dump with a BPS patcher (Flips,
   Rom Patcher JS, ...).
2. In the DSi/3DS **System Settings**, set up your WPA/WPA2 network under
   Internet, Connection Settings, Advanced Setup (connections 4-6).
3. Start the patched game from TWiLight Menu++ with nds-bootstrap set to run
   it in **DSi mode**.
4. In the game, Nintendo WFC Settings lists that network as one of
   Connections 1-3 ("Ready"); Test Connection and online features use it.

Notes:

- When DSi connections 4-6 are set up, the in-game list is a view of them;
  changes made in the game's Nintendo WFC Settings are not saved. Edit
  connections in System Settings. Without DSi connections, the game's own
  connections 1-3 work as before (and also go through the DSi Wi-Fi module).
- The WFC user ID (friend codes) is kept.
- Started in DS mode, the patched game behaves exactly like the original.
- If the passphrase is stored without the precomputed key, the game derives
  it on first connect, which takes a few seconds.

## Building

Requirements: `arm-none-eabi-gcc`, `python3`, `make`, and a C compiler for
the host tests.

```sh
make -C tests run                                      # host unit tests
python3 patch/build.py game.nds --bps-out game.bps     # locate hooks, build, make the patch
python3 patch/check_bps.py game.bps game.nds           # verify a patch
```

`patch/build.py` identifies the dump by SHA-1 (`patch/games.json`), locates
the hook points in its ARM7 binary, builds the payload and writes a BPS delta
patch (`FLIPS` or `flips` on `PATH`). End-to-end emulator tests are in
[tests/melonds/](tests/melonds/).

The patch is applied to **your own** legally dumped ROM. This repository
contains no game data and no patched ROMs.

## Credits

- DSi Atheros driver derived from BlocksDS DSWiFi (MIT): Stephen Stair,
  Dave Murphy, Max Thomas, Antonio Niño Díaz. See
  [THIRD_PARTY.md](THIRD_PARTY.md).

## License

Apache-2.0 (see [LICENSE](LICENSE)); the DSWiFi-derived files remain under
MIT as noted in their headers. The melonDS test harness in
[tests/melonds/](tests/melonds/) is GPL-3.0-or-later.
