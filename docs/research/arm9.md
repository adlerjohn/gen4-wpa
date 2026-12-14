# ARM9 pointers (not implemented)

The patch changes only the ARM7 binary. A natural next step is an ARM9
change: when the player opens "Nintendo WFC Settings" in DSi mode, show a
short notice that connections are managed in System Settings. These are the
places to start, checked in the pret decompilations.

## Platinum (`pret/pokeplatinum`)

- The main menu is overlay **97** (`Overlay main_menu` in
  `platinum.us/main.lsf.in`; sources in `src/main_menu/main_menu.c`).
- The menu option is `MAIN_MENU_OPTION_WFC_SETTINGS`; choosing it sets
  `NEXT_APP_WFC_SETTINGS`, fades to white and enqueues
  `gRebootIntoWFCSettingsAppTemplate`: the Wi-Fi utility runs after a soft
  reboot, so a notice has to appear before that.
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

## Diamond/Pearl

Not checked. `pret/pokediamond` has the main menu in the ARM9 overlays as
well.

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
