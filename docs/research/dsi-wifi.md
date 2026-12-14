# Driving the DSi Atheros module from a DS game

The DSi's Wi-Fi module (AR6002-family, reached over SDIO) runs its own
firmware and talks WMI over HTC mailboxes. The DSi system software leaves the
firmware loaded, so a DS game's ARM7 can restart it and use it without
shipping a firmware image, as BlocksDS DSWiFi does. The driver in
`arm7/src/sdio.c`, `ath.c` and `wifi.c` is derived from DSWiFi (MIT) and
reduced to what a WFC station needs.

## Hardware access

| What | Where |
| --- | --- |
| SDIO controller (TMIO) for Wi-Fi | 0x04004A00 (the SD card controller at 0x04004800 is separate; nds-bootstrap uses that one) |
| SCFG_EXT (ARM7) | 0x04004008; bit 31 = SCFG still writable, plus SDIO/GPIO enable bits |
| GPIO_WIFI | 0x04004C04; bit 8 set = DS (NTR) Wi-Fi mode, clear = Atheros |
| I2C BPTWL (power/LED microcontroller) | device 0x4A, register 0x30 |

The driver uses the controller's 32-bit FIFO with the CPU (no NDMA: channels
0 and 1 belong to nds-bootstrap) and keeps 32-bit mode enabled.

## Bring-up sequence

1. If SCFG is writable: enable SDIO and GPIO in SCFG_EXT, and the SDIO clock.
2. Clear GPIO_WIFI bit 8 (Atheros mode), wait about 5 ms.
3. RTC FOUT setup (writes `72 80`, `74 00`) for the module's clock; BPTWL
   register 0x30 = 0x13.
4. SDIO card init, function 1 enable, block size.
5. Read the chip ID through the window registers (0x40EC); reset the target
   (window write 0x4000 = 0x100); BMI: get target ID, set
   `hi_app_host_interest`, adjust SOC registers, BMI_DONE. The resident
   firmware restarts.
6. Wait for host-interest word +0x58 to read 1 (firmware ready). Do not
   require the "firmware loaded" flag beforehand: it is only set after
   BMI_DONE (melonDS models this, and DSWiFi does not check it either).
7. HTC: on HTC_MSG_READY, connect the control and WMI/data services.
8. After WMI_READY_EVENT and WMI_REG_DOMAIN_EVENT, set the host-interest
   flag (write 3), scan parameters and the dbglog config (WMIX 0x2009); the
   firmware ignores most commands before this.

Going back: set GPIO_WIFI bit 8 again so the game's NTR code (local
wireless) works after a WFC session.

## WMI

Commands and events used (numbers as the DSi firmware generation expects):

| Command | Id | | Event | Id |
| --- | --- | --- | --- | --- |
| CONNECT | 0x0001 | | READY | 0x1001 |
| DISCONNECT | 0x0003 | | CONNECT | 0x1002 |
| SYNCHRONIZE | 0x0004 | | DISCONNECT | 0x1003 |
| CREATE_PSTREAM | 0x0005 | | BSS_INFO | 0x1004 |
| START_SCAN | 0x0007 | | CMD_ERROR | 0x1005 |
| SET_SCAN_PARAMS | 0x0008 | | REG_DOMAIN | 0x1006 |
| SET_BSS_FILTER | 0x0009 | | SCAN_COMPLETE | 0x100A |
| SET_PROBED_SSID | 0x000A | | TARGET_ERROR_REPORT | 0x100D |
| SET_DISCONNECT_TIMEOUT | 0x000D | | | |
| GET_CHANNEL_LIST | 0x000E | | | |
| SET_CHANNEL_PARAMS | 0x0011 | | | |
| SET_POWER_MODE | 0x0012 | | | |
| ADD_CIPHER_KEY | 0x0016 | | | |
| SET_KEEPALIVE | 0x003D | | | |
| SET_WSC_STATUS | 0x0041 | | | |
| SET_HEARTBEAT_TIMEOUT | 0x0047 | | | |
| WMIX (extensions) | 0x002E | | | |

Enumerations: network type infrastructure = 1; 802.11 auth open = 1,
shared = 2; auth mode NONE = 1, WPA-PSK = 3, WPA2-PSK = 5; crypto NONE = 1,
WEP = 2, TKIP = 3, AES = 4. (Newer Atheros WMI generations use bit masks for
auth mode; these are the values that work here.)

**CONNECT**: network type, dot11 auth, auth mode, pairwise crypto, its length,
group crypto, its length, SSID length (1 byte each), SSID[32], channel (u16,
MHz), BSSID[6], control flags (u32).

**BSS_INFO**: channel (u16, MHz), frame type, SNR, RSSI (s16), BSSID[6],
IE mask (u32), then the beacon or probe-response body (timestamp,
interval, capability, IEs). RSN (0x30) and WPA (`DD .. 00 50 F2 01`) IEs give
the ciphers.

**CONNECT event**: channel, BSSID, listen interval, beacon interval, network
type, then three lengths (beacon IEs, association request, association
response) and those blobs. The association request blob starts with
capability (2) and listen interval (2), then the IEs, including the RSN or
WPA IE the firmware actually sent. **The supplicant must put exactly that IE
in message 2**: the AP compares it byte for byte with the association request.
Take it from the event rather than building one.

**ADD_CIPHER_KEY** (45 bytes): key index, crypto type, usage (0 pairwise,
1 group, 3 group TX for WEP), key length, RSC[8], key[32], operation (3 =
initialise TSC and RSC). For TKIP the firmware wants TK | TX MIC | RX MIC from
the station's point of view; the 802.11 PTK orders the Michael keys from the
authenticator's (TK | authenticator TX | supplicant TX), so the two 8-byte
halves are swapped (as DSWiFi does).

## Data path

Each HTC packet: endpoint, flags, length (u16), a 16-bit control field, then
the payload. Data frames to the firmware use control field 0x2008 and this
payload:

```
00 00 | dst[6] | src[6] | length (big endian) | AA AA 03 00 00 00 | ethertype | data
```

EAPOL frames (ethertype 0x888E) go out with `00 1C` instead of `00 00` and
control field 0. Received frames arrive on the data endpoint as
`rssi, flags, dst[6], src[6], length (BE), LLC/SNAP, payload`.

Installing keys: after sending message 4, send WMI_SYNCHRONIZE and two
2-byte dummy frames (`00 02`), add the pairwise and group keys, then
WMI_SYNCHRONIZE again. This makes message 4 leave unencrypted before the keys
change (the same sequence as DSWiFi).

## WPA supplicant

`arm7/src/eapol.c` handles WPA (descriptor 254, HMAC-MD5/RC4 for TKIP) and
RSN (descriptor 2, HMAC-SHA1/AES key wrap) 4-way and group key handshakes,
with replay and MIC checks. Host tests (`tests/test_eapol.c`) run it against
a simulated authenticator for five protocol/cipher combinations; the melonDS
access point (`tests/melonds/`) checks the WPA2-PSK/CCMP case end to end.

## WCM behaviour worth knowing

- WCM scans with `WM_StartScanEx` (one channel list per call) and builds its
  own list from the `WMBssDesc` results.
- After a failed connection it calls `WM_Reset` and then `WM_StartConnect`
  again with the same `WMBssDesc`, without scanning. A backend that only
  starts its session on scan will see a connect request for an access point
  it never opened a session for.
- The connection test resolves `conntest.nintendowifi.net` and sends
  `GET / HTTP/1.0`. The test harness answers with `200 OK`, an
  `X-Organization: Nintendo` header and the small "test.html" page, which the
  game accepts (`src/frontend/headless/fakenet.cpp` in the melonDS patches). Failure to
  associate shows error 51300 ("Unable to connect to an access point").
