# Night pass 1: keep an immutable draft anchor, defer the dirty suffix

2026-12-23 00:30 CST. No GPU usage. Source-reading and CPU synthetic identity oracle.

## Source witness and constraints

Read local llama.cpp commit 0da96df54dfcda693eaadcdfe65266fa3c016f9d
(read-only; not the user's upstream PR modification). Relevant symbols:
src/models/dflash.cpp build_inject_inp and graph_base::build_inject,
common/speculative.cpp common_speculative_impl_draft_dflash::process,
common_speculative_impl_draft_dflash2. The graph fuses all target layer
taps with FC (+ optional per-layer norm) and RMS norm, then independently
projects each position into every draft layer's K/V, applies K norm and
absolute-position RoPE, and writes to the appropriate cache. There is no
sequence attention, token-block convolution or selector in this injection
path; the latter run in the actual draft token path. This is why a typed
position-wise cache is possible. This local HEAD is newer than b13499;
verify the pinned source and assistant GGUF graph before implementation.
The existing b13499 tail and checkpoint experiments independently showed
the bounded local window can skip many injection batches, not numerical
equivalence in all cases.

Prior art:
- [DFlash paper](https://arxiv.org/abs/2602.06036): target feature fusion
  followed by cache injection, not an ordinary autoregressive drafter.
- [vLLM prefill-only DFlash configuration](https://docs.vllm.ai/en/latest/api/vllm/config/speculative/):
  prefill instance can maintain only the assistant's context KV for a
  decode instance. This is useful prior art for separating state construction
  from proposing drafts. It is not the same as avoiding state construction
  during inactive intervals, and is not evidence of novelty either.
- [llama.cpp DFlash source](https://github.com/ggml-org/llama.cpp/blob/master/src/models/dflash.cpp)
  and [driver](https://github.com/ggml-org/llama.cpp/blob/master/common/speculative.cpp).
- [DynaDFlash](https://arxiv.org/abs/2611.19085) and [DFlare](https://arxiv.org/abs/2606.02091):
  alter trained feature fusion; not directly applicable to existing weights.

## Better state ownership than a single raw ring

The existing warm trace is NOT append-only. For each of 12 paired hot
question cases, the target reuses 87,345-87,346 cached tokens, then changes
the suffix; many generation tails are longer than the next input delta.
A rolling window alone at the *end* of generation cannot reconstruct the
older W rows needed when rolling back to that reused prefix. Do not count a
target cache hit as a draft cache hit.

Preserve an immutable auxiliary checkpoint at an exact target prefix
identity and absolute positions, containing the draft projected W (plus
the measured rollback allowance) K/V rows. Detach a new overlay for each
suffix or branch; collect only the needed new F32 feature rows while the
draft is dormant, never publish speculative/unaccepted rows. At activation
reuse any matching anchor row in the live attention window and inject only
the missing rows. If any required row is unavailable (rewind beyond saved
coverage, cache migration without auxiliary state, changed adapter or
position, unrelated branch), continue native decoding. A cold request
must either retain the terminal raw feature window or explicitly pay to
initialize its first anchor. Anchor creation, retention and eviction are
costs, not free. Keep the draft context resident in the first experiment;
unloading weights is a separate issue.

The original single raw-window design costs ~260 MiB per sequence whereas
F16 projected draft KV is ~40 MiB before padding, rollback and allocator
metadata. Fusing to a single 6656-wide F32 representation could reduce
raw storage to 52 MiB, but pays FC eagerly and would change the graph;
do not combine it in the first ablation.

## CPU results and optimistic economics

draft_anchor_oracle.py uses a prefix-linked synthetic identity (including
absolute position and a fixed model scope) to simulate immutable K/V rows.
5,760 state transitions: append, rewind, branch, long append, position shift
and same suffix with a different earlier token. All exact mock states equal
full regeneration. For each transition a missing required raw row prevents
activation without modifying the saved anchor (5,760 negative cases).
This is a semantic/data-structure witness, NOT a llama.cpp numerical test.

From the 24 measured warm timings in the existing four-card trace:
assuming a valid anchor at each actual target cache hit (unobserved) and
16 native tokens before activation, new rows min/median/max = 42/60/96.
Rebuilding a full 2048-row window for every request would project 49,152
rows. With an existing matching anchor, only 1,538 are needed, 96.9% fewer
projection rows (not 96.9% faster). Median pending raw storage 7.62 MiB,
plus a ~40 MiB projected anchor per sequence. This excludes cold anchor
creation and checkpoints; short windows and a rollback allowance must be
measured. Do not assume all 24 hits have compatible anchors. This gives a
falsifiable cost bound: if actual anchor hits are low, the projected-row
advantage disappears.

## Next pass: falsification and minimal GPU-ready route

1. Measure source-pinned assistant exact cache mask and dense-window
   eligibility; capture overhead, first anchor creation and append-only
   dirty path cost separately. Assert DFlash2 variant/all-SWA and no media,
   shifts, or incompatible model/adapter/position flags.
2. On a frozen text-only single-slot test, keep the draft model loaded but
   disable proposing. Save matching raw features or projected checkpoint
   with the existing target checkpoint, never independently by inferred
   prompt length. Native/stock/deferred arms must see identical target
   verification and test early rollback, cache reset and slot reuse.
3. Add forced anchor miss and compare cold/warm cases. Require activation
   <=1s on the real hardware and quantify inactive tap cost. Otherwise
   stop the branch; CPU row count alone is insufficient. Only afterwards
   consider donor sharing, multi-slot and production. No changes tonight
   to the production service or upstream branch.
