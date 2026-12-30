# SWA observation-only matched SM75 smoke: PASS

Same pinned core and server-impl SHA on two spare 2080 Ti, independent process per arm. Both actual 24,786-token prompts, 19,805 shared rows, matched token IDs and exact distinct retrieval + grammar padding. Output SHA and stop matched in both arms including 198-token smoke. Both ARM_EXIT0, entire run finished 06:46:26, own services and timer inactive, original production active.

OFF logged no census. ON logged 14 samples; empty + reclaimable_nonempty + protected equaled size in all. Six mature samples had no empty rows but positive reclaimable rows. Example 8704=0+4610+4094; allocator found placements. This confirms raw full SWA is not the same as no usable cells. It is a sampled pre-placement observation, including earlier tentative allocations, not a committed decode or an admission gate. One matched pair does not quantify observer overhead, predict unseen placement success, or establish rollout safety.

Initial smaller-plan attempt preserved separately: v3 planner required aggregate input exceed global pool; wrapper v2 instead checks this deliberately small workload fits without sharing. Both original and corrected scopes remain separately archived. No product or production changes.
