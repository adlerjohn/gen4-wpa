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
| `run_wfc_tests.sh` | end-to-end connection tests (see below) |
| `make_test_firmware.py` | derives a firmware image holding only the test network |
| `contact.py` | stitches screenshots into a contact sheet |
| `scripts/` | intro/menu input scripts, ROM identification and the log checker |

## The patches

1. **NTR game in DSi mode** (`MELONDS_NTR_DSI_MODE`, or `--ntr-dsi` in the
   headless runner): direct boot with SCFG unlocked and 16 MB of linear main
   RAM, as nds-bootstrap sets up for DS games in DSi mode.
2. **Headless runner** (`BUILD_HEADLESS`): `melonds-headless` runs a
   frame-stamped script (input, pixel conditions, screenshots, savestates,
   memory peek/poke, OS thread lists) and serves a fake network (ARP, DHCP,
   DNS, ICMP, HTTP) so the Nintendo WFC connection test completes offline.
3. **Debug traces**: `MELONDS_TRACE_PXI=<tag>` and `MELONDS_TRACE_AUXSPI=1`.
4. **WPA2-PSK access point** (`MELONDS_AP_WPA2=<passphrase>`): melonAP
   advertises WPA2-PSK/CCMP and the emulated Atheros firmware acts as the
   4-way handshake authenticator. It checks the message 2/4 MICs, that
   message 2 carries the RSN IE of the association request, and that the keys
   the guest installs with `WMI_ADD_CIPHER_KEY` are the derived TK and the
   GTK it sent; data is dropped until both are installed. Frames are not
   encrypted on the emulated air, so this checks key management, not CCMP.
   It also logs which radio (DSi Atheros or NTR) carried the first data frame.

## Running the tests

```sh
./setup.sh                                   # melonDS-src/ with the patches
cmake -S melonDS-src -B melonDS-src/build -DBUILD_QT_SDL=OFF -DBUILD_HEADLESS=ON \
      -DENABLE_OGLRENDERER=OFF -DENABLE_GDBSTUB=OFF -DENABLE_JIT=OFF \
      -DCMAKE_BUILD_TYPE=Release
cmake --build melonDS-src/build -j
./run_wfc_tests.sh game.nds bios9i.bin bios7i.bin dsi_firmware.bin
```

Inputs are your own dumps: a clean ROM of a supported game (Diamond, Pearl,
Platinum rev 0/1, HeartGold or SoulSilver, USA; `patch/games.json`) and the
DSi ARM9i/ARM7i BIOS and firmware. The patched ROM, the save and the derived
firmware images are created in a temporary directory that is removed when the
script exits. `make_test_firmware.py` rewrites all six Wi-Fi slots, so your
own network names and passwords are never used.

The runner plays the new-game intro (DS mode, clean ROM) to get a save
(`scripts/intro.py`: reactive rules per game; for HeartGold/SoulSilver it also
walks downstairs, since the menu only unlocks after Mom's scene), then runs
Nintendo WFC Settings, Connection 1, Test Connection in DSi mode
(`scripts/wfc_test_dppt.txt`, `scripts/wfc_test_hg.txt`):

| Case | Access point | Expected |
| --- | --- | --- |
| `open` | open | success over the DSi Atheros path |
| `wpa2` | WPA2-PSK, PMK stored | handshake and keys verified, success |
| `wpa2_nopmk` | WPA2-PSK, passphrase only | the payload derives the PMK, success |
| `badpsk` | WPA2-PSK, other passphrase | MIC failure, error 51300, no data on either radio |
| `ds_slot_dsi` | open, in DS connection 1 (no DSi connections) | success over the DSi Atheros path |
| `ds_mode` | open, in DS connection 1, game in DS mode | success over the original NTR wireless code |

All six supported dumps pass all cases.

Known limitation: a save created through a chain of savestate loads could not
be written in this DSi-mode setup (the ARM7 card thread stalled), so the
runner always plays the intro in one continuous run.

Copyright for the original melonDS code remains with the melonDS team.
