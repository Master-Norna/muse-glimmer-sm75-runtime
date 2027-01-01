#!/usr/bin/env bash
set -euo pipefail
if [[ $# -ne 2 ]]; then echo "Usage: $0 PATCHED_SOURCE BUILD_DIR" >&2; exit 2; fi
src="$(cd "$1" && pwd)"
[[ -f "$src/CMakeLists.txt" && -f "$src/tools/server/server-context.cpp" ]]
grep -q 'LLAMA_EXPERIMENT_BOUNDED_SWA_FORK' "$src/tools/server/server-context.cpp"
grep -q 'LLAMA_EXPERIMENT_VISION_TEXT_COMPAT' "$src/tools/server/server-context.cpp"
cmake -S "$src" -B "$2" -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=75 \
  -DGGML_NATIVE=OFF -DLLAMA_BUILD_TESTS=OFF -DGGML_CUDA_NCCL=OFF -DLLAMA_CURL=OFF \
  '-DGGML_CUDA_FA_QUANTS=q4_0-q4_0;q8_0-q8_0;f16-f16;bf16-bf16;f8_e4m3-f8_e4m3;q4_1-q4_1'
cmake --build "$2" --target llama-server --parallel "${BUILD_JOBS:-8}"
