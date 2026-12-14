#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# End-to-end test of the gen4-wpa patch in the modified melonDS:
#
#   run_wfc_tests.sh ROM BIOS9I BIOS7I DSI_FIRMWARE
#
# ROM is a clean, legally dumped Pokemon Platinum (USA) image. The patched ROM,
# the save and the derived firmware images live in a temporary directory that
# is deleted on exit; nothing derived from the inputs is kept.
#
# Steps: build the patched ROM; play the new-game intro on the clean ROM in DS
# mode and save; derive test firmware (only the test network "melonAP");
# then run Nintendo WFC Settings -> Connection 1 -> Test Connection in DSi
# mode against an open AP, a WPA2-PSK AP (with and without a stored PMK) and a
# WPA2-PSK AP whose passphrase differs.
#
# Environment: MELONDS_HEADLESS (default: ./melonDS-src/build/melonds-headless),
# FLIPS (BPS tool used by patch/build.py), KEEP_TMP=1 to keep the work dir.
set -euo pipefail

if [ $# -ne 4 ]; then
    sed -n '4,6p' "$0" >&2
    exit 2
fi
rom=$(realpath "$1"); bios9=$(realpath "$2"); bios7=$(realpath "$3"); fw=$(realpath "$4")
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
emu=$(realpath "${MELONDS_HEADLESS:-$here/melonDS-src/build/melonds-headless}")
pass=gen4-wpa-test-passphrase

work=$(mktemp -d)
cleanup() {
    if [ "${KEEP_TMP:-0}" = 1 ]; then echo "work dir kept: $work"; else rm -rf "$work"; fi
}
trap cleanup EXIT

run() { # run DIR ROM FIRMWARE SCRIPT FRAMES [extra args]
    local dir=$1 r=$2 f=$3 s=$4 n=$5
    shift 5
    mkdir -p "$work/$dir"
    (cd "$work/$dir" && "$emu" --rom "$r" --bios9i "$bios9" --bios7i "$bios7" \
        --firmware "$f" --script "$s" --frames "$n" --shots . "$@" > run.log 2>&1)
}

echo "== building patched ROM"
python3 -I "$repo/patch/build.py" "$rom" --build-dir "$work/build" \
    --rom-out "$work/patched.nds" > "$work/build.log"
tail -1 "$work/build.log"

echo "== deriving test firmware"
python3 -I "$here/make_test_firmware.py" "$fw" "$work/fw_open.bin" --ssid melonAP
python3 -I "$here/make_test_firmware.py" "$fw" "$work/fw_wpa2.bin" --ssid melonAP --wpa2 "$pass"
python3 -I "$here/make_test_firmware.py" "$fw" "$work/fw_wpa2_nopmk.bin" --ssid melonAP \
    --wpa2 "$pass" --no-pmk

echo "== creating a save (new-game intro, DS mode, clean ROM; takes a few minutes)"
python3 -I "$here/scripts/pt_intro.py" 13500 100000 14000 > "$work/intro.txt"
run intro "$rom" "$work/fw_open.bin" "$work/intro.txt" 16500 --save "$work/save.sav"
python3 -I - "$work/save.sav" <<'EOF'
import sys
d = open(sys.argv[1], 'rb').read()
if sum(1 for b in d if b != 0xFF) < 1000:
    sys.exit('save was not written')
EOF

status=0
case_run() { # case_run NAME CHECK FIRMWARE [AP passphrase]
    local name=$1 check=$2 f=$3 appass=${4:-}
    mkdir -p "$work/$name"
    cp "$work/save.sav" "$work/$name/save.sav"
    if [ -n "$appass" ]; then export MELONDS_AP_WPA2="$appass"; else unset MELONDS_AP_WPA2; fi
    run "$name" "$work/patched.nds" "$f" "$here/scripts/wfc_test_pt.txt" 9100 \
        --ntr-dsi --save "$work/$name/save.sav" || true
    python3 -I "$here/scripts/check_run.py" "$check" "$work/$name/run.log" "$name"
}

echo "== connection tests (DSi mode)"
case_run open open "$work/fw_open.bin" &
case_run wpa2 wpa2 "$work/fw_wpa2.bin" "$pass" &
case_run wpa2_nopmk wpa2 "$work/fw_wpa2_nopmk.bin" "$pass" &
case_run badpsk badpsk "$work/fw_wpa2.bin" "not-the-$pass" &
for j in $(jobs -p); do wait "$j" || status=1; done
unset MELONDS_AP_WPA2

exit $status
