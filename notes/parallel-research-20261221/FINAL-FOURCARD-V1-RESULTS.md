# Final four-card 4-slot matched native vs combined results (2026-12-22 12:35)

Four RTX 2080 Ti; pinned official Q4_K weights, F16 unified aggregate 524288, four slots, equal layer split, no draft/vision/context shift/automatic preemption, low reasoning, same q41 CUDA backend. Independently running native stock server/core vs combined bounded SWA exact sharing + unified mixed QoS + global admission observation (not enforcement). Fixed native→combined order. Same synthetic 15-pair Agent trace and 3x4 mixed groups. No production prompts. Both arms finished, 42/42 correct each. Original production restored 12:33:06 (READY exact stop), experiment units inactive. Dual counterpart started 12:34:51 on GPU2/3 after original production restored; not yet results.

| Metric | native four | combined four | change |
|---|---:|---:|---:|
| Agent trace: sum 15 pair makespans (s) |523.953|295.832|-43.54%|
| cold pair (s)|126.549|51.494|-59.31%|
| 12 warm pairs sum (s)|139.678|141.268|+1.14%|
| warm per-request predicted tok/s median |19.070|18.859|-1.11%|
| warm completion token sum |4159|4264|+2.52%|
| rewind (s)|127.703|50.464|-60.48%|
| replay (s)|130.023|52.607|-59.54%|
| trace input cache token sum|2098135|2348197|+250062|
| mixed sum 3 group makespans (s)|290.917|241.181|-17.10%|
| shared1 group (s)|102.650|71.561|-30.29%|
| unrelated group (s)|87.346|99.671|+14.11%|
| shared2 group (s)|100.921|69.949|-30.69%|
| trace + mixed sums (s)|814.870|537.013|-34.10% (1.52x)|

D short request (wall excludes arrival offset):

| case | first reasoning native/combined (s) | first visible native/combined | wall native/combined |
|---|---:|---:|---:|
| shared1 |83.260 /2.019|90.110 /18.998|90.645 /21.584|
| unrelated |68.422 /2.004|74.803 /17.789|75.333 /20.108|
| shared2 |81.627 /1.819|88.338 /18.337|88.910 /20.973|

42/42 corresponding answer SHA match, reasoning SHA 29/42 match (22/30 trace;7/12 mixed). Combined journal shows 5 exact copies; 42/42 admission fit observations, 0 deny, no allocator-error marker; not a general guarantee. Timing of long mixed warm decode must not be mistaken for uncontended per-token throughput. Primary benefit is avoiding recomputation and breaking prefill queue blocking; warm trace barely changed and unrelated group is slower. Not a claimed universal optimization. Same 2x2 matrix dual test remains pending. Original fourcard baseline plus combined ran 12:09–12:32 including setup; exact restore was 12:33:06. Raw files retained with this note.
