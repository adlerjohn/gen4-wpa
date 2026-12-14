# melonDS test harness (GPL-3.0-or-later)

Everything in this directory is licensed under the **GNU General Public
License, version 3 or (at your option) any later version**, the same license as
melonDS. The full text is in [COPYING](COPYING). This differs from the rest of
the repository (Apache-2.0).

It contains modifications to [melonDS](https://github.com/melonDS-emu/melonDS),
used only to test the gen4-wpa patch locally. Nothing here is submitted
upstream.

## Contents

| Path | What |
| --- | --- |
| `upstream.txt` | melonDS repository and the commit the patches apply to |
| `patches/` | `git format-patch` series against that commit |
| `setup.sh` | clones melonDS at the pinned commit and applies the patches |

## Planned modifications

- **WPA2-PSK access point emulation** in the DSi Atheros model
  (`src/DSi_NWifi.cpp`). The emulator accepts WPA/WPA2 connect parameters and
  cipher key installs, and acts as the authenticator of the EAPOL 4-way and
  group key handshakes. Data frames are bridged in the clear after the port is
  authorized.
- **Headless frontend** for scripted runs: boot, inject input, dump memory and
  logs, and check that the game reaches Nintendo WFC.
- An option to direct-boot a DS game in DSi mode, with SCFG unlocked and 16 MB
  RAM as nds-bootstrap sets up, for quick iteration. The realistic path runs
  nds-bootstrap itself inside the emulator.

Copyright for the original melonDS code remains with the melonDS team.
