# CPU3D Hybrid v2.3 — Digital puppeteer

December 31, 2026. Human-approved selection: B as main acting layer, C when needed. This release adds optional procedural acting guidance and reusable mathematical helpers, not a new renderer or full behavior engine. Static jobs do not incur acting work.

## Stable rule

Story → director's beats → cue table and named physical contacts → rehearsal → motion → independent camera and inspection. B: gaze/attention before reach, chest-local breathing, purposeful stillness, local passive limbs. C: B plus selected effort/weight beats, bounded posture, restrained passive swing and timing within existing action intervals. Use only as motivated, then return to B. Retain hard constraints, exact dependency reuse and the prior modeling foundation. See [guide](../references/digital-puppeteer.md).

## Comparison: Keep the Light

Stylized two-person lighthouse scene, 276 frames, 24 fps, 1280×720, 11.5 seconds; same geometry, cameras, route, ownership, contacts and foot targets. B/C lead with focus and begin reach later; C varies timing within fixed prop segments. All variants use the released v2.2 cache.

| Metric | A original | B focus/breath | C expressive |
|---|---:|---:|---:|
| Mean pose worker CPU-s (276 frames) | 8.518 | 8.976 | 10.354 |
| Limb solves | 617 | 613 | 808 |
| Mean pose+raster worker CPU-s (48 frames) | 79.584 | 82.284 | 71.793 |
| Pickup target angular error (degrees) | 38.6 | 6.9 | 3.9 |
| Handoff target angular error (degrees) | 44.3 | 13.5 | 10.8 |
| Placement target angular error (degrees) | 43.0 | 9.0 | 4.7 |

Three rotated paired measured trials, 8 CPU workers, one warmup excluded. B adds 5.4% pose CPU, C adds 21.6% vs A. Variable raster-inclusive timing does not establish causal speedup. Head forward direction proxy, not eye tracking/perception. All 551 half-frame samples/variant: no sampled collision/clamp/floor hits or planted drift; max grip residual near floating point zero. Owner and foot target mismatches zero. All 64,032 cache-on/off mesh arrays per variant identical, seven paired raw raster samples per variant exact. C's physical weight is an authored visual effect, not computed dynamics; movements and hands remain stylized. No swept or full mesh/self collision claim.

## Prior story/cue rehearsal research

The emergency family departure fixture (254 frames, 8 workers) compared adaptive cache off/on: pose CPU 42.100→22.143 worker-s, IK 4064→1571, pose+raster 84.115→78.208 worker-s. Contact-supported carrying, 507 sampled half-frames and exact frame arrays/8 representative pixels. Keep the Light before puppetry (276 frames) saved 48.1% pose CPU and 72.1% limb solves with the cache; render-inclusive timing 2.8% slower. Its authored JSON cue plan and data-only renamed/slowed variant demonstrate a useful pattern, not a general story parser. Preserve explicit cues as editable plans rather than introduce a competing engine.

## Reproduce

[Research source and raw measures](../research/digital_puppeteer_v2_3/README.md). The release preserves all prior stable scripts and supplies `motion_puppeteer.py` plus deterministic `smoke_puppeteer.py`. Motion, adaptive and scene-assembly smoke checks pass. The production helper substituted into B and C reproduced all 552 integer-frame poses with 128,064 identical mesh arrays across eight workers. The original fixture remains research; no automatic cue compilation, balance, muscle, facial acting or full EMOTE implementation. For next research, try selective C on a different choreography and assess visual gains against a B-only baseline.
