# Night pass 2: exact window, checkpoint counterexample, stop gate

2026-12-23 03:30 CST. CPU-only; no server or GPU changes. This closes the
two planned night passes. No upstream code or production configuration changed.

## Fixed-source verification

Retrieved public llama.cpp 79513e8fbb9d1d668b5d5f085789576aa077b061 and pinned
Meta assistant config f8417c127ef82fd30337acd210ea2a89c9f9f65c. The official
config is DFlash2DraftModel, 6656 hidden, 5 layers all sliding attention,
window 2048, 8 KV heads, 128 head width, block 16, noncausal.
Actual GGUF graph/metadata still must be checked at experimental load.

- [Injection graph](https://github.com/ggml-org/llama.cpp/blob/79513e8fbb9d1d668b5d5f085789576aa077b061/src/models/dflash.cpp#L412-L456)
  confirms per-row projection and absolute-position RoPE; graph's embedding
  branch returns before diffusion layer convolutions/selector.
- [Driver](https://github.com/ggml-org/llama.cpp/blob/79513e8fbb9d1d668b5d5f085789576aa077b061/common/speculative.cpp#L1710-L1755)
  resets request seed and starts noise block at dp.pos0. Preserve native
  begin/accept/state restore and verification; don't promise identical
  stochastic output or even greedy bitwise equivalence across batch shapes.
- Existing [checkpoint creation](https://github.com/ggml-org/llama.cpp/blob/79513e8fbb9d1d668b5d5f085789576aa077b061/tools/server/server-context.cpp#L3042-L3052)
  already serializes target, draft and speculative state. Reuse it rather
  than invent a separate persistent cache protocol. Its source TODO
  explicitly warns the saved SWA range is not guaranteed by pos_min/max.
- [The serialization filter](https://github.com/ggml-org/llama.cpp/blob/79513e8fbb9d1d668b5d5f085789576aa077b061/src/llama-kv-cache.cpp#L2424-L2429)
  omits already masked SWA rows even if still physically stored.
- [Official assistant config](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-assistant/blob/f8417c127ef82fd30337acd210ea2a89c9f9f65c/config.json).

Source hashes (SHA256, original raw downloads):
dflash.cpp ac7333bba9a31727438d27d98760c3b6b9ee9f10c633548ffbca080d91aaed65;
speculative.cpp a02075194b29a6e546357c72dc1848a02361a2ac95d5b50da9c71f769c236c18;
llama-hparams.h 6acbe136c83e0a21c85ae807f1f8e2bdb9284668643582068cfa7da2dd6dfade;
llama-kv-cache.cpp dccd25e5831c14c8b025f97eab078a1b558f4a74af1b8de1701fab93d74ecce9;
server-context.cpp 96cdeda1aa5d7e974214db308bb60b0f2d86c40f8c9ca8bfd53355def8069f82;
assistant config 95cc5118840ab82671bce4f68b05d670b27794a1c7eedc4fdfE15e39a404f92c.

## Exact dependency and counterexample

For STANDARD SWA, an old position p is masked at query q when q-p >= W.
The first draft query has position n (history contains positions [0,n)).
All later queries are further right, hence the union of needed old context
is [max(0,n-W+1),n). This is W-1 rows, not W. With possible R-token rewind,
retaining [max(0,n-W+1-R),n) covers all first-query windows; intervening
rejected/new positions still must be handled by the native transaction.
The 1,680 CPU dependency checks confirm the exact arithmetic for multiple
windows, positions, rollback lengths and noise block widths.

Crucial negative case: at n=10000, W=2048, rewinding by 16 needs 2,063
pre-rewind rows of coverage, but the native serializer writes at most W
rows based on current max position n-1. Fifteen required historical rows
are absent even if max/min looked healthy. A W-1-only buffer loses sixteen.
Thus neither allocator capacity nor the checkpoint position range justifies
resuming after rollback. Save at the exact anchor and treat a different
restore point as a miss unless row coverage is independently established.
No weakening of native target context checking, no pretending a cache hit.

## Cost and risk bound

Reuses the existing 24 warm synthetic trace rows and the hypothetical
2x decode rate. Assume a validated anchor hit lets us activate for 1s
after 16 native tokens and misses fall back without activation. Charge
0.25s inactive capture overhead on *every* request and one setup cost.
No claim these numbers have been measured. Even the modeled choice of
profitable hits is optimistic. Worst/best subsets are sorted by potential
per-request savings, not a claimed real hit distribution.

| Once setup | All 24 hit: savings | 12 hits: worst/best | Hits to guarantee positive in model | Hits to guarantee 20% |
|---|---:|---:|---:|---:|
| 1s | 28.71% | 8.44% / 17.43% | 4 | 21 |
| 5s | 27.08% | 6.81% / 15.80% | 6 | 22 |
| 29s | 17.33% | -2.95% / 6.04% | 15 | impossible |

This is request-sum, not concurrent makespan. The 29s sensitivity is the
historical dual-card cold overhead, not the four-card setup measurement.
It shows why initial setup cost is equally important as hot activation,
and why a general claim of 30% speedup would be premature.

## Minimal implementation and bounded acceptance

Reuse checkpoint management rather than building a new generalized engine.
First implement in an isolated text-only one-slot copy of the pinned engine.
Use an opt-in rule disabling *draft proposal* while allowing bounded
feature capture. Do not start from a native-only historical target cache
unless the exact companion draft state is already present. Retain the
last usable anchor in the native paired checkpoint object, keep immutable
including its state identity, and gather new accepted target tap rows into
a bounded staging buffer. Candidate first step can avoid arbitrary rewind:
restore only the exact snapshot; if the coverage check fails, leave native
decoding running. Only after successful verified injection publish a ready
state; if a restore/activation errors, discard auxiliary draft state, never
roll back target output. Keep the target verification path unchanged.

Four controlled arms: native; native+capture/no draft; stock DFlash;
deferred DFlash. At 8K and 100K, test cold creation, warm validated common
anchor, changed suffix, early rewind (including 16-position counterexample),
reset and unrelated slot identity. Compare greedy logits/tokens and exact
answers; also report same-seed sampling distribution separately, never
assert token equality from retrieval alone. Log anchor coverage/hit rate,
setup wall, capture tax, activation wall, decode rate, peak memory and total
wall; compare against original production with vision remaining unchanged.
No 400K or multi-slot optimization until the small controlled test passes.

Stop gate: setup <=5s, median hit activation <=1s, inactive capture
overhead <=0.25s per request, no confirmed correctness regressions and
material end-to-end improvement on a held-out trace. These are provisional
decision gates, not guarantees. If setup is still near historical 29s or
cold/no-companion misses dominate, abandon the universal policy; prefer
existing low-cost suffix draft on eligible code/tool workloads or stock
DFlash only on prequalified longer generation. No need for more CPU
speculation without real timing. Next experiment needs a reserved GPU window.
