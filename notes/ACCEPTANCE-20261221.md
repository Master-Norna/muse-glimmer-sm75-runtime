# SM75 Glimmer 1.5 first acceptance (2026-12-21)

## Setup and gates
- Official Meta INT4 Q4_K GGUF, all three official matched digests (text, optional DFlash2 and vision) verified. llama.cpp b13499 commit 79513e8, CUDA 12.8 build with Ubuntu22/GCC11 and SM75. GPU driver from host, no link stub shipped.
- Two RTX 2080 Ti 22 GiB on the same NUMA node, layer split 1:1, all layers offloaded, single slot 524288 context, F16 K/V, flash attention on, context shifting disabled, speculation disabled. Private server and separate loopback gateway; original service remains rollback.
- Gateway uses llama.cpp native full chat `/v1/chat/completions/input_tokens`; native count, gateway header and completion usage must agree. Explicit reserve for output, no truncation. Default reasoning medium; low used for deterministic extraction and tool tests. Meta model does not support reasoning off.
- Long test 22,240 synthetic numbered records, three distinct codes at first/middle/last; exact actual 444,956 input tokens, max output 1,024. No tools executed. Streamed via candidate gateway.

## Measured first arm
| Check | Result |
| --- | --- |
| Short extraction | 1.318 s, 162 prompt /25 completion, stop |
| Tool call | 4.153 s, 680 prompt /92 completion, exact arguments, tool_calls |
| Native/gateway/usage input count | 444,956 /444,956 /444,956 |
| Cold prefix cache hit | 145 tokens |
| First reasoning chunk | 642.487 s |
| Request wall | 649.566 s |
| Engine prefill | 638.497 s /444,811 tokens = 696.65 tok/s |
| Engine decode | 7.209 s /140 tokens = 19.28 tok/s |
| Output codes | K7VQ-295X / P8JZ-614M / T3WD-807R |
| Engine truncated | 0 |
| GPU resident memory after startup | 12,597 and 13,287 MiB |
| Result | actual 400K streaming retrieval + gateway pass |

This is one synthetic workload, not a general accuracy or throughput claim. No speculation or vision test yet. Original service restoration launched automatically immediately after completed canary; only mark restored after health plus actual answer.

## Next experiments
1. Same pair, same 524288 context/FP16 cache and identical request, DFlash2 max15. Compare absolute cold prefix time, decode throughput, output counts, acceptance and retrieval. A short prompt benchmark alone is insufficient.
2. Evaluate DFlash max5 only if 15 has a useful but problematic overhead/acceptance profile. Compare total task wall clock rather than acceptance rate by itself.
3. Two independent same-NUMA pairs with prefix affinity as alternative to one 4-GPU instance. Measure short request TTFT and longest generation pause while a different replica processes a long cold prefix. Maintain exact retrieval and tool behavior. Mixed KV precision should be validated independently, not assumed safe.
 
Primary sources: [Meta model card](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B), [Meta reasoning settings](https://dev.meta.ai/docs/muse-glimmer/settings), [llama.cpp b13499 multi-GPU](https://github.com/ggml-org/llama.cpp/blob/b13499/docs/multi-gpu.md), [server API](https://github.com/ggml-org/llama.cpp/blob/b13499/tools/server/README.md).


## Matched DFlash2 max15 arm (01:36)
Same two cards, model weights, F16 524288 context, prompt and output budget; official matched drafter, all draft layers on GPU, max15. No vision in either arm.

| Metric | No draft | DFlash2 max15 |
| --- | ---: | ---: |
| Short READY wall (s) | 1.318 | 4.715 |
| Tool exact arguments wall (s) | 4.153 | 2.016 |
| Input tokens (cached) | 444956 (145) | 444956 (145) |
| First reasoning (s) | 642.487 | 837.248 |
| Total wall (s) | 649.566 | 840.128 |
| Engine prefill (s) | 638.497 | 833.190 |
| Prefill token/s | 696.65 | 533.86 |
| Engine decode token/s | 19.28 | 46.31 |
| Output tokens | 140 | 140 |
| Startup VRAM per card (MiB) | 12597 / 13287 | 13797 / 15003 |
| Correct retrieval + stop, no truncation | pass | pass |

DFlash acceptance 120/300 = 40%, mean length 7; decode approximately 2.4x, but extra cold prefill ~195s dominates a short 140-token answer. End-to-end wall increased ~190.6s. Approximate decode-only break-even at this one cold prefix = 195/(1/19.28 - 1/46.31) ~= 6,440 output tokens, excluding other overhead and assuming stationary rates. This is a hypothesis, not a validated threshold. Prioritize stable baseline for deployment; separately investigate keeping drafter prefill out of long cold requests and preserving its state for warm continuations. This one retrieval does not establish output equivalence across tasks. Original Qwen service health restored 01:43:47 and real gateway trial READY stop 0.54s.

## Final vision-enabled baseline and production switch (02:23)
Same GPU pair, F16 and 524288 single slot, no speculation, official mmproj loaded on GPU. Isolated final gate:

- Short extraction 1.308s; tool call 4.128s, exact arguments. Raw completion prompt usage/header both 6, 0.663s. Synthetic embedded PNG left color RED, actual input count/header/usage 197, 1.825s.
- Cold same 444956 input, first reasoning 646.159s, total 653.252s; 145 cached, all three codes, stop, no truncation. Engine prefill 642.188s /444811 = 692.65 tok/s, decode 7.221s /140 = 19.25 tok/s.
- Changed suffix 444970 input, 444952 cached (18 new), output only middle code P8JZ-614M, 108 generated tokens, wall 9.855s. Engine prefill 0.492s, decode 5.615s, no truncation. This is a matched same-prefix replay, not a guarantee for arbitrary interleaving or long-context reasoning.
- Startup VRAM 14449/13287 MiB on GPUs 0/1. Gate completed 02:03:37, original service restored health 02:10:57, real trial READY stop 0.54s.
- Production switch: separate persistent model and gateway units, original units/weights retained, original enablement disabled to prevent simultaneous GPU loading. Scoped independent rollback timer until health and user-facing gateway verification. Actual production listening 02:22:32, committed 02:23:23. 524288 context, one active request, eight waiting, text-and-image, default medium, quick low, no DFlash. Canonical and legacy quick streaming READY stop (1.307s and 0.871s), real tool arguments and actual image passed again; existing external FRP entry listed new models and real READY stop 1.06s. Both new units active and enabled; original disabled. Rollback script retained, automatic timer canceled after verification. No changes to existing external routing or separate image-generation system. HTTPS front-end domain not separately verified as part of this run.
- Spare GPUs 2/3 mostly free. Next research: use them for isolated independent replica experiments rather than interrupting the working baseline; prefix-affinity versus multi-user cold-preempt behavior, and separate draft prefill versus verification costs.

## Four-GPU layer split (07:21–07:29)
Same official target + vision, F16 KV, 524288 slot1, no speculative decoding; only change from two-GPU final arm is visible devices 0–3 and equal layer split across all four. Matched input/response lengths and cache coverage.

| Metric | Two GPUs | Four GPUs |
| --- | ---: | ---: |
| Cold first reasoning (s) | 646.159 | 422.847 |
| Cold total wall (s) | 653.252 | 430.499 |
| Engine prompt eval tok/s | 692.65 | 1061.96 |
| Engine generation tok/s | 19.25 | 17.85 |
| Warm changed suffix wall (s) | 9.855 | 10.420 |
| Warm actual reused tokens | 444952 | 444952 |
| Short wall (s) | 1.308 | 1.384 |
| Tool wall (s) | 4.128 | 4.533 |
| Raw wall (s) | 0.663 | 0.721 |
| Vision wall (s) | 1.825 | 1.842 |

Four-card startup per GPU 9509/7381/7891/7943 MiB. All retrieval codes, tools, raw and image gates passed; both cold/warm truncated=0; output token counts identical (140 and 108). Cold prefill ~1.53x, real first reasoning ~34.6% less waiting, decode ~7.3% slower. Layer pipeline benefits cold compute, not single-token sequential model traversal. This is one matched run per configuration, not proof of universal performance. Original two-card Glimmer restored health 07:29:26 and external gateway real trial READY stop 1.329s. No permanent change. Prefer pair isolation for independent tasks, or four cards when heavily cold-prefill dominated; test tensor split separately against topology/no P2P if justified.

## Literature and next hypotheses
- [llama.cpp #35154 (open)](https://github.com/ggml-org/llama.cpp/pull/35154) separates global and sliding-window KV cache types; suggested Q4_1 global/F16 sliding-window. [Discussion #35263](https://github.com/ggml-org/llama.cpp/discussions/35263) reports actual 516096 tokens on one L4 and 1410 MiB lower peak VRAM than Q8/Q8, but only one run each, and different hardware. b13499 deployed build does not expose these separate cache-type flags. Test uniform quantized KV on spare card first, then isolated patched build if needed; never infer fidelity from fit alone.
- [LinearSpec](https://arxiv.org/abs/2612.02985) reuses target memory instead of building a separate drafter prefix (trained on Qwen3.5; not a drop-in Glimmer drafter). Our measured cold DFlash overhead motivates a no-learned-draft baseline: prompt lookup/ngram, matched cold and warm requests, code-copy/edit, novel reasoning and structured generation. Report exact fingerprints and task validity, not just acceptance. Four-GPU results do not resolve this.

## 2026-12-21 08:11: training-free prompt lookup (spare two SM75 cards)
Same official Q4_K weight, F16 KV 512K, temperature 0; baseline versus ngram-simple n=5, m=12, min_hits=1. One paired run, synthetic data. First pilot failed on ambiguous instruction omitting hyphen (LK4M583R rather than LK4M-583R); corrected prompt explicitly preserves it. Both corrected arms returned exact key cold and warm; same answer and reasoning hashes for lookup cases and code copy/edit. Novel reasoning and structured outputs differed and hit max token limits, so no general exactness/quality claim.

| case | baseline prefill ms | lookup prefill ms | baseline decode tok/s | lookup decode tok/s | wall s baseline→lookup | accepted/draft |
|---|---:|---:|---:|---:|---:|---:|
| 60K cold | 51315.771 | 51319.273 | 26.46 | 31.15 | 53.218→52.960 | 13/36 |
| 60K warm (60170 cached) | 363.958 | 359.733 | 26.82 | 33.40 | 2.543→2.142 | 18/47 |
| code copy/edit | 5075.198 | 5070.853 | 28.85 | 55.45 | 14.720→10.700 | 150/252 |
| novel reasoning (length) | 262.937 | 253.809 | 29.76 | 32.24 | 13.352→12.357 | 44/96 |
| structured (length) | 257.937 | 250.075 | 29.80 | 34.72 | 17.464→15.025 | 148/583 |

No additional drafter prefill cost detected in paired 60K cold run; this is a narrow copy/reuse benefit rather than universal acceleration. Code answer hash matches but this synthetic repetitive code is not representative of novel code generation. Production unchanged, spare GPUs freed 08:11, verified active original service 08:26. Raw results and scripts in ngram-20261221/.

## 2026-12-21 08:51: single SM75 card uniform Q4_1 KV
Same official Q4_K model (vision projector loaded), context 524288, GPU2 only, no speculative decoding. 19,473 MiB at startup, peak sampled 19,605 MiB, 2,396 MiB free reported mid-run; explicit ngl=999/fit off; default logging omitted individual offload count. Tool, raw completions, image, real 444,956 input and all three retrieval codes, warm changed suffix with 444,952 cache hits passed. All requests truncated=0; no production changes. Script, output and selected engine timings retained under single-q41-20261221/.

| configuration | cold first reasoning (s) | cold prefill tok/s | cold decode tok/s | cold wall (s) | warm wall (s) |
|--|--:|--:|--:|--:|--:|
| 2 GPU F16 | 646.159 | 692.65 | 19.25 | 653.252 | 9.855 |
| 4 GPU F16 | 422.847 | 1061.96 | 17.85 | 430.499 | 10.420 |
| 1 GPU Q4_1 | 1342.691 | 332.34 | 5.46 | 1367.614 | 29.933 |

Critical confound: engine warns Q4_1/Q4_1 FlashAttention vector kernel not compiled, K and V converted to F16. The stock build's long-context result is not a clean measure of quantized attention performance. Short tool decode 29.28 tok/s. Compile same pinned b13499, SM75 and CUDA12.8 with original default pair list plus q4_1-q4_1 (see [official CMake configuration](https://raw.githubusercontent.com/ggml-org/llama.cpp/b13499/ggml/CMakeLists.txt)), test isolated replacement library on the same card/prompt. No general quality equivalence from synthetic retrieval.

### 09:51 native Q4_1 kernel result
Only ggml-cuda rebuilt at pinned b13499 adding Q4_1/Q4_1 to default vector combinations. SHA256 b82cf3e51c966a7b778aeb8654b8683572862de9bd2a229a38dfdb9eb5067504, 83659888 bytes; dynamic linking and actual process map proved new library loaded, no Q4_1 fallback warning throughout. Same GPU2 and capacity, 19,473 MiB startup, 19,605 sampled; original production untouched. Full 444956 tokens, 145 cached, exact three codes; warm 444970, 444952 cached, middle code exact, all untruncated. Tool/raw/vision passed.

| metric | fallback | native Q4_1 |
|---|---:|---:|
| cold first reasoning s | 1342.691 | 1343.384 |
| prefill tok/s | 332.34 | 332.12 |
| cold decode tok/s | 5.46 | 8.82 |
| cold output tokens | 140 | 131 |
| cold wall s | 1367.614 | 1357.805 |
| warm decode tok/s | 5.51 | 8.92 |
| warm output tokens | 143 | 113 |
| warm wall s | 29.933 | 16.627 |

Native vector compilation improves decode throughput 61.5% but does not improve prefill; end-to-end warm benefit also includes changed output length. This is one pair with exact answers but different reasoning lengths, not exact general semantics. Long single-card latency remains worse than dual F16; do not replace production. Spare GPU freed at 09:51, original healthy 09:56. Next study mixed arrival workload against one dual-card instance and dual-card parallel slots, for meaningful independent replica isolation gains.

## 2026-12-21 10:12: mixed arrival, equal two-card budgets
All 24 synthetic answers exact and untruncated, no production changes. Two long requests with actual 105168 and 100168 tokens; short inputs 170 tokens, arrivals +3/+8/+15s. Direct native API, 2 repeated runs, same two spare cards; dual1 F16 1x512K, dual2 F16 2x512K (confirmed n_slots=2,n_ctx_slot=524288), replicas each native Q4_1 512K. Results in mixed-20261221/.

| arm | short first median (s) | short first max (s) | short wall median (s) | short wall max (s) | long walls (s) |
|--|--:|--:|--:|--:|--:|
| dual1 | 92.67 | 100.16 | 93.91 | 101.41 | 100.66,94.74 |
| dual2 | 94.51 | 109.70 | 100.11 | 111.48 | 101.27,120.17 |
| replicas | 0.331 | 0.622 | 1.606 | 1.894 | 179.97,172.21 |

Cold long throughput penalty is substantial, but independent replicas isolate short arrivals. This compares deployments, not just topology (F16 vs Q4_1). More interesting: dual2 second run short1 first 12.657s but wall 102.534s; engine logged 41 decode tokens in 95.889s (0.42 tok/s) while the other slot advanced ~2047 prompt tokens per scheduler iteration. Source [server-context.cpp b13499](https://raw.githubusercontent.com/ggml-org/llama.cpp/b13499/tools/server/server-context.cpp) packs sampled decode tokens then fills up to logical n_batch with pending prompts in slot order. A short decode can be starved in two ways: pending short prompt cannot enter full batch, and admitted short generation advances only once per large prefill. Proposed bounded two-phase scheduling: prioritize short prompt admission, cap/bound long prefill while short decoding, preserve progress budget for long requests, measure distribution and completion rather than TTFT alone. Existing no-cont-batching and static smaller batch controls required before proposing custom policies.

### 10:36 controls: disabling continuous batching and shrinking the batch
Both 2-card F16 2x512K arms completed 16/16 exact, no truncation; same workload. Disabling mixed batching still blocked short admission (short first 83.30–96.06s, wall 84.71–97.85s; long wall 101.24/95.85s). Static batch/ubatch 256 short first 3.01–101.79s, wall 19.37–103.58s; long wall 107.10/132.02s. First repetition short requests still starved by slot order, while second repetition had partial responsiveness but long completion slower. Fixed configurations don't jointly address admissions and prefill/decoding interference.
Experimental two-slot text-only policy uses opt-in environment variable, prioritizes short pending (<=2048 total tokens) over long pending (>=16384), reserves bounded 64 prefill tokens on short decode iterations, restores full batch when not mixed. Scope guard: causal completion, two slots, no speculation, no multimodal input, no parent/child, non-unified KV. Not a general fairness proof. First CPU build failed before compilation on exact source needle missing an empty line. Verified unique match against pinned raw commit, submitted corrected script. No host changes except temporary tests.

### 11:40 opt-in prototype v2: invalid activation, not a negative performance result

Both arms ran the same new server library (process map verified); 16/16 exact, stop, both runs completed. Off short TTFT median 94.570s/max 109.966s, short wall median 100.262s/max 111.757s; long 101.341/120.447s. On short TTFT median 94.734s/max 109.643s, short wall median 100.205s/max 111.425s; long 101.496/120.114s. However there were **zero activation logs in either arm**. The experiment did not test the proposed policy. Both spare GPUs released; production 512K remained healthy.

Inspection of pinned [server-context](https://raw.githubusercontent.com/ggml-org/llama.cpp/79513e8fbb9d1d668b5d5f085789576aa077b061/tools/server/server-context.cpp) and [server-common](https://raw.githubusercontent.com/ggml-org/llama.cpp/79513e8fbb9d1d668b5d5f085789576aa077b061/tools/server/server-common.cpp) suggests the OAI multimodal path can tag a text-only task as has_mtmd. Use [n_media()](https://raw.githubusercontent.com/ggml-org/llama.cpp/79513e8fbb9d1d668b5d5f085789576aa077b061/tools/server/server-common.h) to inspect actual media, retain a media guard, and log outer/slot guards for opt-in started tasks. V3 CPU compile submitted. Do not claim a speedup without actual activation, correct outputs, and repeatable latency gains.

### Four-card endpoint target

The final deployment decision: use all four physical 2080 Ti; two active + two isolated is a temporary research arrangement. Compare equivalent four-card budgets:
1. Four-card layer split, two 512K native slots, stock scheduling vs opt-in policy (only after activation/correctness checked on spare duo).
2. Two independent same-NUMA dual-card F16 512K replicas, explicitly separate long and short sessions. For initial read-only baseline, spare replica and existing production may coexist; use a private test endpoint or dedicated maintenance window without polluting live sessions/caches. Do not assume cache transfer or topology reconfiguration is free.
3. Evaluate workload classes: single long cold and warm suffix; 2-4 mixed concurrent short tasks during 100K/400K prefill; sustained streaming generation plus new prompt; held-out code/tool/image cases. Record TTFT, inter-token gap, completion and total makespan, queue/long fairness, exact answers and cache counts, and memory on each device.
4. Run a four-card whole-model test only when the production queue is idle and a bounded maintenance window is appropriate; install an independent rollback timer before stopping the known-good units, verify original service with a real request after comparison. No change to default service until evidence justifies it.

### 12:05 V3: actual policy activation and paired responsiveness improvement

Same official model, same two spare RTX2080Ti, F16 KV, two 524288-context slots, vision loaded, identical isolated v3 server library, environment switch only. Both runs finished at 12:05:39. Off 0 activations; on 6, all guard logs confirm mtmd=1/media=0 (the V2 guard bug). All 16 exact, stop, untruncated; output token counts and prompt/cache counts match the paired arms. No production change; spares cleared and scoped timer stopped.

| metric | off | on |
|--|--:|--:|
| short TTFT median s | 94.810 | 5.696 |
| short TTFT max s | 110.341 | 6.970 |
| short wall median s | 100.534 | 11.715 |
| short wall max s | 112.125 | 13.106 |
| long walls s | 101.576 / 120.811 | 118.730 / 117.673 |
| makespan s | 105.726 / 121.897 | 118.734 / 117.674 |

This is 16.6x lower median short TTFT and 8.6x lower median short wall, but **not** a 16.6x model throughput gain. Long task wall changes +17.154s and -3.137s; makespan changes +13.008s and -4.223s. Two fixed synthetic replicates, no claim about general fairness/quality. Next test held-out lengths and repeated/longer output, stream stalls, and non-text bypass; then four-card topology comparison with bounded maintenance. DFlash2 must be evaluated separately (V3 guard excludes spec), because measured cold long-prefill penalty is about 195s while decode 19.28 to 46.31 tok/s. Combined policy should be judged by latency and actual total task time, not draft acceptance.

### 12:42 independent mixed holdout, V3 unchanged

Both two-spare-card arms completed 16/16 exact stop, untruncated, each slot 524288, off zero/on six actual policy activations. Short prompts 163, 282, 1065 tokens, three arrivals +3/+8/+15s, outputs32/146/39 tokens. Native prompt and cache counts match. Stream gaps are SSE content/reasoning spans rather than per-token measurements.

| long input | policy | short first (s) | short wall (s) | worst short stream gap (s) | long wall (s) | makespan (s) |
|--:|--|--|--|--:|--:|--:|
| 25763 | off |18.492/15.180/11.426|19.635/22.424/12.755|1.566|24.045|30.432|
| 25763 | on |2.278/3.957/24.211|6.741/25.413/29.627|1.130|50.100|50.104|
|304163|off|404.114/401.523/402.535|405.880/413.692/403.805|6.049|410.488|421.697|
|304163|on|2.524/3.806/23.136|6.662/25.493/28.976|1.173|437.699|437.700|

Larger holdout short TTFT median 402.535→3.806s (105.8x responsiveness), long +27.21s (+6.6%); makespan +16.0s (+3.8%). Shorter holdout long +26.06s (+108%); the third short request actually waited longer due to a longer preceding copied-output short job. This falsifies the idea of a single universally good low cap; a fair workload-adaptive rule must account for actual remaining work, admission starvation and deadline/queue balance. Existing community #30992 is the appropriate closest scheduling comparison. No changes to production; runner complete 12:42:33, scoped timer stopped, next independent DFlash-tail canary started spare pair at 12:42:46.
