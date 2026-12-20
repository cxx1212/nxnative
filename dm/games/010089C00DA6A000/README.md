# ONE PIECE: Pirate Warriors 4 (`010089C00DA6A000`)

Base game plus update 1.8.7 (`v1179648`) and 25 DLC, SDK 8.3.2. Koei Tecmo's KTGL on NVN. Modules `main`, `subsdk0` (NintendoSDK_movie) and `sdk`; `sdk` and `subsdk0` are the same builds Persona 5 Strikers ships. Two DLC (12 and 37) carry music data; the other 23 are license stubs.

## Status

Bring-up in progress: profile and cheat stubs written from the 1.8.7 files, first iPhone build not yet tested on a device. The upstream prewarm seed (`pso_manifest.tsv.gz`, 1.8.7 captures) is in this folder.

## Memory and rendering

- The NPDM declares no system resource. The three modules take 60.1 MB, under the 64 MB the host reports by default, so the profile sets no `mem_used`.
- The RomFS is KTGL RDB archives under `File/CMN/AssetRelease/Retail`: eight `.rdb` indexes, `.rdb.bin*` data (the update splits it into numbered parts), `data/*.file` entries and webm movies. The merged 1.8.7 RomFS is 208 files, 15.08 GB. The shaders are GLSLC outputs in the KTGL G2S containers (56,362 outputs in 11,564 containers across the merged RomFS), read by the existing [RDB reader](../../../docs/reference/shaders.md#g2s-containers-in-ktgl-rdb-archives).
- `tex_flush_upload on` follows Age of Calamity: KTGL copies webm movie frames into CPU-visible textures and publishes them with `nvnMemoryPoolFlushMappedRange`, so without the upload the movies stay black. `vconv_range on` likewise: KTGL binds whole mesh pools. `depth_mode zero` follows Persona 5 Strikers (same SDK and engine generation: NVN near = 0 at device setup).

## Frame rate

The Switch version steps its game a fixed amount per update at 30 fps in battle: a KIDS task waits out 1/30 s, and the battle scenes select the 30 Hz entry of the game's own frame-rate mode table (`main+0x165acd0`: mode 0 = 60 Hz, step 1/60, present interval 1, counter step 1; mode 1 = 30 Hz, step 1/30, interval 2, counter step 2). Persona 5 Strikers (same engine, same SDK) showed that changing only the host present policy or the KTGL interval leaves such an update task at 30 Hz, and its profile selects the game's own 60 Hz settings instead. This build's `FRAME_STEP` ([patches.py](patches.py)) does the same, gated on the launcher's frame-rate target (`fps_target 60`, `fps_hold off`: the updates do not wait for the presents): at 60 the battle scenes keep mode 0 — so the present interval, counter step, dt clamp and frame-unit counters all take their 60 Hz values from the table — and the KIDS task's wait divisor and clock step are pinned to 60 and a fixed 1/60 (Age of Calamity's fixed-step model; the scene step field the task would otherwise read has no traced writer and is bypassed). At 30 the stubs run the game's own instructions, so the original 30 Hz timing is kept whole: the launcher's 帧率 choice switches between the two at launch, no rebuild. What static analysis could not settle, for the first device test: the FrameParam rate convention (fps−1, from the task's `csinc`; a 1.7% fast game would mean fps itself, one word), and whether event/cutscene counters follow the counter step (no 30 fps hard-coded counter was found; a double-speed cutscene would need Age of Calamity's halving stub).

## Cheats

The launcher's fourteen switches (`DM_CHEAT_SLOT1..14`, all default off) run the published 1.8.7 cheat file's cave bodies as build-time stubs ([patches.py](patches.py)): one-hit kill, HP does not decrease, stamina full, special gauge full, one-hit break, enemy dizziness does not recover, partner points max, all coins after a fight, combo count max, combo without interruption, kills max, money does not decrease, task time under 7 s, infinite countdown. The cheat file's build ID `D50E5061674139A1` is this main's build ID. Two source defects are repaired in the stubs and noted there: the all-coins cave writes all five words to one address (a no-op as published), and the one-hit-break cave clobbers x20, which its hook's function still uses.

## Running

Point [`scripts/build_ipa_from_nsp.py`](../../../scripts/build_ipa_from_nsp.py) at the NSP folder (base, 1.8.7 update, DLC) with the local keys file and `--title-id 010089C00DA6A000` if it holds more than one title. The default output is `OnePiecePirateWarriors4.ipa`, with the RomFS delivered separately (`--romfs separate`).

## Open

- First iPhone test: boot, title, first battle, movies, DLC notices, save/load.
- The 60 Hz selection above at 60 first (game speed against the wall clock, frame intervals, cutscene length, the timer cheats), then at 30 for the original timing.
- Battle performance with full crowds (the musou risk): Age of Calamity's iPhone battles measured GPU p50 14–16 ms with thermal drops.
