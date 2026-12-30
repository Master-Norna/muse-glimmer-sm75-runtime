# 425K exact boundary (2026-12-21)

Same official GGUF, b13499, Q4_1 KV, two independent RTX2080Ti, no draft or vision. Original synthetic 425247-token snapshot 1854410512 bytes. Rendered native chat four prompts [425187,425172,425187,425172]; LCP425153, saved 425153 confirmed (API n_predict0 returns one sample, 4 content bytes, predicted_ms .001; not persisted). Prefix construction restored old state2.845s, native prefill 3.057s / 497 new tokens, save 3.391s. Exact file1879590100 bytes, slightly larger owing to checkpoint state. Native key retrieval correctness: 4/4 exact stop; both answer hashes match, reasoning differs in both pairs; long count346/347, short75/75. No claim token identity.

| Branch | old cache | exact cache | old wall s | exact wall s | old restore s | exact restore s |
|---|---:|---:|---:|---:|---:|---:|
| short1 | 424656 | 425153 | 12.818 | 10.083 | 2.782 | 3.017 |
| long2 | 424656 | 425153 | 43.331 | 40.469 | 2.922 | 2.939 |

Verified saved boundary removes 497 recomputed tokens; prefill wall ~3.1–3.3s -> .37–.39s. Total branch+restore savings2.50 and2.85s. Prep+save6.45s if old state resident, breaks even around 3 branches; include old restore9.29s -> about 4 branches. Not useful to proactively rematerialize for a single branch. Natural snapshot at exact prefix is more valuable. This is a one-pair-per-branch synthetic matched result, not general latency promise; no on-line changes.

Bounded SWA exact-live-fork server build completed, SHA759449f58379d50c6191ec57b2a7c312e20e0fb3978d5b8bbddf44aa149acb5a (8,586,224 bytes) verified on the host, source patch in this directory. Separate opt-in and off control started, no production usage.
