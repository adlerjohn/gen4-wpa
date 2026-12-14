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
- The game uses the connections set up in the DSi **System Settings**
  (connections 4-6, plus 1-3).
- In DS mode (DS/DS Lite, flashcarts, or DSi with "DS mode") the game is
  unchanged.
- Local wireless (Union Room, trades/battles with nearby DSes, Mystery Gift
  over local wireless) is left to the original DS wireless code.

See [docs/DESIGN.md](docs/DESIGN.md) for how it works, and
[docs/research/](docs/research/) for the research behind it: ARM7 layout and
addresses for every supported game, the firmware Wi-Fi settings format,
driving the DSi Wi-Fi module, nds-bootstrap's DSi mode, ARM9 pointers and
emulator testing notes, written for anyone who wants to build on this.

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

## Quick guide

1. **Patch your own dump.** Pick the patch for your game from the table
   above and apply it with any BPS patcher, for example
   [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/) in a browser
   or Flips:

   ```sh
   flips --apply CPUE_rev0.bps "Pokemon Platinum.nds" "Pokemon Platinum (WPA).nds"
   ```

   The patcher checks the checksum and refuses a different dump.
2. **Set up the network on the DSi.** System Settings, Internet, Connection
   Settings, Advanced Setup, then one of **Connection 4, 5 or 6**: choose
   the access point, set the security (WPA/WPA2, AES or TKIP) and the
   passphrase, save, and let the console run its connection test.
3. **Run the game in DSi mode.** Put the patched ROM on the SD card, and in
   TWiLight Menu++ set the game's per-game setting "Run in" to **DSi mode**
   (nds-bootstrap's DSi mode).
4. **Connect in the game.** On the main menu choose Nintendo WFC Settings,
   then Nintendo Wi-Fi Connection Settings. Your DSi connection is listed as
   Connection 1 (or 2, 3) with status Ready. Test Connection should succeed;
   the game's online features use the same connection.

## Screenshots

From the end-to-end tests in melonDS (Platinum, emulated WPA2-PSK access
point named "melonAP"):

<table>
<tr>
<td align="center" width="33%"><img src="docs/images/wfc-connection-list.png" alt="Connection list" width="240"><br>DSi connection 4 listed as Connection 1</td>
<td align="center" width="33%"><img src="docs/images/wfc-connection-1.png" alt="Connection 1 settings" width="240"><br>Its settings as the game sees them</td>
<td align="center" width="33%"><img src="docs/images/wfc-testing.png" alt="Testing connection" width="240"><br>Test Connection running</td>
</tr>
<tr>
<td align="center"><img src="docs/images/wfc-wpa2-success.png" alt="Connection successful" width="240"><br>WPA2 handshake done, test passed</td>
<td align="center"><img src="docs/images/wfc-wrong-passphrase.png" alt="Error 51300" width="240"><br>Wrong passphrase: error 51300, nothing sent</td>
<td></td>
</tr>
</table>

## Limitations

**DSi connections 4-6**

- They can only be set up and changed in the DSi **System Settings**. The
  game cannot show more than three connections, so in DSi mode its
  Nintendo WFC Settings lists the configured DSi connections 4-6 first and
  then fills any remaining places with configured connections 1-3. With all
  three of 4-6 set up, connections 1-3 cannot be used in DSi mode.
- That list is a view. Changes made in the game's Nintendo WFC Settings
  (editing, "Erase Settings", new connections) apply until the game is
  restarted and are never written to the console's settings. Only the WFC
  user ID (friend codes) is saved, as usual.
- A WPA/WPA2 connection appears in the game as an open network (empty WEP
  key); the real security settings are used when connecting.
- If no DSi connection 4-6 is set up, the game's connections 1-3 behave as in
  the original game (and are edited and saved there as usual).

**Other**

- **Not yet tested on real hardware.** All testing so far is in a modified
  melonDS; see [Verification](docs/DESIGN.md#verification-status).
- WPA/WPA2 **Personal** (PSK) only, as on the DSi itself. WPA2-AES is tested
  end to end in the emulator; WPA/TKIP is covered by host tests only.
- If System Settings stored the passphrase without the precomputed key, the
  first connection takes about 13 extra seconds while the game derives it
  (once per session).
- There is no in-game notice pointing to System Settings (this would need
  ARM9 changes; see [docs/research/arm9.md](docs/research/arm9.md)).
- US releases only (Diamond and Pearl rev 5, Platinum rev 0 and 1,
  HeartGold, SoulSilver). Other versions would need an entry in
  `patch/games.json` and testing; the ARM7 hook locator finds its hook points
  by code structure rather than fixed addresses, so it is a good starting
  point.
- On a 3DS, whether DSi-mode software sees the network as a connection 4-6
  has not been checked.
- Started in DS mode, the patched game behaves exactly like the original
  (tested). Local wireless (Union Room, trades and battles with nearby
  systems) is left to the original DS wireless code in both modes by design;
  it has not been tested in DSi mode.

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
