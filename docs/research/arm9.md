# ARM9 pointers (not implemented)

The patch changes only the ARM7 binary. A natural next step is an ARM9
change: when the player opens "Nintendo WFC Settings" in DSi mode, show a
short notice that connections are managed in System Settings. These are the
places to start, checked in the pret decompilations and, for Diamond/Pearl,
against the dumps as well.

## Platinum (`pret/pokeplatinum`)

- The main menu is overlay **97** (`Overlay main_menu` in
  `platinum.us/main.lsf.in`; sources in `src/main_menu/main_menu.c`).
- The menu option is `MAIN_MENU_OPTION_WFC_SETTINGS`. Choosing it sets
  `NEXT_APP_WFC_SETTINGS`, fades to white and enqueues
  `gRebootIntoWFCSettingsAppTemplate` (`src/wifi_overlays.c`). That
  template's init function loads the `nintendo_wfc` and `wfc_settings`
  overlays and runs the Wi-Fi utility (`WFCSettings_StartApplication`, which
  calls `DWC_StartUtility` and blocks). It then calls `OS_ResetSystem`. The
  reboot comes after the utility, not before it, so a notice has to appear
  before the template runs.
- The menu already has an alert flow for "WFC user information erased"
  (`MAIN_MENU_STATE_CHECK_WFC_USER_INFO`, `ShowWFCUserInfoErasedMsg`, window
  template `sWFCUserInfoErasedMsgWindowTemplate`). A DSi notice can follow
  the same pattern.
- Text: alerts are message bank `TEXT_BANK_MAIN_MENU_ALERTS` = **14** of
  `pl_msg.narc`; option labels are `TEXT_BANK_MAIN_MENU_OPTIONS` = 550
  (`generated/text_banks.txt` lists banks in index order).

## HeartGold/SoulSilver (`pret/pokeheartgold`)

- The main menu is `src/application/main_menu/main_menu.c`; its helpers are
  named `ov74_*` (overlay **74**).
- The option is `APPOPTION_WFC`, label `msg_0442_00012`; it launches
  `gApp_MainMenu_SelectOption_NintendoWFCSetup`.
- Main menu alert texts are in message bank **17** (`msg_0017`); the
  "user information may have been erased" alert uses `msg_0800_00016`.

## Diamond/Pearl (`pret/pokediamond`)

Most of this decompilation is still assembly, so the names below are pret's
address labels (`sub_`/`UNK_` in the static ARM9, `ovNN_` in overlay NN),
which give the Diamond address. pret builds the supported rev 5 dumps
byte-identically: `pokediamond.us.sha1` and `pokepearl.us.sha1` hold the same
SHA-1s as `patch/games.json`. The addresses, code paths, tables and text
below were also checked against both dumps, by disassembling the ARM9 binary
and overlays and decoding the text banks.

- The main menu is overlay **83** (`OVERLAY_83` in `arm9/arm9.lsf`, labelled
  "Load Screen"; code in `arm9/overlays/83/asm/overlay_83.s`). Its template
  is `ov83_0223A360` (init `ov83_0222E48C`, main `ov83_0222E540`, exit
  `ov83_0222E850`). After the title screen (overlay 63), the static ARM9
  runs a save-corruption check (`UNK_020FF3D4`, `arm9/asm/unk_02089960.s`).
  That check's exit function `sub_02089A40` enqueues the menu. Mystery Gift
  and the GBA migration are in overlay 83 too.
- The options come from a 7-entry table at `ov83_0223A854`. Each 16-byte
  entry holds an option ID, a height in tile rows, a label index in bank 494
  and an optional callback that draws the option or hides it. The IDs are:
  1 Continue, 2 New Game, 3 Mystery Gift, 4 Pokémon Ranger, 5 Migrate from
  a GBA game, 6 Connect to Wii and 7 **Nintendo WFC Settings**. Option 7 has
  label 11 and callback `ov83_0222E098`, and it is always shown. The chosen
  ID is stored at offset 0x58 of the menu's work data.
- Choosing an option starts a palette fade (`ov83_0223886C`). For WFC
  Settings the fade goes to black: only B and Connect to Wii set the
  fade-to-white flag (`ov83_02238860`), whereas Platinum fades to white
  here. The exit function then calls `ov83_0222E7AC`, which switches on the
  ID. For 7 it stops sound (`sub_0200541C`, Platinum's
  `Sound_StopWaveOutAndSequences`) and calls
  `RegisterMainOverlay(SDK_OVERLAY_INVALID_ID, &UNK_020FD6D4)`.
- `UNK_020FD6D4` (`arm9/asm/unk_02088858.s`) is the counterpart of
  Platinum's `gRebootIntoWFCSettingsAppTemplate`, with the same sequence.
  Its init function `sub_020888DC` creates heap 0x31 (0x41000 bytes) and
  calls `sub_02088898`. That function loads overlays 4 and 13 and runs the
  Wi-Fi utility. It then unloads both overlays and calls `OS_ResetSystem(0)`,
  which starts the game again at the title screen. The utility entry is
  `ov13_02211E60`. It allocates a 0x40000-byte work buffer
  (`DWC_UTILITY_WORK_SIZE`) and calls `ov13_02223494(work, 1, 0)`, which is
  `DWC_StartUtility(work, DWC_LANGUAGE_ENGLISH, DWC_UTILITY_TOP_MENU_COMMON)`.
  Unlike Platinum, it does not call `DWC_SetAuthServer` first. pret's
  assembly spells this call `ov07_02211E60` because overlays 7, 8 and 13 all
  load at 0x02211E60. The code that runs is overlay 13's
  (`arm9/overlays/13/asm/overlay_13_init.s`).
- The menu has no alert flow. The "WFC user information erased" alert runs
  at boot instead, before the title screen. `NitroMain`
  (`arm9/src/main.c`) calls `sub_020337E8(3)` at 0x02000CC4 on every start
  (`arm9/src/unk_020337E8.c`, a wrapper around `DWC_Init`). If the result is
  3 (`DWC_INIT_RESULT_DESTROY_OTHER_SETTING`), it calls
  `ShowWFCUserInfoWarning` at 0x02034188
  (`arm9/src/wfc_user_info_warning.c`).
- `DWC_Init` reads all of DWC's connection-setting pages through the ARM7
  NVRAM service. If their CRCs are bad it may also rewrite them. In DSi mode,
  this boot check therefore already goes through `apcfg.c`'s virtual pages.
- `ShowWFCUserInfoWarning` is a blocking full-screen message box that needs
  no overlay. It sets up its own background, window and font, prints one
  message and waits for A. A DSi notice could reuse it with a different
  message, for example from `sub_020888DC` before the utility starts. This
  has not been tried.
- Text: bank numbers are member indices of `msgdata/msg.narc`
  (`NARC_MSGDATA_MSG` = 26 in `include/filesystem.h`; sources in
  `files/msgdata/msg/narc_NNNN.gmm`). The main menu labels are bank
  **494**, where 11 is "NINTENDO WFC SETTINGS". The boot alert uses bank
  **613** (Wi-Fi Connection messages), entry 15. There is no separate bank
  of main menu alerts, as there is in Platinum.
- Pearl: every address above is the same as in Diamond. The code and tables
  above are byte-identical, and the two text entries decode the same.
  - The overlay table matches for all 87 overlays (load address, size,
    BSS), and so do the static ARM9 size and BSS end (0x021D74E0).
  - Pearl's static `.data` is laid out slightly differently: most of it
    sits 8 bytes higher, consistent with the longer
    `personal_pearl/personal.narc` path in `filesystem.c`. Pointer literals
    into `.data` therefore differ between the games, but none of the code
    or tables cited here do.
  - Overlay 83 differs only in a few version-specific constants and in two
    calls into the secure area, whose contents differ per game.

## Practical notes

- Detecting DSi mode on the ARM9: SCFG_EXT9 (0x04004008) reads non-zero when
  nds-bootstrap leaves SCFG unlocked; in DS mode it reads 0.
- New text could be added to the message bank (which changes a NARC file's
  size, so the ROM's file table has to be rebuilt), or the string could be
  built in code with the game's character encoding to avoid touching the
  file system.
- Extra code needs room the overlay loader will load: extending the overlay
  (its size in the overlay table) is the usual approach. Do not count on
  ARM9 access to main RAM above 4 MB: the games' own MPU setup does not map
  it (see [dsi-mode-environment.md](dsi-mode-environment.md)).
