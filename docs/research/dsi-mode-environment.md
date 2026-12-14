# What a DS game sees in nds-bootstrap's DSi mode

TWiLight Menu++ can run DS games through nds-bootstrap in "DSi mode". The
game is the same DS binary, but the console stays in DSi mode. From the
nds-bootstrap sources (commit 754e9dc) and what the patch relies on:

| Aspect | DSi mode for a DS game | Where in nds-bootstrap |
| --- | --- | --- |
| SCFG | left unlocked (SCFG_EXT bit 31 set); ARM9 SCFG_EXT = 0x8307F100, with bit 13 cleared unless VRAM boost is on; SCFG_CLK = 0x87 | `retail/bootloaderi/source/arm9/main.arm9.c` |
| Main RAM | 16 MB, linear: 0x02000000-0x02FFFFFF, no 4 MB mirroring | |
| ARM9 heap | the SDK's high heap pointer is patched (for example to 0x027C0000) | `retail/bootloaderi/source/arm7/patch_arm9.c` |
| Wi-Fi | GPIO_WIFI bit 8 set ("old NDS-Wifi mode"), so the game's NTR wireless code works | `retail/bootloaderi/source/arm7/main.arm7.c` |
| NDMA | channels 0 and 1 are used by the card engine | |
| ARM7 binary size 0x289C0 | special-cased by the patcher (`find_arm7.c`); none of these games has that size | `retail/*/source/arm7/find_arm7.c` |

## Consequences for an ARM7 patch

- **Telling DSi mode from DS mode**: SCFG_EXT (0x04004008) reads 0 in DS
  mode, so bit 31 set means DSi mode with SCFG available. The boot stub also
  checks for 16 MB by writing different markers to 0x027C0000 and 0x023C0000:
  with 4 MB they alias. Only then is the payload installed; otherwise the
  stub jumps to the original entry and the game runs unmodified.
- **Free memory**: 0x027C0000-0x027D7FFF (96 KB) lies above the patched heap
  end and below the ARM7's own region at 0x027E0000. The payload is copied
  there when the game's ARM7 starts, after the loader has finished with that
  area. This is the main assumption still to be confirmed on hardware.
- **Wi-Fi routing**: the game starts with GPIO_WIFI in DS mode. The payload
  switches to the Atheros module only for a WFC session and switches back
  afterwards.
- **SDIO vs SD card**: nds-bootstrap reads the ROM from the SD card through
  the controller at 0x04004800; the Wi-Fi module is on the separate controller
  at 0x04004A00, so the two do not conflict.

## ARM9 side

The games' own ARM9 MPU setup (as seen in the emulator, without
nds-bootstrap) maps only the first 4 MB of main RAM (region 1 =
0x02000000-0x023FFFFF) plus the 0x027FF000 system page and DTCM.
nds-bootstrap moves the ARM9 heap end above 4 MB, so it presumably widens
that region as well; this was not checked. The payload does not depend on it:
it runs only on the ARM7 and talks to the ARM9 through WM's normal callback
buffers.

## The 4 MB / 16 MB system area

DS software addresses the shared system area as 0x027FFxxx. With 4 MB of RAM
that is the same memory as 0x023FFxxx; with 16 MB it is not. Anything a
loader writes at 0x023FFxxx expecting the game to read it at 0x027FFxxx goes
missing. nds-bootstrap handles this; an emulator direct boot has to as well
(see [emulator-testing.md](emulator-testing.md)).
