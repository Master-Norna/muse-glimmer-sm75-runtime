# Muse Glimmer SM75 runtime: build from the reviewable source

The [historical binary and complete patched-source archive](https://github.com/runtime-optimization-for-agents/muse-glimmer-1.5/releases/tag/muse-sm75-runtime-v0.1.0) remain available. This repository also exposes the three files changed by the deployed patch stack directly under [overlay/](overlay). The source is based on llama.cpp/ggml, not an independent engine.

## Source layout

- `UPSTREAM_PIN`: exact llama.cpp b13499 commit.
- `overlay/include/llama.h`, `overlay/src/llama-context.cpp`, `overlay/tools/server/server-context.cpp`: exact bytes from the published patched-source archive.
- `patches/`: original deployed stack and separately recorded research patches. Only the **three** named in `provenance/source-manifest.json` are the archived deployment stack; do not apply all exploratory patches.
- `runtime/build.sh`: historical SM75 CUDA build recipe, including Q4_1 FlashAttention quantization support. The deployed CUDA library used upstream CUDA sources with this build configuration; the three deployed source patches were C/C++, not new CUDA kernels.
- `upstream-notices/`: upstream MIT and relevant third-party notices; `provenance/`: source hashes and verification.

## Build

Prerequisites: Linux x86-64, appropriate NVIDIA driver, CUDA 12.8.1 toolkit, CMake, Ninja, GCC/G++, Git and Python 3.

```bash
git clone https://github.com/ggml-org/llama.cpp.git llama-muse
git -C llama-muse checkout 79513e8fbb9d1d668b5d5f085789576aa077b061
python3 prepare_checkout.py llama-muse
bash runtime/build.sh ./llama-muse ./muse-build
./muse-build/bin/llama-server --version
```

Alternatively, apply the three original patches in the listed order or extract the complete patched source archive. The helper materializes archive-exact changed files; it refuses a dirty or wrong-version checkout. The original patch sequence was checked against the pinned upstream source and produces the same three archive files. This is a source-equivalent recipe; no fresh full compiler or GPU run is claimed.

Use [runtime/README.md](runtime/README.md) for the tested four-GPU configuration, runtime switch explanations and smoke checks. Download the model separately. The historical 34.1% reduction was measured on the matched synthetic suite, not as a universal generation throughput improvement. The retired deployment is not modified by this publication.
