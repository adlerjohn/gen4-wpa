# BPS patches

Apply the patch that matches your own, legally dumped ROM (untrimmed `.nds`)
with any BPS patcher, for example [Flips](https://github.com/Alcaro/Flips) or
Rom Patcher JS. Patchers check the source checksum, so a wrong dump is
refused.

| Game | Patch | Clean ROM SHA-1 | Patched ROM SHA-1 |
| --- | --- | --- | --- |
| Pokemon Platinum (USA) | `CPUE_rev0.bps` | `ce81046eda7d232513069519cb2085349896dec7` | `e7d6cc8628e7e59aa75ed6c1f159b5e260f70821` |
| Pokemon Platinum (USA) (Rev 1) | `CPUE_rev1.bps` | `0862ec35b24de5c7e2dcb88c9eea0873110d755c` | `065fc0b2328dd108d235a10bef46454612fa20aa` |
| Pokemon HeartGold (USA) | `IPKE.bps` | `4fcded0e2713dc03929845de631d0932ea2b5a37` | `5869ce935c5f76a5fcd709bde29b1f6f7b6769b5` |
| Pokemon SoulSilver (USA) | `IPGE.bps` | `f8dc38ea20c17541a43b58c5e6d18c1732c7e582` | `a027c9680d1e0462d2a78a751088947e5309d5f9` |
| Pokemon Diamond (USA) (Rev 5) | `ADAE.bps` | `a46233d8b79a69ea87aa295a0efad5237d02841e` | `a80d57f8f9e256bb3f7ec7def53cc1851223b9c0` |
| Pokemon Pearl (USA) (Rev 5) | `APAE.bps` | `99083bf15ec7c6b81b4ba241ee10abd9e80999ac` | `936c9aace85bccaa6d3f1dd772491fb73fd2aecf` |

These are delta patches: game content is expressed as copies from your ROM,
and the bytes they carry are the gen4-wpa ARM7 code and header fields.
`patch/check_bps.py PATCH ROM` re-checks that and the checksums.

To rebuild them from source (needs `arm-none-eabi-gcc` and Flips):

```sh
python3 patch/build.py game.nds --bps-out patches/<id>.bps
```

See the main [README](../README.md) for how to run the patched game.
