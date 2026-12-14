# Wi-Fi connection slots in the firmware flash

DS games, through DWC, only know connection slots 1-3. The DSi keeps three
more slots (connections 4-6) for WPA/WPA2 and other DSi-only settings. Both
live in the firmware SPI flash (128 KB on the DSi), next to the user
settings.

## Where

- User settings address = `u16` at flash offset 0x20, times 8. On the DSi
  dump we used this is 0x1FE00.
- DS slots 1-3: three 0x100-byte pages at user - 0x400, user - 0x300 and
  user - 0x200 (0x1FA00, 0x1FB00, 0x1FC00).
- DSi slots 4-6: three 0x200-byte records at user - 0xA00, user - 0x800 and
  user - 0x600 (0x1F400, 0x1F600, 0x1F800).

## Page layout

Offsets within a slot (DS slots use 0x00-0xFF; DSi slots add 0x100-0x1FF):

| Offset | Size | DS slots 1-3 | DSi slots 4-6 |
| --- | --- | --- | --- |
| 0x00 | 0x40 | unused by DS software | DSi-only data (cleared in the patch's virtual pages) |
| 0x40 | 32 | SSID | SSID |
| 0x80 | 4 x 16 | WEP keys | WEP keys |
| 0xC0 | | static IP settings: address, gateway, DNS 1/2, subnet | same |
| 0xE6 | 1 | WEP mode | WEP mode |
| 0xE7 | 1 | status: 00 normal, 01 AOSS, FF unused | 00 open/WEP, 10 WPA/WPA2, 13 WPS+WPA, FF unused |
| 0xE8 | 1 | | SSID length |
| 0xEA | 2 | | MTU |
| 0xEF | 1 | configured flag | configured flag (seen as 01, also on some unused slots) |
| 0xF0 | 14 | WFC user ID and related data | same |
| 0xFE | 2 | CRC-16 of 0x00-0xFD | CRC-16 of 0x00-0xFD |
| 0x100 | 32 | | PMK (precomputed; may be all zero) |
| 0x120 | 64 | | passphrase |
| 0x181 | 1 | | WPA type: 4 WPA-TKIP, 5 WPA2-TKIP, 6 WPA-AES, 7 WPA2-AES |
| 0x1FE | 2 | | CRC-16 of 0x100-0x1FD |

CRC-16 here is polynomial 0xA001 (reflected) with initial value 0 (the user
settings block uses 0xFFFF instead). `tests/melonds/make_test_firmware.py` writes valid slots and
is a compact reference for the layout.

If the PMK is all zero the passphrase must be turned into the PMK
(PBKDF2-HMAC-SHA1, 4096 rounds, SSID as salt). On the ARM7 this takes about
12 seconds even with the HMAC pad states precomputed (two SHA-1 compressions
per round); the patch does it at connect time, once per session.

## How DWC uses the slots

- DWC (on the ARM9) reads the three DS pages through the ARM7 NVRAM service
  (PXI tag 4), which ends up in `NVRAM_ExecuteProcess` with READ or
  FAST_READ requests.
- It writes with PAGE_ERASE + PAGE_PROGRAM or with PAGE_WRITE, then reads the
  page back and repeats the write until the read-back matches. A layer that
  changes what reads return must therefore also show the ARM9 its own
  writes, or the verification never ends.
- The WFC user ID (friend codes, the WFC profile) is stored in bytes
  0xF0-0xFD of the pages; DWC writes it there when the profile is created or
  changed.
- The in-game "Nintendo WFC Settings" utility shows a slot as Ready or None
  from the status byte and lets the user edit SSID, WEP and IP settings; it
  has no notion of WPA.

## What the patch does with this (`arm7/src/apcfg.c`)

Only when at least one DSi slot is configured:

- Reads of the three DS pages return virtual pages: the configured DSi slots
  first, then configured DS slots, at most three. WPA/WPA2 entries appear as
  open networks (status 00, no WEP), the real security settings stay on the
  ARM7.
- Writes update the virtual page (so DWC's verification succeeds). Only bytes
  0xF0-0xFD are merged into the real flash page, with its CRC recomputed, so
  the user ID survives and the real connection settings are never changed.
  Other edits made in the game last until it is restarted.
- When no DSi slot is configured, reads and writes pass through unchanged.

Consequences a player can see: DSi slots take precedence, so with all of 4-6
configured the DS slots 1-3 are not reachable in DSi mode; and the in-game
settings screen cannot change DSi connections.
