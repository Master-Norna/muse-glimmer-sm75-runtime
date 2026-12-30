# Split KV precision and native shared disk: measured controls (2026-12-21)

## Split KV precision (17:28–17:37 CST)
Pinned b13499 + public PR #35154 build f045d4f, exact verified artifact (SHA e76935d669d82eb8a00a33ddea92a50740f04751bd44ed104b5ae30d463b8f49), same Q41 CUDA lib in all arms. GPUs 2/3, same weights, 512K slot, no draft or vision, 99,754 cold prompt, 99,743 cached early/late replays, 99,740 cached fixed-length code generation. No production changes.

| global/SWA | GPU2+3 allocated MiB total | cold wall s | 256 generation wall s | decode tok/s | exact key answers |
|---|---:|---:|---:|---:|---:|
| F16/F16 | 25988 | 95.208 | 10.640 | 25.681 | 3/3 |
| Q8_0/F16 | 23704 | 96.916 | 14.443 | 18.650 | 3/3 |
| Q4_1/F16 | 22248 | 96.575 | 13.341 | 20.269 | 3/3 |
| Q4_1/Q4_1 | 22184 | 97.618 | 13.543 | 19.750 | 3/3 |

Allocation from nvidia-smi after readiness; not a pure KV tensor size. Global Q4_1/F16 saved 3740 MiB (~3.65 GiB) vs F16, with 21.1% lower decode rate. Full-Q41 saves only another 64 MiB; different cold reasoning hash and 71 vs 62 output count. F16 / Q8 / mixed Q41 match all three key reason+answer hashes. All four code generations hit 256-token limit with different output / reasoning hashes; no general quality or numerical equivalence claim. One pass, synthetic, no randomization. Long capacity or portability benefit may outweigh loss at very long contexts, but not an automatic speed improvement. No per-layer allocation journal at default verbosity; no claim based on unavailable logs.

## Native shared disk V2 (17:37–17:44 CST)
Public native cache baseline, independent one-GPU processes both resident, same official main / all-Q41 cached states, one shared 4 GiB private synthetic directory, RAM 512 MiB each. V1 explicitly rejected 398.630 MiB entry at 128 MiB cap; v2 initial cold target fits admission, disjoint ~64K filler and short trigger force eviction. The exact matching file from source journal was read on target with no HTTP slot restore or model restart. Both arms finished, 9/9 exact stop.

| phase | prompt | cache hit | wall s |
|---|---:|---:|---:|
| source cold | 75168 | 0 | 120.874 |
| source hot BETA | 75168 | 75158 | 3.071 |
| source unrelated filler | 64163 | 145 | 102.456 |
| source eviction trigger | 166 | 145 | 2.171 |
| target automatic GAMMA | 75168 | 75157 | 4.346 |
| target live DELTA | 75168 | 75158 | 3.185 |
| target filler | 64163 | 145 | 117.168 |
| target eviction trigger | 166 | 145 | 2.332 |
| source reload EPSILON | 75168 | 75157 | 3.761 |

File size 392,710,328 B, metrics source disk save 0.530s, target disk read 0.484s; later target save 0.648s and source read 0.465s. Source reload read original source file (confirmed journal), not necessarily new target file, so no reverse state update claim. Snapshot save plus target request ~4.876s vs 120.874 cold, excludes filler / scheduling and initial prefill; deliberately forcing unrelated cold filler is expensive, not a useful migration mechanism by itself. Native disk sharing is pre-existing, not novelty. The shutdown flushed more cache states after final metrics snapshot, do not conflate. All runs on spare devices only.

## Next controlled live fork
Two independent single-GPU instances resident simultaneously, same all-Q41, 512K, private explicit slot save/restore. 106K common synthetic seed, one snapshot used to restore both sides; serial one slot versus parallel two physical GPUs, long validated JSON repetition branch + short key branch arriving 0.8s later. Two repetitions opposite order; record exact/finish/tokens, cache count, makespan, short completion latency, source and extra target restore, initial save. This is synthetic concurrency and snapshot amortization, not a general task quality benchmark. No forced filler or restart.

An equal-device-budget control is queued after the live fork succeeds: the same Q4_1 snapshot restored from single GPU into a two-GPU layer-split process with the same one-slot setup and identical branch arrivals. This compares two independent single-GPU replicas against one dual-GPU model, not merely two cards versus one. No cold recomputation in the matched replay comparison.
