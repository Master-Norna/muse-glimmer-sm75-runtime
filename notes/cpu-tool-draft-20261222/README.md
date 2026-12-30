# CPU-only draft decoding research, 2026-12-22

## Decision and scope

Four 2080 Ti cards remain dedicated to production. No server access,
GPU allocation, model changes, or upstream publication in this experiment.
The production warm trace (24 text requests, excluding cold/rewind/replay) has
245.95 seconds summed request latency, of which 223.58 seconds (90.9%) is decoding.
The objective is to amortize target weight reads during decoding without adding
a new long-prefix tax. These CPU experiments are not throughput measurements.

## Prior art

- [llama.cpp #29405](https://github.com/ggml-org/llama.cpp/discussions/29405): template-driven speculative tool output; ambiguity between tools is important.
- [llama.cpp #33352](https://github.com/ggml-org/llama.cpp/pull/33352): adaptive multi-length suffix index; pinned head 11f44aa59fc4e4d23e9716544138690157ee3b84.
- [llama.cpp #33299](https://github.com/ggml-org/llama.cpp/issues/33299): JSON escaping can defeat ngram matches.
- [SAM Decoding](https://arxiv.org/abs/2411.10666), [SuffixDecoding](https://arxiv.org/abs/2411.04975), [REST](https://arxiv.org/abs/2311.08252), [AdaPLD](https://arxiv.org/abs/2606.05742): retrieval-based speculation and adaptive draft selection are established research areas.
- [Pinned llama.cpp baseline](https://github.com/ggml-org/llama.cpp/blob/79513e8fbb9d1d668b5d5f085789576aa077b061/common/speculative.cpp#L3286-L3296): process calls all enabled drafters, even when a cheap earlier drafter can supply a guess; chaining alone does not defer the expensive drafter's state maintenance.
- [Official Glimmer assistant configuration](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-assistant/blob/f8417c127ef82fd30337acd210ea2a89c9f9f65c/config.json): five 2048-window local layers, five target-layer taps, target hidden width 6656, 8 KV heads, head dimension 128.
- [LinearSpec](https://arxiv.org/abs/2612.02985): relevant architectural prior art; not an off-the-shelf exact replacement for the pretrained assistant.

## Results

1. Official pinned Glimmer tokenizer and template, synthetic 24 tools / 1,524
calls: common structure draft 11 tokens; conditional on the selected tool
name median 15 tokens (range 13 to 24), 356/356 held-out variants match.
320/1476 independently encoded parameter boundaries fail to match joint
tokenization (21.7%). Never bypass target verification.
2. Causal simplified suffix replay on synthetic responses and old visible
preview excerpts: repeated synthetic raw code updates are favorable, and
JSON escaping can hurt long matching. An inline raw-text shadow is a
potential remedy only when target verification still runs. On the 119-token
novel explanation preview fixed-5 and adaptive+5 cut ideal target calls
119 to 108; long suffix modes make no proposal. No speed or quality claims
from this replay; synthetic repetition is not a real usage benchmark.
3. Compile actual pinned #33352 C++ source and run original tests. Both original
and lazily growing table version pass. For repeat-pattern 512K/min16 indexing,
42 to 16 ms and 126 to 7 MiB of private committed memory increment; uniform
random 512K goes 99 to 111 ms and incurs occasional rehashes during updates.
Do not default to lazy allocation based on repeated-only synthetic results.
This overhead is far smaller than the seconds-long model decoding bottleneck.
4. On-demand DFlash fixed-cost what-if: 24 production warm synthetic trace
requests, leave-one-case-out estimator and 16-token activation gate.
At hypothetical 2x decode speed and 1s activation, predicted summed latency
245.95 to 168.33 seconds (-31.56%), 0/24 harmed. At 3s activation, 216.33
seconds (-12.04%), 4/24 harmed. At 5s activation the conservative estimator
does not activate. These are NOT real GPU measurements or workload makespan.
Past dual-card measured cold overhead ~29 seconds; with illustrative
18.859 vs 46.31 tokens/s (different hardware/trace), that needs 923 further
tokens to recoup. Typical requests are shorter.
5. CPU mock ring 15,000 transitions across widths 1,3,8,32,2048:
accepted-position data only, rejects stale identities and epochs, rollback
with incomplete window fails closed, no donor sharing. Does not establish
numeric equality, lazy capture cost, or actual GPU activation latency.
Raw target-feature ring would require 2048*5*6656*4 = 260 MiB/sequence
before overhead; draft F16 KV window only 40 MiB, so blindly retaining all
features is not free. Capture may change the target graph. Measure it, and
do not presume that the theoretical window alone proves equivalence.

## Next falsifiable milestone

Prefer an existing cheap conversation-local suffix drafter plus on-demand
DFlash rather than inventing a new model. Compare four arms: native; suffix;
stock DFlash; deferred DFlash. Test one 8K and one 100K prefix before 400K,
with mixed actual task classes and cold/hot/rewound prefixes. For deferred
DFlash, first measure the overhead of collecting exact target taps with the
draft inactive, then populate the assistant from the minimum required
terminal window. Preserve absolute positions, accepted-token commit,
rollback coverage, and checkpoint identity; if a restored window is
incomplete, use native decoding rather than stale draft state. Compare
state/logits and greedy outputs with stock at boundaries; report reasoning
or sampling divergence if any. No deployment until output checks plus
latency pass. Initial viability gate: activation <=1s and no material
inactive-path cost, or reconsider; 3-5s activation substantially erodes
benefit on existing short warm traces. Do not assume two-card DFlash ratios
transfer to four cards.

## Reproduce

- tool_hint_oracle.py and suffix_replay.py: Python with pinned
  tokenizers==0.22.2 and jinja2==3.1.6. Public official tokenizer/template
  must match the script hashes. See script arguments.
- run_upstream_suffix_cpu.ps1: Windows MSVC local CPU compilation of pinned
  public upstream source, no GPU. See script parameters.
- python on_demand_draft_oracle.py: standard library; reads existing
  analyzed trace, saves JSON costs and mock transition result.
- JSON files contain synthetic samples, aggregated results, hashes and
  timings, not private conversation text or weights.
