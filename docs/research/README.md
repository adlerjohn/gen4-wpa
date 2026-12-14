# Research notes

Notes for anyone building on this project or doing similar work on other
NitroSDK games: what we found, where it is in the binaries, and what turned
out to matter. Everything here was checked against the six supported US dumps
(Diamond, Pearl, Platinum rev 0/1, HeartGold, SoulSilver) and, where noted,
in the modified melonDS. Nothing has been checked on real hardware yet.

| File | Topic |
| --- | --- |
| [arm7.md](arm7.md) | The games' ARM7 binaries: layout, WM request table, symbols and call sites per game, ABI details |
| [wifi-settings.md](wifi-settings.md) | Wi-Fi connection slots in the DS/DSi firmware flash, and how DWC reads and writes them |
| [dsi-wifi.md](dsi-wifi.md) | Driving the DSi Atheros module from a DS game's ARM7: bring-up, WMI, keys, EAPOL framing |
| [dsi-mode-environment.md](dsi-mode-environment.md) | What a DS game sees when nds-bootstrap runs it in DSi mode |
| [arm9.md](arm9.md) | Pointers for ARM9-side work (main menu notice), not implemented |
| [emulator-testing.md](emulator-testing.md) | Testing in melonDS: what works, what had to be added, pitfalls |

## The problem in one paragraph

Gen IV games use NitroSDK's WM library on the ARM7 to drive the DS
("NTR") wireless hardware, which can only do open and WEP networks. DWC
(Nintendo WFC) and its WCM layer ask WM to scan (`WM_StartScanEx`), connect
(`WM_StartConnect`) and exchange 802.3 frames (`WM_SetDCFData`, DCF
indications). On a DSi or 3DS in DSi mode the same ARM7 can instead drive the
Atheros AR6002-family module over SDIO, which does WPA/WPA2 key management in
firmware once the host completes the EAPOL handshake. The patch replaces the
infrastructure-mode WM requests with an Atheros backend and lets DWC see the
DSi-only connections (4-6) through a virtual view of connection slots 1-3.

## Quick facts

- One ARM7 binary per pair: Diamond = Pearl, Platinum rev 0 = rev 1,
  HeartGold = SoulSilver (byte-identical, see [arm7.md](arm7.md)).
- Only WCM (Nintendo WFC) calls `WM_StartScanEx`; local wireless (Union Room,
  trades, local Mystery Gift) uses other WM entry points. Hooking
  `StartScanEx` and following WCM's session is enough to separate the two.
- DWC reads connection settings through the ARM7 NVRAM service; hooking five
  call sites in `NVRAM_ExecuteProcess` is enough to present a different view.
- Metrowerks passes a 64-bit argument in r1:r2 when r0 holds a pointer
  (`OS_SetAlarm`), not r2:r3 as AAPCS would.
- After a failed attempt, WCM resets WM and reconnects without scanning
  again. A backend must handle `StartConnect` without a prior `StartScanEx`.
- The Atheros firmware's WMI auth/crypto values on the DSi are
  NONE=1, WPA-PSK=3, WPA2-PSK=5 and NONE=1, WEP=2, TKIP=3, AES=4.

## Sources used

Public repositories, at the commits we read:

| Repository | Commit | Used for |
| --- | --- | --- |
| [ntrtwl/NitroSDK](https://github.com/ntrtwl/NitroSDK) | 1302d79 | WM, OS, PXI, CARD, NVRAM internals (ARM7 and ARM9) |
| [ntrtwl/NitroWiFi](https://github.com/ntrtwl/NitroWiFi) | 9b762d8 | WCM behaviour |
| [ntrtwl/NitroDWC](https://github.com/ntrtwl/NitroDWC) | 9136bfa | DWC connection settings handling |
| [blocksds/dswifi](https://github.com/blocksds/dswifi) | 746c410 | DSi Atheros bring-up, WMI usage (MIT) |
| [shinyquagsire23/dsiwifi](https://github.com/shinyquagsire23/dsiwifi) | 4692156 | DSi Wi-Fi reference |
| [DS-Homebrew/nds-bootstrap](https://github.com/DS-Homebrew/nds-bootstrap) | 754e9dc | DSi-mode environment for DS games |
| [melonDS-emu/melonDS](https://github.com/melonDS-emu/melonDS) | 068ef39 | Emulation, DSi Atheros model |
| [pret/pokediamond](https://github.com/pret/pokediamond), [pokeplatinum](https://github.com/pret/pokeplatinum), [pokeheartgold](https://github.com/pret/pokeheartgold) | b623abe, 518e406, 1d3ed07 | Game-side code, maps, menus |

The ARM7 analysis itself was done on the game binaries with
`patch/arm7dis.py` (splits the autoload blocks and disassembles them) and
`patch/locate_arm7.py` (finds everything by structure, not by address).
