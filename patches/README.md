# BPS patches

Apply the patch that matches your own, legally dumped ROM (untrimmed `.nds`)
with any BPS patcher, for example [Flips](https://github.com/Alcaro/Flips) or
Rom Patcher JS. Patchers check the source checksum, so a wrong dump is
refused.

| Game | Patch | Clean ROM SHA-1 | Patched ROM SHA-1 |
| --- | --- | --- | --- |
| Pokemon Platinum (USA) | `CPUE_rev0.bps` | `ce81046eda7d232513069519cb2085349896dec7` | `36728b74756ca2ed9a1c81f9f031e67f52b9aa65` |
| Pokemon Platinum (USA) (Rev 1) | `CPUE_rev1.bps` | `0862ec35b24de5c7e2dcb88c9eea0873110d755c` | `670764f05a4eca4b03fa904852490c63958bccad` |
| Pokemon HeartGold (USA) | `IPKE.bps` | `4fcded0e2713dc03929845de631d0932ea2b5a37` | `79856d1ddd5dacd83a94ed25b7da754babdbac76` |
| Pokemon SoulSilver (USA) | `IPGE.bps` | `f8dc38ea20c17541a43b58c5e6d18c1732c7e582` | `4e766af9d03a80b7d7202eb1ea326958e15cbd6b` |
| Pokemon Diamond (USA) (Rev 5) | `ADAE.bps` | `a46233d8b79a69ea87aa295a0efad5237d02841e` | `ca610da12fc9cee450d951adaeda43fc9ed043ff` |
| Pokemon Pearl (USA) (Rev 5) | `APAE.bps` | `99083bf15ec7c6b81b4ba241ee10abd9e80999ac` | `6e1e7dc900dd3574c022e326ec9963e9780e62aa` |

These are delta patches: game content is expressed as copies from your ROM,
and the bytes they carry are the gen4-wpa ARM7 code and header fields.
`patch/check_bps.py PATCH ROM` re-checks that and the checksums.

To rebuild them from source (needs `arm-none-eabi-gcc` and Flips):

```sh
python3 patch/build.py game.nds --bps-out patches/<id>.bps
```

See the main [README](../README.md) for how to run the patched game.
