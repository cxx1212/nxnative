# ONE PIECE: Pirate Warriors 4 (`010089C00DA6A000`)

Base game plus update 1.8.7 (`v1179648`) and 25 DLC, SDK 8.3.2. Koei Tecmo's KTGL on NVN. Modules `main`, `subsdk0` (NintendoSDK_movie) and `sdk`; `sdk` and `subsdk0` are the same builds Persona 5 Strikers ships. Two DLC (12 and 37) carry music data; the other 23 are license stubs.

## Status

Playable on an iPhone 15 Pro (device-tested 2026-12-21): boots, battles play, saves persist. The thousand-enemy battles' frame rate is the open work (Frame rate below). The upstream prewarm seed (`pso_manifest.tsv.gz`, 1.8.7 captures) is in this folder.

## Memory and rendering

- The NPDM declares no system resource. The three modules take 60.1 MB, under the 64 MB the host reports by default, so the profile sets no `mem_used`.
- The RomFS is KTGL RDB archives under `File/CMN/AssetRelease/Retail`: eight `.rdb` indexes, `.rdb.bin*` data (the update splits it into numbered parts), `data/*.file` entries and webm movies. The merged 1.8.7 RomFS is 208 files, 15.08 GB. The shaders are GLSLC outputs in the KTGL G2S containers (56,362 outputs in 11,564 containers across the merged RomFS), read by the existing [RDB reader](../../../docs/reference/shaders.md#g2s-containers-in-ktgl-rdb-archives).
- `tex_flush_upload on` follows Age of Calamity: KTGL copies webm movie frames into CPU-visible textures and publishes them with `nvnMemoryPoolFlushMappedRange`, so without the upload the movies stay black. `vconv_range on` likewise: KTGL binds whole mesh pools. `depth_mode zero` follows Persona 5 Strikers (same SDK and engine generation: NVN near = 0 at device setup).

## Frame rate

The Switch version steps its game a fixed amount per update at 30 fps in battle: a KIDS task waits out 1/30 s, and the battle scenes select the 30 Hz entry of the game's own frame-rate mode table (`main+0x165acd0`: mode 0 = 60 Hz, step 1/60, present interval 1, counter step 1; mode 1 = 30 Hz, step 1/30, interval 2, counter step 2). Persona 5 Strikers (same engine, same SDK) showed that changing only the host present policy or the KTGL interval leaves such an update task at 30 Hz, and its profile selects the game's own 60 Hz settings instead. This build's `FRAME_STEP` ([patches.py](patches.py)) does the same, gated on the launcher's frame-rate target (`fps_target 60`, `fps_hold on`: the updates do not wait for the presents, so holding late frames only paces the screen): at 60 the battle scenes keep mode 0 — so the present interval, counter step, dt clamp and frame-unit counters all take their 60 Hz values from the table — and the KIDS task's wait divisor and clock step are pinned to 60 and a fixed 1/60 (Age of Calamity's fixed-step model; the scene step field the task would otherwise read has no traced writer and is bypassed). At 30 the stubs run the game's own instructions, so the original 30 Hz timing is kept whole: the launcher's 帧率 choice switches between the two at launch, no rebuild.

Measured on an iPhone 15 Pro (2026-12-21): light scenes hold 60 fps; the thousand-enemy battles are bound by geometry, submit and attachment traffic rather than pixels alone (at render scale 1.0, GPU p50 16.5 ms with spikes to 78 ms and submit p95 16 ms; 0.75 barely moved the GPU, 0.50 brought the battle GPU p50 to about 10.5 ms), and effect bursts spike the GPU to 35–69 ms at p95 (single frames past 100 ms) against a 10–16 ms median. No fixed scale both holds 60 through a burst and keeps quiet scenes sharp, so the profile defaults to the [host dynamic resolution](../../../docs/reference/frame-rate.md#host-dynamic-resolution-a-render-scale-held-to-a-gpu-budget) (`dyn_scale high`, `render_scale 0.75` as its ceiling): the scale steps to the 0.40 floor through bursts — to 0.27 with the game's own 0.68 tier, which the host sets through the state page while the floor still misses the budget — and returns to 0.75 in quiet frames. KTGL sizes its 3D views from a 1600x900 base times its own scale (the producer at `main+0x24a4e0`: 1.0, or 0.8 / 0.68 by a mode getter and perf flags that stay at 1.0 on the iPhone), applied by the setter at `main+0x49bd40` from the scene state machine (`main+0x217e20`); the render-scale stub multiplies the setter's scale by the host factor, an apply stub at the scene update re-runs the game's own size sequence when the factor changes, and a tier stub lets the host override the producer's tier. The profile also sets `mip_min_lod 0.5` (the bursts' overdraw reads texture bandwidth the clamp cuts).

## Cheats

The launcher's fourteen switches (`DM_CHEAT_SLOT1..14`, all default off) run the published 1.8.7 cheat file's cave bodies as build-time stubs ([patches.py](patches.py)): one-hit kill, HP does not decrease, stamina full, special gauge full, one-hit break, enemy dizziness does not recover, partner points max, all coins after a fight, combo count max, combo without interruption, kills max, money does not decrease, task time under 7 s, infinite countdown. The cheat file's build ID `D50E5061674139A1` is this main's build ID. Two source defects are repaired in the stubs and noted there: the all-coins cave writes all five words to one address (a no-op as published), and the one-hit-break cave clobbers x20, which its hook's function still uses.

## Running

Point [`scripts/build_ipa_from_nsp.py`](../../../scripts/build_ipa_from_nsp.py) at the NSP folder (base, 1.8.7 update, DLC) with the local keys file and `--title-id 010089C00DA6A000` if it holds more than one title. The default output is `OnePiecePirateWarriors4.ipa`, with the RomFS delivered separately (`--romfs separate`).

## Open

- The host dynamic resolution's device test: a thousand-enemy battle at 60 fps (scale trajectory in the log's `host dynamic resolution` lines, frame p95 against the fixed 0.60 build, picture softness through bursts).
- The 60 Hz selection's long tail: cutscene speed against the wall clock (the fps−1 convention), event counters, the timer cheats.
- The submit path's share of the battle frame (about 5 ms after the upstream merge): the next lever if the dynamic scale's floor still drops frames.
