# The games' ARM7 binaries

## Identity

The ARM7 binary is the NitroSDK "ichneumon" component (sound, wireless,
touch, RTC, NVRAM and card services). Each game pair shares one binary:

| Games | ROM offset | Size | SHA-1 of the ARM7 binary |
| --- | --- | --- | --- |
| Diamond, Pearl (US rev 5) | 0x30D000 | 0x2931C | `39aacbf97ae65b17783057aeed06b80049b18dee` |
| Platinum (US rev 0, rev 1) | 0x409800 | 0x277FC | `082bb349ae7d057edbbd91a07316b1402b18b803` |
| HeartGold, SoulSilver (US) | 0x2F7400 | 0x276D8 | `1d0b3418b85fa8b5e1a9e345d3a182073cb968ac` |

All three load at and start from 0x02380000. Diamond/Pearl use an older SDK
build than Platinum and HGSS; the code differs, the structures the patch
touches do not.

## Autoload layout

The crt0 copies three blocks out of the binary before `main`:

| Block | Destination | DP size / bss | Pt size / bss | HGSS size / bss |
| --- | --- | --- | --- | --- |
| MAIN | 0x027E0000 | 0xDC / 0 | 0xBC / 0 | 0xBC / 0 |
| WRAM | 0x037F8000 | 0xF70C / 0x4220 | 0xEC94 / 0x4238 | 0xEBA4 / 0x421C |
| EXT | 0x06000000 | 0x19960 / 0x1590 | 0x188A0 / 0x1590 | 0x188A4 / 0x1590 |

- **EXT** holds the WM and WL (wireless firmware interface) code in ARM7
  VRAM. VRAM is not always mapped, so a copy is kept in main RAM: **MAIN**
  contains `WVR_ShelterExtWram` and the shelter buffer starts at 0x027E00BC.
  Whenever WVR (the wireless VRAM manager) starts, the shelter is copied back
  to VRAM. Anything patched in EXT at runtime must be patched in the shelter
  copy too (the live table is at shelter + (address - 0x06000000)).
- **WRAM** (shared WRAM mapped to the ARM7) holds OS, PXI, SPI/NVRAM and the
  rest.
- Patching the binary *before* the autoload copy (as this project does from
  a boot stub) avoids having to track the shelter.

`patch/arm7dis.py` splits a binary into these blocks and disassembles them,
resolving the `ldr pc, [pc, #-4]` veneers used for calls between blocks.

## WM request table

ARM9 WM calls arrive over PXI (FIFO tag 10). `WmspPxiCallback` posts them to a
message queue; `WMSP_RequestThread` takes each request and dispatches it
through a table of 46 handlers (indexed by `WM_APIID_*`) with
`mov lr, pc; bx r1`, so handlers can be ARM or Thumb. The first word of the
request buffer is the API id; `req[1]`/`req[2]` of Initialize/Enable are the
`WMArm7Buf` and `WMStatus` pointers.

Handlers report back with `WMSP_GetBuffer4Callback2Wm9()` (a callback buffer
in shared memory: API id, error code, state code, ...) and
`WMSP_ReturnResult2Wm9(buf)`. Indications (connect, disconnect, DCF frame
received) use API id 128 with the same pair.

API ids used by WCM/DWC and hooked by this project: Initialize 0, Reset 1,
End 2, Enable 3, PowerOff 6, EndScan 11, StartConnect 12, Disconnect 13,
SetDCFData 18, EndDCF 19, StartScanEx 38. Entries 21, 22 and 23 are the same
"not supported" stub in all three builds, which helps recognise the table.

## Symbols and call sites per game

Found by `patch/locate_arm7.py` (written to `build/<id>/game_syms.h` and
`hooks.json`). Addresses are runtime addresses after autoload.

| | Diamond/Pearl | Platinum | HeartGold/SoulSilver |
| --- | --- | --- | --- |
| WM request table | `0x06019268` | `0x060181AC` | `0x060181B0` |
| NVRAM_ExecuteProcess | `0x038042F0` | `0x038039D8` | `0x03803A30` |
| NVRAM_PageErase | `0x038049F8` | `0x03804274` | `0x038042CC` |
| NVRAM_PageProgram | `0x03804ABC` | `0x03804168` | `0x038041C0` |
| NVRAM_PageWrite | `0x03804BE8` | `0x0380405C` | `0x038040B4` |
| NVRAM_ReadDataBytes | `0x03804E50` | `0x03803E14` | `0x03803E6C` |
| OS_CancelAlarm | `0x037FA650` | `0x037FA664` | `0x037FA5E4` |
| OS_CreateAlarm | `0x037FA900` | `0x037FA444` | `0x037FA3C4` |
| OS_CreateThread | `0x037F9244` | `0x037F90B0` | `0x037F9054` |
| OS_GetTick | `0x037FA364` | `0x037FA2C0` | `0x037FA240` |
| OS_InitMessageQueue | `0x037F99B8` | `0x037F9750` | `0x037F96D0` |
| OS_InitMutex | `0x037F9B68` | `0x037F9914` | `0x037F9894` |
| OS_ReceiveMessage | `0x037F9884` | `0x037F9804` | `0x037F9784` |
| OS_SendMessage | `0x037F9924` | `0x037F9778` | `0x037F96F8` |
| OS_SetAlarm | `0x037FA75C` | `0x037FA580` | `0x037FA500` |
| OS_WakeupThreadDirect | `0x037F8FB4` | `0x037F9410` | `0x037F93B4` |
| WMSP_GetBuffer4Callback2Wm9 | `0x03807534` | `0x03806A0C` | `0x03806914` |
| WMSP_ReturnResult2Wm9 | `0x03807590` | `0x038069C0` | `0x038068C8` |
| NVRAM call site, READ | `0x038043E4` | `0x03803AC8` | `0x03803B20` |
| NVRAM call site, FAST_READ | `0x03804424` | `0x03803B08` | `0x03803B60` |
| NVRAM call site, PAGE_WRITE | `0x0380446C` | `0x03803B50` | `0x03803BA8` |
| NVRAM call site, PAGE_PROGRAM | `0x038044B4` | `0x03803B98` | `0x03803BF0` |
| NVRAM call site, PAGE_ERASE | `0x038044EC` | `0x03803BD0` | `0x03803C28` |

The call sites are `bl` instructions inside `NVRAM_ExecuteProcess`; the
patch redirects them to its own handlers.

## How the locator finds things

Signatures come from the NitroSDK sources, so they hold across SDK builds:

- **Request table**: 46 consecutive words in EXT that all point into EXT,
  with entries 21-23 equal.
- **WM_sp_init**: four `OS_InitMessageQueue` calls with counts 2, 4, 4, 32;
  the same function creates the request thread.
- **OS_SendMessage / OS_ReceiveMessage**: the calls made by `WmspPxiCallback`
  (registered with `PXI_SetFifoRecvCallback(10, ...)`) and by
  `WMSP_RequestThread`.
- **WMSP_GetBuffer4Callback2Wm9 / ReturnResult2Wm9**: the call pair in
  `WMSP_Disable`.
- **OS_GetTick**: the call followed by `orr rN, r0, #1` (tick never zero).
- **Alarm API**: WM's alarm init and cancel-all functions call one OS
  function on two alarm objects back to back (`ldr r0,=A; bl T; ldr r0,=B;
  bl T`). Of the two targets found that way for the same pair of alarms, the
  leaf function is `OS_CreateAlarm` and the other `OS_CancelAlarm`;
  `OS_SetAlarm` is the remaining function called with either alarm pointer.
- **NVRAM**: `NVRAM_ReadDataBytes` is called with `mov r0, #0x36; mov r1, #6`
  (the firmware header read). `NVRAM_ExecuteProcess` has a jump table
  (`sub r0, r0, #32; cmp r0, #N; addls pc, pc, r0, lsl #2`); in cases 3-7 the
  operation is the `bl` preceded by `ldr r0, [rN, #8]` (the request's first
  argument), and each target is confirmed by the SPI flash command byte it
  sends (`03` read, `0B` fast read, `0A` page write, `02` page program,
  `DB` page erase). Case blocks also contain ready checks and error reporting
  calls, which is why the argument load is needed to pick the right `bl`.

## ABI details

- The games are built with Metrowerks CodeWarrior. For
  `OS_SetAlarm(OSAlarm *, OSTick, handler, arg)` the 64-bit tick is passed in
  **r1:r2**, the handler in r3 and the argument on the stack. GCC's AAPCS
  would put the tick in r2:r3. Calling it from GCC needs a prototype with two
  32-bit halves (see `arm7/src/game.h`). Calling it with the AAPCS layout
  arms the alarm with garbage and the OS panics the next time the alarm is
  set while still armed.
- OS tick = 33.513982 MHz / 64.
- WM handlers run on `WMSP_RequestThread`; anything that blocks (SDIO,
  waiting for firmware events) belongs on a separate thread. The patch uses
  its own thread at priority 13 with message queues and alarms from the
  game's OS.

## Structures

`WMStatus`, `WMArm7Buf`, `WMBssDesc` and `WMDcfRecvBuf` field offsets used
by the patch are in `arm7/src/game.h`. They were taken from the NitroSDK
headers and checked against the disassembly of the original handlers; the
same offsets work in all three binaries (the end-to-end tests exercise
scan, connect, DCF send/receive and disconnect in each).
