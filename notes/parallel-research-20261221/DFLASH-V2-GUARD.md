# DFlash tail V2 diagnostic
8,258 token cold synthetic request passed exact with no truncation. Zero actual skips. Guard logs types=2 type0=0; all other printed start flags match the expected path. Pinned common/common.h initializes types with NONE (enum 0), common/arg.cpp appends explicit --spec-type, common/speculative.cpp creates no implementation for NONE and maps draft-dflash to the actual drafter variant. Thus the static single-entry check rejected a legitimate solitary active drafter. V3 counts precisely one non-NONE entry and requires DFLASH or DFLASH2, preserving all other guards; no broad relaxation. V3 CPU build submitted fc-01MABH5M842ASNX8TS1QNG9WXS, no activation or speed claim yet.
Sources: https://github.com/ggml-org/llama.cpp/blob/79513e8fbb9d1d668b5d5f085789576aa077b061/common/common.h#L167
https://github.com/ggml-org/llama.cpp/blob/79513e8fbb9d1d668b5d5f085789576aa077b061/common/arg.cpp#L4332
https://github.com/ggml-org/llama.cpp/blob/79513e8fbb9d1d668b5d5f085789576aa077b061/common/speculative.cpp#L3109
V2 cleanup timer stopped after idle verification; diversified warm test launched separately on spare GPUs while V3 compiles. Production untouched.
