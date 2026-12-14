# gen4-wpa

WPA/WPA2 Wi-Fi for Generation IV Pokémon games running in **DSi mode** on a
DSi or 3DS, for example through TWiLight Menu++ with nds-bootstrap's
"DSi mode" option.

> Status: work in progress. The WPA supplicant, crypto, access-point
> virtualization and the ARM7 DSi Wi-Fi backend are written and host-tested.
> Hook locations, the ROM patch builder and emulator/hardware testing come
> next and need the game ROMs.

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

| Game | Code | Status |
| --- | --- | --- |
| Pokémon Platinum (US) | CPUE | in progress |
| Pokémon HeartGold (US) | IPKE | in progress |
| Pokémon SoulSilver (US) | IPGE | in progress |
| Pokémon Diamond/Pearl (US) | ADAE/APAE | planned (older SDK) |

## Building

Requirements: `arm-none-eabi-gcc`, `python3`, `make`, and a C compiler for
the host tests.

```sh
make -C tests run          # host unit tests (crypto, WPA handshake, AP config)
make -C arm7 GAME=<code>   # ARM7 payload for one game (after symbol location)
```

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
