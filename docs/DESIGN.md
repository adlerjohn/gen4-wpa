# Design: DSi-mode WPA/WPA2 for Gen IV Pokémon

The research behind this design (addresses per game, firmware formats, WMI
details, emulator findings) is in [research/](research/).

## Problem

Gen IV games are DS (NTR) titles. Their ARM7 binary is the stock NitroSDK
"ichneumon" component, and its wireless manager (WM/WL) drives only the
original DS Wi-Fi hardware, which supports open and WEP networks. Nintendo WFC
(DWC) on the ARM9 picks its access point from the three DS "connection" slots
in the firmware flash.

DSi and 3DS consoles also have an Atheros AR600x module on SDIO, which DSi
software uses for WPA/WPA2. Its settings ("connections 4-6") are stored in
extra firmware slots that DS games never read. When TWiLight Menu++ /
nds-bootstrap starts a DS game in DSi mode, SCFG stays unlocked and main RAM
is 16 MB, so the ARM7 can reach the Atheros module. The game simply does not
know how to use it.

## Approach

Everything happens on the ARM7, except for the optional main-menu notice. The
ARM9 networking stack (WCM/CPS/DWC) is unchanged and keeps talking WM.

```
ARM9: DWC -> WCM -> WM API --PXI--> ARM7: WMSP_RequestThread
                                           | request table (patched in DSi mode)
                                           |-- local wireless APIs ---> original WM/WL (DS radio)
                                           `-- infrastructure APIs ---> wm_twl.c -> wifi.c -> ath.c -> sdio.c
                                                                         (worker thread)    (Atheros)
ARM9: DWC reads AP slots --PXI--> ARM7 SPI thread: NVRAM_ExecuteProcess
                                           `-- read/page-write call sites (patched) -> apcfg.c
```

### Boot stub (`arm7/stub/stub.S`)

The patch appends a small stub, a descriptor and the payload image to
`arm7.bin`, and points the header's ARM7 entry at the stub. The stub checks:

1. `SCFG_EXT7` bit 31 is set (SCFG unlocked: DSi mode), and
2. `0x027C0000` does not mirror `0x023C0000` (16 MB RAM mapping).

If both hold, the stub copies the payload to `0x027C0000`, clears its `.bss`
and applies a builder-generated patch list (word writes into the still
unrelocated ARM7 image). Then it jumps to the original entry. In DS mode
nothing changes: the game runs exactly as before.

`0x027C0000-0x027D7FFF` (96 KB) is free in nds-bootstrap's DSi-mode layout:
it sits between the patched end of the ARM9 heap (`0x027C0000`) and
nds-bootstrap's cache tables (`0x027D8000`). The payload uses about 39 KB.

### WM request hooks (`arm7/src/wm_twl.c`)

The patched request-table entries point to `h_*` (ARM-mode) handlers:

| API | DSi-mode behaviour |
| --- | --- |
| `Initialize`, `Enable` | capture `WMArm7Buf`/`WMStatus` pointers, then call the original |
| `StartScanEx` | start the Atheros session (first call); scan with WMI; return `WMBssDesc` entries |
| `EndScan`, `StartConnect`, `Disconnect`, `SetDCFData`, `EndDCF` | served by the Atheros backend while a session is active |
| `Reset`, `End`, `PowerOff` | end the Atheros session (radio path back to DS mode), then call the original |
| all others | original code |

After a failed attempt WCM may reset WM and call `StartConnect` again without
a new scan. If the target BSS came from the Atheros scan table (and carries no
DS game info), the hook restarts the Atheros session instead of falling
through to the original code; that original NTR path is only right for
DS-to-DS parents. The NTR path is also never used for an SSID that is
configured as WPA/WPA2: it can only do open/WEP and would join an open
look-alike access point with the same name.

Only WCM (Nintendo WFC) uses `StartScanEx` in these games. Local wireless
(Union Room, Mystery Gift over local wireless, etc.) uses `StartScan`/`StartParent`
and never touches the new code. The original `StartDCF`, `SetWEPKeyEx`,
`SetLifeTime` and `SetBeaconIndication` only update state or WL parameters and
stay unhooked.

Callbacks to the ARM9 use the game's own `WMSP_GetBuffer4Callback2Wm9` /
`WMSP_ReturnResult2Wm9`, with the same structures and state transitions as
the original handlers (see the NitroSDK decompilation, `libraries/wm/src/ARM7`).

### Worker thread

A worker thread runs at priority 13, below the RTC thread at 12, so it never
interrupts the game's RTC bit-banging. It performs all SDIO/Atheros I/O.
Request handlers post a command and wait, just as the original handlers wait on
the WL library. The worker uses only the game's OS primitives: message queues
and alarms, plus `OS_CreateThread`.

Received data frames become `WM_STATECODE_DCF_IND` callbacks in the ARM9's
DCF receive buffers. EAPOL frames go to the supplicant.

### Atheros driver (`sdio.c`, `ath.c`, `wifi.c`)

The driver is derived from BlocksDS DSWiFi's DSi driver (MIT), with these
differences:

- SDIO uses CPU FIFO transfers only. nds-bootstrap uses NDMA channels 0/1 for
  SD access while a game runs.
- Polling replaces interrupts. The game's IRQ dispatcher does not service the
  DSi IRQ2 sources.
- The firmware already loaded by the DSi menu is restarted through BMI. No
  firmware images are carried.
- The I2C, RTC and GPIO helpers are reimplemented, because the payload cannot
  link libnds.
- Scanning is per channel, to match WCM's per-channel `StartScanEx` calls. It
  keeps a persistent BSS table so a later connect still knows the AP's
  ciphers.
- WPA1 (TKIP) is supported in addition to WPA2.
- The exact RSN/WPA IE from the association request (in the WMI connect
  event) is used for EAPOL message 2.
- Keys are installed after the EAPOL reply is sent, with the same
  synchronize/dummy-frame barrier as DSWiFi.

### WPA supplicant (`eapol.c`, `crypto/`)

The supplicant handles the IEEE 802.11i 4-way handshake and group key
handshake for RSN and WPA1, with CCMP and TKIP, and descriptor versions 1
(HMAC-MD5/RC4) and 2 (HMAC-SHA1/AES key wrap). It validates replay counters
and MICs. The PMK normally comes precomputed from the DSi settings. If it is
missing, the supplicant derives it with PBKDF2 (4096 iterations). That is
the only hot path, so the SHA-1 code is built with `-O2`, pads in whole
blocks and runs its rounds as four fixed-function loops, and PBKDF2
compresses the HMAC key's inner and outer pad blocks once, leaving two SHA-1
compressions per iteration instead of four. In melonDS (DSi mode) the
derivation alone takes 11.5 s of emulated ARM7 time, down from 49 s before
these changes (a test ROM running the payload's `pbkdf2_sha1` from main RAM
with interrupts off). In Platinum's Test Connection, a passphrase-only
connection associates about 760 frames (12.7 s) later than one with a
stored PMK; before these changes it was about 3200 frames (53 s). The
derived PMK is kept for the session, keyed by SSID and passphrase, so WCM's
connection retries do not derive it again.

### Access point virtualization (`apcfg.c`)

DWC only offers DS slots 1-3. In DSi mode, ARM9 reads of those flash pages
return virtual pages:

- They list the configured DSi slots 4-6 first, then any configured DS slots,
  with at most 3 entries.
- WPA/WPA2 entries appear as open networks, which is how DWC needs to see
  them.
- The WFC user ID (bytes 0xF0-0xFD) always comes from the real pages, so
  friend codes and the WFC profile stay intact.

ARM9 writes to those pages are applied to the virtual view, so DWC's
read-back verification loops still terminate. Only the WFC user-ID bytes are
merged into the real flash, so the user's real connection settings are never
modified in DSi mode. When no DSi slot is configured, reads pass through
untouched, and DS slots (open/WEP) still connect through the Atheros module.

The NVRAM hooks run on the game's SPI thread, which NitroSDK creates with a
512-byte stack (`SPI_THREAD_STACK_SIZE`), and the first hooked access builds
the virtual pages there. `apcfg_load` therefore keeps its work buffers
(about 2.2 KB: three DS pages, one DSi slot, the parsed entries) in static
memory. With them on the stack it overflowed the SPI thread's stack; in
Mario Kart DS that crashed the ARM7 at boot. Per GCC's `-fstack-usage`, the
deepest hook path (`h_nvram_page_write` or `h_nvram_page_program` calling
`apcfg_load`) now needs about 120 bytes of payload stack, plus the game's own
NVRAM functions. `arm7/Makefile` builds `apcfg.c` with `-Wstack-usage=256`,
so a large local there fails the build.

Consequence for players: when at least one DSi connection (4-6) is set up,
Nintendo WFC Settings in the game shows the virtual list (for example the
DSi connection 4 as "Connection 1, Ready"), and changes made there last only
until the game is restarted. Connections are managed in System Settings.

### ARM9 main menu notice (not implemented)

A notice when "Nintendo WFC Settings" is selected in DSi mode, pointing to
System Settings, would need ARM9 overlay code and a new text-archive entry
per game. It is not part of this version; the patch changes only the ARM7
binary and the ROM header. Starting points are in
[research/arm9.md](research/arm9.md).

## WMStatus layout

The payload uses `WMStatus` offsets from the NitroSDK 4.2 headers. Computed
with GCC for ARM, they are identical whether `OSTick` (u64) is 4- or 8-byte
aligned, because every 64-bit member is naturally aligned. The structure is
0x7D0 bytes, which fits `WM_STATUS_BUF_SIZE` (0x800). The values are in
`arm7/src/game.h`.

## Verification status

| What | How |
| --- | --- |
| Crypto primitives | Known-answer tests (FIPS, RFC 2202, IEEE 802.11i, RFC 3394, RFC 6229), plus SHA-1 padding boundaries and PBKDF2 key lengths 63, 64 and 100 against Python's `hashlib` |
| EAPOL supplicant | Simulated authenticator: 5 cipher/protocol combinations, forged/replayed frames, rekey |
| AP virtualization | Simulated 128 KB DSi flash, including DWC-style read-modify-write/verify |
| ARM7 payload | Builds with `-Werror` for all six supported dumps; `apcfg.c` also with `-Wstack-usage=256` (SPI thread stack) |
| End to end (emulator) | Modified melonDS (`tests/melonds/`), all six dumps: Nintendo WFC Settings → Test Connection succeeds against an open AP, a WPA2-PSK AP (PMK stored, and passphrase only so the payload runs PBKDF2) and an open DS connection 1; a wrong passphrase fails with error 51300 and sends no data; DS mode uses the original NTR wireless code |
| BPS patches | `patch/check_bps.py`: patches reproduce the expected target, and no literal 32-byte window they carry occurs in the clean ROM |
| Real hardware | Not tested yet (DSi/3DS with TWiLight Menu++ and nds-bootstrap in DSi mode) |

The emulator boots the game directly in DSi mode with nds-bootstrap's memory
layout (16 MB, SCFG unlocked) rather than running nds-bootstrap itself, and its
access point checks the WPA key management (handshake MICs, RSN IE, installed
keys) but does not encrypt frames on the emulated air.
