# ROFA — Runtime Optimization for Agents

Model-specialized inference and serving optimizations for real workloads under constrained hardware. The goal is usable latency, throughput and memory behavior for self-hosted applications; the series is not a single universal inference engine. Reuse proven upstream work whenever it solves the problem, and publish improvements with evidence that lets other engineers reproduce or challenge them.

## Project index

| Project | Environment | Optimization measured | Target workload | Availability |
| --- | --- | --- | --- | --- |
| [Muse Glimmer SM75 runtime](https://github.com/runtime-optimization-for-agents/muse-glimmer-1.5) | 2 or 4 × RTX 2080 Ti 22 GiB, SM75, no P2P; official Q4_K GGUF, F16 KV | 36.8% / 34.1% shorter synthetic suite versus stock on 2 / 4 cards; 4-card changed-history pair 127.70 → 50.46 s | Bounded sliding-window prefix sharing, branching and interactive short requests alongside long prefill | Historical source and binary preview; [records](https://huggingface.co/datasets/Master-Norna/muse-glimmer-records) |
| [Nano SM75 runtime](https://github.com/runtime-optimization-for-agents/mistral-5-nano) | 4 × RTX 2080 Ti 22 GiB, SM75, no P2P; original MXFP4 GGUF | 146,987-token revised request 104.64 → 4.55 s vs tested Strata PP4; cold+revisit 209.89 → 165.38 s | Multi-session long-context agent history retention, cache-aware admission and scheduling | Production-derived source preview; [records](https://huggingface.co/datasets/Master-Norna/nano-sm75-longtask-records) |
| [Qwen4-35B-A3B](https://github.com/runtime-optimization-for-agents/qwen4-35b-a3b) | Windows RTX 4060 Laptop 8 GiB, 32GB RAM, i9-13900HX; official Q4_K_M, Q8/Q8 KV | 262,891 actual prompt tokens at 20.46 tok/s, warm append 1.17 s; combined 256K cold TTFT 289.53 to 218.91 s | Single-stream long-context agent on consumer hardware, CPU/GPU/RAM co-placement | Windows source preview; adaptive configuration under development |

These are different models and metrics, not a cross-model speed ranking. See each project's matched comparison and hardware/weight/cache conditions. New projects are indexed when reproducible evidence is ready.

## Repository format

Every project's first screen describes three dimensions, in searchable text rather than images:

1. **Environment:** model/checkpoint and precision, GPU generation and actual usable memory, card count, interconnect, relevant CPU/RAM/OS/backend settings.
2. **Optimization achieved:** absolute baseline and optimized values, improvement ratio if appropriate, workload, metric definition, and reference to the evidence.
3. **Optimization focus:** practical target workload, such as low-VRAM local use, interleaved agent histories, tool continuity, responsiveness, decode throughput or power. A specific constraint matters more than a vague claim of acceleration.

The rest of the README follows a common order: matched results, actual deployment or acceptance evidence if available, community implementations and comparative context, how to reproduce, architecture/limitations, and contribution links. Preserve negative/control results in the appropriate section without obscuring the useful scenario. Published measurements from other teams are clearly labeled as such; different weights, quantization, topology, context/output limits, decoding or timing definitions are not treated as equal-condition results.

### One-command onboarding

A series project should expose the official model's full commercial/search name and exact checkpoint identifier in its README headline and repository metadata (including useful agent/prefix-cache keywords). Put the user problem, measured absolute improvement and clear best-fit workload before detailed methodology. Provide an obvious local quickstart with read-only preflight, pinned artifact/model, explicit separate weight-license acceptance, resumable verified downloads, safe default settings, local API readiness, and owned-process shutdown. Source previews and historical binaries must remain visibly distinguished; broad GPU compatibility is claimed only when validated. See [Quickstart](QUICKSTART.md) for the shared launcher convention.

### Source and reproducibility

Use a stable, searchable model-name repository slug within the ROFA organization, descriptive tags, and an upstream pin, `overlay/` or independently buildable source, `patches/` where applicable, `BUILD.md`, `provenance/`, licenses, and checksums. Separate real release binaries from source previews and historical experimental artifacts. Keep raw private histories, credentials, machine-specific secrets, unlicensed binaries and model weights out of the public repository. Preserve upstream attribution; model weights have separate conditions.

Publish synthetic fixtures, harnesses and measured records separately on HF when useful. A run should record exact model and engine hashes, effective available VRAM and RAM, cold/warm/edited/alternating histories, explicit output budget, per-request TTFT (first streamed delta and visible text distinguished), prefill/decode, cache/fresh tokens, end-to-end latency, output/correctness checks, peak memory, and repetitions/order where feasible. A controlled synthetic result is a useful probe but not proof of a real-agent task speedup.

## Contributing comparable results

Independent reproductions, better baselines, failed cases and patches are welcome. Please include model revision/format, GPU and usable VRAM, CPU/RAM, topology, engine commit/flags, prompt/history length, output length, measurement method and a repeatable input or harness. For limited-memory or multi-session claims, include offload/cache residency and the result when the working set exceeds capacity. Open an issue on the relevant model repository. If your engine already achieves the same result or does better, that is useful evidence too.

## Engineering workflow

Search published papers **and** available implementations before starting new work. Pin versions, test the strongest relevant existing baseline on the actual target hardware when feasible, isolate modifications, and prefer an existing engine over duplicating it when it delivers the intended experience. Revisit the frontier at major design changes and before public release. Engineering value is measured by reproducible improvement for a user, not solely novelty or an operator microbenchmark.
