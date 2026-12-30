# DFlash V5 early rewind holdout and native shared disk baseline (2026-12-21)

## Matched early rewind
Two physical RTX 2080 Ti (GPU2/3), matched V5 binary, F16 KV, official matched DFlash-2, 512K, 32 checkpoints, low reasoning, deterministic synthetic task. Off/on only opt-in flag. Production untouched. Runner ended 17:13:53 CST, BENCH_EXIT 0.

| seed | case | actual prompt | cached (both) | TTFT off / on (s) | exact stop both |
|---|---|---:|---:|---:|---|
| ATLAS | cold | 44483 | 0 | 53.398 / 48.099 | yes |
| ATLAS | rewind early changed | 22323 | 11220 | 13.111 / 13.077 | yes |
| ATLAS | replay original | 44483 | 11220 | 38.631 / 38.654 | yes |
| ZENITH | cold | 99095 | 0 | 121.507 / 100.255 | yes |
| ZENITH | rewind early changed | 49629 | 24872 | 29.971 / 29.699 | yes |
| ZENITH | replay original | 99095 | 24872 | 96.210 / 95.866 | yes |

12/12 retrieval correct, all 6 paired answer hashes match. 5/6 reasoning hashes and completion counts match; ATLAS branch changed from 127 to 66 completion tokens, with draft acceptance count differing. ZENITH changed branch has identical reasoning hash and count but acceptance 57/210 vs 58/195. Four actual early restores per arm (at 11220 and 24872); this is not simply last-checkpoint reuse. Cold TTFT saves 9.9% and 17.5%; warm rewind timings not materially improved. Not proof of identical logits or arbitrary task quality. Keep isolated; need longer and varied correctness/quality tasks. Raw JSONL and filtered journal included.

## Native disk sharing first attempt (negative result)
Two simultaneously resident single GPU instances, GPU2 and GPU3, Q4_1 cache all layers, 512K single slot, RAM 128 MiB, shared private disk dir 4 GiB budget, min1024 tokens. Source 75,168-token cold exact 122.34s, warm 75,158 cached 3.106s, unrelated filler 1.551s exact. No .cache files, no disk saves/loads/skips metrics. Runner stopped 17:16:39 with assertion before target request. Server log selected old slot with f_keep=0.002 then attempted save of 75,223 tokens, total state 323.692 MiB, above configured 128 MiB RAM; cache update only 11.69ms. Hypothesis: native admission fails before eligible disk eviction, not a general impossibility of disk sharing. Inspect pinned source and test RAM enough for one state, then force distinct long entries to exceed quota (or explicit shutdown save). Do not infer target hit without actually measuring. Logs filtered to omit verbose synthetic prompt lines over 2K characters.

## Split KV upstream comparison
Public PR #35154 cherry-picked on pinned b13499; CPU link fix build succeeded; staged checksum e76935d669d82eb8a00a33ddea92a50740f04751bd44ed104b5ae30d463b8f49. Archive contains isolated runtime libllama, common, server-impl, mtmd and launcher. All aliases regular files. ldd resolved all dependencies and verified new SWA precision flags. Matched four-arm F16/F16, Q8_0/F16, Q4_1/F16, Q4_1/Q4_1 (global/SWA) started; same official weights, no draft/vision, synthetic 100K, three-key retrieval and generated code. No performance conclusion yet.

## Source-confirmed admission and retry

Pinned source [server-slot-sched.cpp, lines 675–710](https://github.com/ggml-org/llama.cpp/blob/79513e8fbb9d1d668b5d5f085789576aa077b061/tools/server/server-slot-sched.cpp#L675-L710) computes state bytes INCLUDING checkpoints and rejects individually oversized entries before evicting any state. Lines 743–758 send an evicted entry to disk before dropping it. The actual journal confirms state size **398.630 MiB** exceeds 128 MiB and is skipped. This is an admission issue, not a disk or migration failure. The corrected stock test uses 512 MiB RAM per process, two individually admissible non-identical long entries (75K target plus independent 4,000-record filler), then short request to trigger spill. Queue after split KV experiment; no concurrent spare GPU overlap. Source/target use fresh private synthetic disk directory and ports 18094/18095. No changes to production.
