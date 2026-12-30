# V3 capacity admission shadow trace replay

No new GPU job. Replayed already-completed v3 native global + SWA find_slot logs using actual copy timestamp 1797882598.151013, explicit prompt counts, and finite output budgets (2048 plus boundary cell).

| Pool observation | Phase | Samples | Peak used | Nominal accounting bound | Raw observations above bound |
|---|---|---:|---:|---:|---:|
| Global physical occupied | Before copy | 640 | 327168 | 411616 | 0 |
| Global physical occupied | After verified copy | 2855 | 494395 | 495574 | 0 |
| SWA raw occupied | Before copy | 640 | 8704 | 2560 | 634 |
| SWA raw occupied | After verified copy | 2855 | 8704 | 4608 | 2855 |

Global result matches conservative budget in this one known successful trace. Before copy reserve only A; after copy count P once, then both private tails and output allowances. This is retrospective trace validation, not a live atomic ledger or proof on unseen arrivals.

The SWA discrepancy is important: native raw used saturates the full SWA pool even before B's fork, despite successful allocation and no retry. It cannot establish live ownership pressure or invalidate the window bound by itself. The next observation must distinguish raw allocated/stale metadata from currently unreclaimable cells under **all** owners and candidate next positions. Do not use raw SWA used directly as an admission scalar; do not deploy a gate based on this incomplete metric. Keep native allocator as authority.

Files: replay_glimmer_capacity_v3_admission.py, glimmer-unified-qos-capacity-v3-989626-swa-evidence.log, existing global evidence and v3 JSONL.
