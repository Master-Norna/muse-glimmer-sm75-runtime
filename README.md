# Meta Muse Glimmer 1.5 30B (INT4 Q4_K GGUF) | Long-context Agent Runtime

**Bounded-SWA prefix reuse and responsive long-context agent serving on older GPUs.** The four-card matched synthetic suite finished in 537.01 s instead of 814.87 s (34.1% shorter), using the same model file and hardware. The two-card suite was 36.8% shorter.

## Use it

Start the archived llama.cpp/ggml runtime with the tested four-card settings already filled in. The launcher verifies the historical Linux CUDA package and exact official model, checks GPU availability and local API readiness; no manual compiler flags or system installation.

```bash
git clone https://github.com/runtime-optimization-for-agents/muse-glimmer-1.5.git
cd muse-glimmer-1.5
python3 quickstart.py doctor
python3 quickstart.py start --model /path/to/Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf
```

Or download the exact 15.69 GB GGUF after reviewing the [model license](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF): replace `--model ...` with `--download-model --accept-model-license`. Add `--chat` for terminal chat or point an existing OpenAI-compatible agent at **`http://127.0.0.1:8080/v1`**. See [Quickstart](QUICKSTART.md). This package contains the historical binary; the new launch wrapper has offline tests but is not a new GPU acceptance on another machine.

## When to choose this runtime

Use it for repeated compatible long-context coding/agent branches, changed history, or interactive requests arriving during long prefill on constrained workstations. The four-card changed-history pair took **50.46 s instead of 127.70 s** on our matched suite. A generic fast decode runtime may be better for unrelated conversations or short isolated chat: our warm median decode was not faster than stock. Measurements cover two- and four-card SM75 setups; the currently automated launch recipe is the four-card text-only configuration. Other architectures and vision launch automation are not certified.

## Measured scope

| Dimension | Scope |
| --- | --- |
| Environment | Muse Glimmer 1.5 30B Q4_K GGUF; two/four RTX 2080 Ti 22 GiB (SM75, no P2P), F16 KV, 512K shared cache, four slots; Linux/CUDA 12.8 |
| Optimization achieved | 4-GPU 18-group suite: 814.87 → 537.01 s (1.52×); 2-GPU: 1,175.67 → 743.46 s (1.58×); changed-history pair: 127.70 → 50.46 s |
| Optimization focus | Long-context coding/agent branches with compatible live shared prefixes, rewind/replay, and shorter interactive requests arriving during long prefill |

**Best fit:** an archived, inspectable llama.cpp/ggml serving experiment for repeated compatible histories on older workstations/GPUs; not a generic decode accelerator. The historical runtime binary and patched source are available as an experimental release.

[Series overview and contribution guide](SERIES.md) · [Build](BUILD.md) · [Runtime release](https://github.com/runtime-optimization-for-agents/muse-glimmer-1.5/releases/tag/muse-sm75-runtime-v0.1.0) · [HF benchmark data](https://huggingface.co/datasets/Master-Norna/muse-glimmer-records) · [Technical discussion](https://discuss.huggingface.co/t/194544)

## Matched results at a glance

| Four-card workload | Stock llama.cpp | Muse runtime | Change |
| --- | ---: | ---: | ---: |
| Cold pair | 126.55 s | 51.49 s | 59.3% shorter |
| Changed history / rewind pair | 127.70 s | 50.46 s | 60.5% shorter |
| Replay pair | 130.02 s | 52.61 s | 59.5% shorter |
| Total 18-group synthetic suite | 814.87 s | 537.01 s | 34.1% shorter |
| 12 warm pairs | 139.68 s | 141.27 s | 1.1% longer |
| Unrelated four-request group | 87.35 s | 99.67 s | 14.1% longer |
| Warm median decode | 19.07 tok/s | 18.86 tok/s | 1.1% lower |

Mixed four-request groups: first streamed reasoning of the short request fell from 68.4–83.3 s to 1.82–2.02 s; first visible content from 74.8–90.1 s to 17.8–19.0 s. All 168 task-specific checks across both topologies and arms passed. One fixed-order repetition per arm, not a statistical production traffic estimate. The detailed records and tested controls follow below.

## Related engines and development targets

The following are **author-reported, not locally matched**. They are strong alternatives for token throughput and useful reference points; do not divide their token rates by our mixed long-history suite rate to claim a relative speedup.

| Implementation and source | Reported setting | Published result | Relevance |
| --- | --- | --- | --- |
| [T-Engine topology benchmarks](https://github.com/Adamyno/T-Engine/blob/main/docs/TOPOLOGY-BENCHMARKS-SM75.md) | 2 × 2080 Ti 22 GB, PCIe host staging, official Meta INT4, 3 prompts / 256 generated tokens | 65.0 tok/s without draft; 228.6 tok/s DFlash-2 | Direct SM75/no-P2P serving reference; different weight format, prompt and speculation regime |
| [QEngine Muse implementation](https://github.com/bpx03/QEngine/blob/main/docs/models/muse-glimmer-1.5.md) | 3 × RTX 3090, optional host staging, official INT4 + assistant | 430 tok/s without P2P vs 526 tok/s with P2P; newer architecture | Strong model-specific implementation; includes host-RAM idle conversation retention |

A meaningful next comparison would match the same model representation and long-history workflow, including cache pressure and short-request tail latency. There is no claim of a raw-throughput lead over these engines.

## Detailed evidence and implementation

Records behind the Hugging Face forum thread
[Serving Muse Glimmer 1.5 on four RTX 2080 Ti GPUs: what helped, and what did not](https://discuss.huggingface.co/t/194544)
(topic 194544). The same files are published as a Hugging Face dataset,
[Master-Norna/muse-glimmer-records](https://huggingface.co/datasets/Master-Norna/muse-glimmer-records)
(original records revision `9f591dd`). The historical benchmark files are mirrored here; the runnable runtime release is maintained on GitHub.

All runs use the official [Muse Glimmer 1.5 30B GGUF](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF)
(Q4_K), [llama.cpp b13499](https://github.com/ggml-org/llama.cpp/tree/79513e8fbb9d1d668b5d5f085789576aa077b061)
(commit 79513e8), F16 K/V, a unified 524,288-row KV pool, four slots, FlashAttention, equal layer split, no draft
model, no vision projector, no context shift, no KV preemption, low reasoning effort, temperature 0 and seed 42 — on
2 or 4 RTX 2080 Ti (22 GiB, SM75) GPUs. The suite is synthetic text only: 15 request pairs (cold, 12 warm, rewind,
replay) and three four-request mixed groups (shared1, unrelated, shared2), 42 requests per arm.

## Source and historical SM75 runtime

**Browse the deployed C/C++ source:** [overlay/](overlay), [build instructions](BUILD.md), [pinned upstream](UPSTREAM_PIN), and [source proof](provenance/source-manifest.json). The repository now exposes the three modified files from the exact deployed patch stack; the CUDA library is built with the documented upstream SM75/Q4_1 configuration. No new benchmark claim.

[Experimental runtime release: Linux x86-64 / CUDA 12.8 / SM75](https://github.com/runtime-optimization-for-agents/muse-glimmer-1.5/releases/tag/muse-sm75-runtime-v0.1.0) includes the archived binary components, complete patched source and checksums. See [runtime/README.md](runtime/README.md) for build, launch, dependencies and limitations. No model weights are bundled. This is a llama.cpp derivative, not an independent engine.

## Headline result

Two builds per topology: **native** (stock b13499 server) and **combined** (three opt-in server changes, below). One
run per arm, fixed native → combined order (not randomized).

| | 2 GPU native | 2 GPU combined | 4 GPU native | 4 GPU combined |
| --- | ---: | ---: | ---: | ---: |
| 15 paired agent-style groups (s) | 743.091 | 407.616 | 523.953 | 295.832 |
| 3 four-request mixed groups (s) | 432.578 | 335.844 | 290.917 | 241.181 |
| Sum of the 18 group makespans (s) | 1175.669 | 743.460 | 814.870 | 537.013 |
| Task-specific exact checks | 42/42 | 42/42 | 42/42 | 42/42 |
| Warm median decode (tok/s) | 19.324 | 19.627 | 19.070 | 18.859 |

The combined build shortens the summed suite time by 36.76% on two cards and 34.10% on four (1.52×). 168/168 checks
passed across the four arms. Between topologies: 4-GPU combined is 27.77% shorter than 2-GPU combined, and 2-GPU
combined is 8.76% shorter than 4-GPU native.

### Where the gain came from (4 GPU)

| Scenario | native (s) | combined (s) | logically cached tokens, native → combined | copy events | tokens copied |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cold pair | 126.549 | 51.494 | 0 → 83,502 | 1 | 83,502 |
| Changed history / rewind | 127.703 | 50.464 | 1,408 → 84,206 | 1 | 83,502 |
| Replay | 130.023 | 52.607 | 1,408 → 84,206 | 1 | 83,502 |
| 12 warm pairs, total | 139.678 | 141.268 | 2,095,319 → 2,096,283 | 0 | 0 |
| shared1 group | 102.650 | 71.561 | 0 → 51,152 | 1 | 51,152 |
| Unrelated four-request group | 87.346 | 99.671 | 0 → 0 | 0 | 0 |
| shared2 group | 100.921 | 69.949 | 0 → 51,152 | 1 | 51,152 |
| **Total** | **814.870** | **537.013** | 2,098,135 → 2,450,501 | 5 | 352,810 |

- Five actual prefix copies per topology: 3 × 83,502 tokens + 2 × 51,152 tokens = 352,810.
- The five scenarios that copy are 30–60% shorter. Scenarios without a copy are flat to worse: 12 warm pairs +1.1%,
  unrelated four-request group +14.1%.
- Short request in the mixed groups (4 GPU): first reasoning chunk 83.3 / 68.4 / 81.6 s → 2.02 / 2.00 / 1.82 s;
  first *visible* content 90.1 / 74.8 / 88.3 s → 19.0 / 17.8 / 18.3 s. (2 GPU: reasoning 133.2 / 111.0 / 132.5 s →
  2.33 / 2.34 / 2.37 s; visible 139.4 / 116.8 / 138.8 s → 17.3 / 16.7 / 17.4 s.)
- 2 GPU arms, same pattern: cold 202.7 → 91.6 s, rewind 202.0 → 91.4 s, replay 201.7 → 90.9 s, shared groups
  152.0 → 98.7 s and 151.3 → 98.0 s, warm pairs 136.7 → 133.6 s, unrelated group 129.3 → 139.1 s.
- Trace only: logically cached tokens 2,098,135 → 2,348,197 (+250,062). The three trace copies moved 250,506 tokens;
  rewind/replay receivers already had 1,408 cached from their own checkpoints, and two warm pairs drifted +964.

This is a suite result for this synthetic workload — not a blanket decode speedup, and not a measurement of live
traffic.

## What "combined" is

Three opt-in changes on top of llama.cpp b13499; weights and arithmetic are untouched. All are environment-gated;
the code is in `patches/`.

1. **Bounded-SWA exact live-slot prefix copy** (`LLAMA_EXPERIMENT_BOUNDED_SWA_FORK`). The stock server has an exact
   prompt-sharing path, but its guard excludes bounded sliding-window caches. This change opens the path only for a
   compatible causal text task when an active donor has committed the identical prefix, its live position is the
   exact split, and its retained range covers the live window. Token overlap alone is never treated as a valid
   cache; when the conditions fail the request falls back to normal prefill. Cache ownership and window reclamation
   stay native.
2. **Mixed-request QoS** (`LLAMA_EXPERIMENT_UNIFIED_MIXED_QOS`). While a long prefill (≥ 16,384 prompt tokens) is
   active, a short pending request (≤ 2,048 tokens) may be admitted first; the long prefill keeps a bounded progress
   quota (≤ 64 rows per eligible iteration); the full batch is restored when nothing is mixed. Aging is based on
   committed progress. This is a latency policy and can cost overall throughput.
3. **Read-only physical admission shadow** (`LLAMA_EXPERIMENT_ADMISSION_SHADOW`). Logs estimated global-row occupancy
   bounds after native trim. Observation only, not an admission rule.

The cleaned-up and tested form of change 1 is the upstream contribution:
[issue #35600](https://github.com/ggml-org/llama.cpp/issues/35600),
[PR #35602](https://github.com/ggml-org/llama.cpp/pull/35602)
(`server : allow exact live-slot prefix sharing with bounded SWA`). Use that for code review; the patches here are the
historical prototypes that produced these numbers.

## Repository layout

    README.md
    SHA256SUMS
    fourcard/   glimmer-final-fourcard-v1-{native,combined}-{trace,mixed}.jsonl, *-evidence.log
    dual/       glimmer-final-dual-v1-{native,combined}-{trace,mixed}.jsonl, *-evidence.log
    harness/    bench_glimmer_combined_trace_tool_rule.py, bench_glimmer_unified_qos_fourarm.py
    patches/    README.md and ten patches against b13499
    notes/      research notes and measurements CSV (mostly Chinese); start at notes/README.md

- `*-trace.jsonl` — the 15 pairs: one JSON line per request (`kind` is `text`, `json` or `tool`), a `kind=pair`
  summary line (`makespan`, `all_exact`, `cache_sum`, `prompt_sum`) and a `kind=finished` line.
- `*-mixed.jsonl` — the three four-request groups: one JSON line per request plus a final `kind=group` line. Each
  file ends with a plain `UNIFIED_QOS_ARM_DONE <arm>` line that is not JSON.
- `*-evidence.log` — server journal excerpt for the arm: `admission_shadow:` lines, the
  `copying the first N tokens of the prompt from slot X` lines, and `stop processing:` lines.
- `harness/` — the two scripts used for every arm:
  `bench_glimmer_combined_trace_tool_rule.py <arm> <phase> <portA> <portB> <outdir>` (phases `cold`, `warm`) and
  `bench_glimmer_unified_qos_fourarm.py <arm> <port>`.
- `patches/README.md` — what each patch does, how they stack, and their environment flags.
- `notes/` — the working notes behind the follow-up table, including the directions that did not pay off; `notes/README.md` is the index.

The files are records, not a tabular dataset, so the Dataset Viewer has nothing to preview: the JSONL files are mixed-schema logs, and each `*-mixed.jsonl` ends with a plain `UNIFIED_QOS_ARM_DONE <arm>` line that is not JSON. Download the files instead.

### Reading the records

- **logically cached tokens** (`cache_sum`, or summed per request) — sum of `usage.prompt_tokens_details.cached_tokens`;
  equals `timings.cache_n`.
- **copy events** — number of `copying the first ` lines in the arm's evidence log. **tokens copied** — the N summed
  over those lines.
- **makespan** — for a pair (or group), the largest `completed` time among its requests, recorded on the
  `kind=pair` / `kind=group` line; `completed` is seconds from the group start.
- **exact** — the answer equals the task-specific expected value (string, parsed JSON, or one tool call with exact
  arguments) and the finish reason is `stop` (`tool_calls` for the tool task). `answer_sha` and `reason_sha` are
  SHA-256 of the canonical answer and of the reasoning text.
- Mixed files also carry `ttft` (first reasoning-or-content chunk) and `first_content` (first visible content).
- `timings` holds the server-side counters (`cache_n`, `prompt_n`, `prompt_ms`, `predicted_n`, ...).

### Correctness details

- Per topology, all 42 corresponding final answer hashes match between native and combined (42/42).
- Reasoning hashes match 26/42 (2 GPU) and 29/42 (4 GPU): runs are not token-identical, only the answers are.
- The exact checks are small designed tasks (retrieval codes, JSON transforms, tool calls), not a broad quality
  evaluation.
- Allocated GPU·seconds (cards × makespan, not energy): 2 GPU 2351.3 → 1486.9; 4 GPU 3259.5 → 2148.1. 4 GPU combined
  uses 44.5% more GPU·s than 2 GPU combined.

### Limits

- Synthetic prompts from one machine; no prompt comes from a real conversation.
- One run per arm, fixed order; no randomization, no confidence interval.
- The 2 GPU runs had another idle model resident on the other two cards, so within-topology comparisons are stronger
  than between-topology comparisons.
- These arms are text-only, four-slot, 512K aggregate; they are not the vision-enabled service configuration that
  ran afterwards (projector loaded, medium reasoning default).
- The deployment was retired after the experiment; no day of live traffic was measured, so how much real traffic
  resembles these scenarios is unknown. 34.1% is a suite number.

## Follow-up experiments (measured, not deployed)

Explored after or beside the main 2×2; none went into service. Single paired runs on the same machine unless noted. The full notes for these are in `notes/`.

| Direction | What was measured | Outcome |
| --- | --- | --- |
| Decode-first prefill budget | 32K workload, two warm decoders + one cold prefill; budget 0 / 64 / 128 / 256 rows: makespan 59.87 / 108.88 / 113.17 / 103.01 s; cold first content 29.50 / 92.21 / 92.76 / 77.16 s; worst warm overlap p95 gap 1.897 / 0.228 / 0.371 / 0.644 s | Smooths streaming but ~72–89% worse group completion; not adopted |
| Draft model (DFlash2, DFlash variants) | 445K-token cold: decode 19.28 → 46.31 tok/s, prefill 638.5 → 833.2 s, wall 649.6 → 840.1 s, break-even ≈ 6,440 output tokens; warm 104K median 8.711 → 3.580 s; truncated-draft variants cut the cold penalty but change acceptance trajectories | Long cold gets slower; not enabled |
| F16 resident FFN weights | 156 Q4_K FFN matrices as F16, A/B/A on four cards: 32K cold prefill 14.5–14.6 → 12.7 s, but 32K free generation 26.3 → 11.3 tok/s | Rejected as general acceleration |
| CPU mask-geometry probe | Exact union sizing, 80%-shared 4×100K fixture: allocated mask 104.8 → 41.9 MB at 131 queries; ~4–5 ms per host fill | CPU-only, small; no GPU/end-to-end claim |
| Dynamic decode microbatching | 32K, four histories: aggregate decode 41.10 / 48.61 / 41.08 tok/s (off/on/off), group 39.42 / 33.33 / 39.44 s; mixed phase +3.5% only; 100K holdout: longest request 30.05 / 24.60 / 30.62 s, 1 of 4 free-generation hashes equal across arms | Promising decode-only candidate; not deployed |
| Shape-stable Q4_K reduction | 100K shared warm 20.995 / 17.668 / 18.983 s; 32K independent 17.056 / 15.342 / 16.627 s; near-capacity mixed 22.939 / 22.423 / 25.732 s (2.2%) | ~7% on warm trials, not bit-identical; not enabled |
| Attention kernels | Max relative L2 vs reference: native 0.00420, two tiled variants 0.000238; 32K operator ratio 2.76× (2 seq) / 1.60× (4 seq); integrated in the model: 100K shared warm 18.315 / 17.939 / 18.369 s (2.1%), 32K no gain | Operator-level win does not carry to the model |
| CUDA graph reuse | 194 exact checks (97 per arm); observer saw 3,864 live matches in 3,960 records; mixed-round means 12.826 vs 12.712 s and 10.655 vs 11.233 s | Feasibility only; no net gain |
| SM75 Q4_1 kernel, quantized KV | Q4_1/Q4_1 FlashAttention path compiled in: single-card 444,956-token cold decode 5.46 → 8.82 tok/s (output 140 → 131 tokens), prefill unchanged; global Q4_1 / SWA F16: allocated 25,988 → 22,248 MiB but warm decode 25.68 → 20.27 tok/s | Capacity trade, not a default speedup |
| State save/restore, disk share, long fanout | 425K save + restore 789.1 → 25.8 s; dual → single Q4_1 765.9 → 19.1 s; automatic disk share 75K 120.9 → 4.9 s; Q4_1 four-branch 104K prefix 663.6 → 159.3 s (−76%) | Experimental/native mechanics, not a live migration; Q4_1 only |
| Vision-text compatibility | With the vision projector loaded, plain-text requests still share (83,502 tokens reused; 87K two-task 49.45 s); image-bearing requests stay exclusive | Went into the later vision-enabled service |

## Reproduce

Build b13499 for SM75, apply `patches/combined-guards-unified-qos-v0-b13499.patch` and then
`patches/admission-global-shadow-b13499.patch`, and start the server with the three flags:

    LLAMA_EXPERIMENT_BOUNDED_SWA_FORK=1 LLAMA_EXPERIMENT_UNIFIED_MIXED_QOS=1 LLAMA_EXPERIMENT_ADMISSION_SHADOW=1

Illustrative launch (the native arm is the same command without patches and flags):

    ./build/bin/llama-server -m Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf \
      -ngl 999 --fit off --flash-attn on --no-context-shift --no-webui --jinja \
      --reasoning-effort low --ctx-size 524288 --parallel 4 --kv-unified \
      --no-kv-unified-preempt --cache-ram 0 --slots --ctx-checkpoints 32 \
      --split-mode layer --tensor-split 1,1,1,1 \
      --cache-type-k f16 --cache-type-v f16

Then, against that server on loopback:

    python harness/bench_glimmer_combined_trace_tool_rule.py <arm> cold <port> <port> <outdir>
    python harness/bench_glimmer_combined_trace_tool_rule.py <arm> warm <port> <port> <outdir>
    python harness/bench_glimmer_unified_qos_fourarm.py <arm> <port>

For the 2 GPU run use `--tensor-split 1,1` on two visible devices. Tool calls used the server's `--jinja` chat
template.

## Notes

- One hostname in the evidence logs was replaced with `host`; the JSONL files and harness scripts are verbatim.
- `SHA256SUMS` lists every file here except itself and `.gitattributes`.
- License: records and documentation CC BY 4.0; patches and harness scripts MIT (llama.cpp is MIT-licensed).

## Links

- Forum thread: https://discuss.huggingface.co/t/194544
- Hugging Face dataset: https://huggingface.co/datasets/Master-Norna/muse-glimmer-records
- llama.cpp: [issue #35600](https://github.com/ggml-org/llama.cpp/issues/35600),
  [PR #35602](https://github.com/ggml-org/llama.cpp/pull/35602)
- Model: https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF
