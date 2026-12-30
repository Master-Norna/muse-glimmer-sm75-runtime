# Patches

Historical experimental patches against llama.cpp **b13499**, commit
`79513e8fbb9d1d668b5d5f085789576aa077b061`. They are environment-gated research prototypes, not upstream code;
model weights and arithmetic are unchanged. For code review of the prefix-sharing idea use the cleaned-up upstream PR
[#35602](https://github.com/ggml-org/llama.cpp/pull/35602) (issue
[#35600](https://github.com/ggml-org/llama.cpp/issues/35600)) instead.

`LLAMA_EXPERIMENT_*` variables are read with `getenv`: **any** present value (including `0`) counts as set. Builds used
CUDA 12.8, `-DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=75`, Release, Ninja. Each `git apply --check` below was run
against the pinned b13499 source tree.

## Stack behind the records (the "combined" arms)

Apply in this order on b13499:

1. `combined-guards-unified-qos-v0-b13499.patch` — bounded-SWA live-slot exact prefix copy + unified mixed QoS
2. `admission-global-shadow-b13499.patch` — read-only global admission shadow (on top of 1)

Environment: `LLAMA_EXPERIMENT_BOUNDED_SWA_FORK=1`, `LLAMA_EXPERIMENT_UNIFIED_MIXED_QOS=1`,
`LLAMA_EXPERIMENT_ADMISSION_SHADOW=1`. Native arms use the same build without patches and without the flags.

## Later stack (vision-capable service and follow-ups)

Applies cleanly on top of 1 + 2, in this order:

3. `vision-text-compat-b13499.patch` — plain-text requests still share when a vision projector is loaded;
   image-bearing requests stay on the exclusive path (`LLAMA_EXPERIMENT_VISION_TEXT_COMPAT`)
4. `decode-prefill-budget-overlay.patch` — decode-first aggregate prefill budget
   (`LLAMA_EXPERIMENT_DECODE_PREFILL_BUDGET=<rows>`, requires `LLAMA_EXPERIMENT_UNIFIED_MIXED_QOS`);
   explored, not deployed
5. `decode-microbatch-overlay.patch` — dynamic decode microbatch policy (`LLAMA_EXPERIMENT_DECODE_MICROBATCH`);
   explored, not deployed

## Standalone patches (apply to b13499 alone)

| file | what it does | flag |
| --- | --- | --- |
| `bounded-swa-fork-v1-b13499.patch` | minimal bounded-SWA live-slot exact prefix copy | `LLAMA_EXPERIMENT_BOUNDED_SWA_FORK` |
| `unified-mixed-qos-v0-b13499.patch` | mixed-request QoS (short vs long prefill) | `LLAMA_EXPERIMENT_UNIFIED_MIXED_QOS` |
| `swa-shadow-counts-b13499.patch` | read-only SWA shadow occupancy counters | `LLAMA_SWA_SHADOW_COUNTS` |
| `sm75-gqa16-b13499.patch` | SM75 CUDA FlashAttention GQA16 template instantiation (`libggml-cuda`) | `GGML_EXPERIMENT_SM75_GQA16` |
| `mask-profile-b13499.patch` | opt-in mask profile sampling, observation only | `LLAMA_EXPERIMENT_MASK_PROFILE_SAMPLE=17` |

Not included: the draft-model (DFlash) variants, the PR #35154 mixed-KV build and the KV-quantization experiments;
their measured outcomes are summarised in the dataset card.
