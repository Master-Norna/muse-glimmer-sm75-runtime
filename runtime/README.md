# Muse Glimmer 1.5 SM75 runtime (historical experimental release)

This is a repack of the archived llama.cpp b13499 runtime used for the December 22, 2026 vision-capable Muse deployment. It is NOT a new model or independent engine.

- Linux x86-64 / Ubuntu 22.04 build, CUDA 12.8.1, NVIDIA compute capability 7.5. The tested topology was four 22 GiB RTX 2080 Ti cards. Other OS, GPU, CUDA and memory configurations are unverified.
- Model: original [Muse Glimmer 1.5 30B INT4 Q4_K GGUF](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF). Download the model and optional projector separately under their own licenses.
- Binary is assembled from the original pinned base runtime with the exact three archived overlays (llama core, server implementation, Q4_1-capable CUDA library). No proprietary NVIDIA libraries, model weights, private gateway, deployment configuration or real traffic logs are distributed.
- Get the binary and full patched upstream source from the [GitHub release](https://github.com/Master-Norna/muse-glimmer-records/releases/tag/muse-sm75-runtime-v0.1.0). Check the accompanying SHA256SUMS before extraction.
- The original binary components were used in the validated December deployment. This redistribution is statically checked for ELF dependency closure, archive integrity and matching component hashes; it has NOT been newly executed or GPU-benchmarked on another system. Experimental, as-is.

## Run

Install NVIDIA's driver and a compatible CUDA 12.8 runtime (libcudart, libcublas, libcublasLt) separately. System libraries such as glibc, libstdc++, libgcc, libgomp are required. If CUDA is not found by the loader, add its lib64 directory to LD_LIBRARY_PATH.

```bash
sha256sum -c SHA256SUMS
tar -xzf muse-glimmer-sm75-ubuntu22-x86_64-cuda12.8.tar.gz
cd muse-glimmer-sm75
sha256sum -c SHA256SUMS
./run.sh --version
# Check dependency availability before model loading:
LD_LIBRARY_PATH="$PWD/lib:${LD_LIBRARY_PATH:-}" ldd ./llama-server
```

Example for the tested four-GPU layout; adjust ctx-size, parallel and tensor split only if memory permits. Ordinary text-only requests:

```bash
export CUDA_VISIBLE_DEVICES=0,1,2,3
export LLAMA_EXPERIMENT_BOUNDED_SWA_FORK=1
export LLAMA_EXPERIMENT_UNIFIED_MIXED_QOS=1
export LLAMA_EXPERIMENT_ADMISSION_SHADOW=1
./run.sh --host 127.0.0.1 --port 8080 \
  --model /path/to/Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf \
  --ctx-size 524288 --parallel 4 --kv-unified --no-kv-unified-preempt \
  --cache-ram 0 --ctx-checkpoints 32 --split-mode layer --tensor-split 1,1,1,1 \
  -ngl 999 --fit off --flash-attn on --cache-type-k f16 --cache-type-v f16 \
  --no-context-shift --no-webui --jinja --reasoning-effort low --metrics
```

For the historical vision-enabled configuration, add `--mmproj /path/to/mmproj.gguf`, set `LLAMA_EXPERIMENT_VISION_TEXT_COMPAT=1`, and use the desired reasoning setting. Text-only sharing has a guarded fallback; media-bearing tasks stay exclusive. All experiment variables are presence checks: unset to disable, not set to 0. Do not expose the example server directly to an untrusted network. 524288 is total pool capacity, not 524288 guaranteed per slot. A separate gateway provided production admission and media exclusivity; it is intentionally not part of this archive. For concurrent image traffic or hard aggregate admission limits, use an external service controller.

Check `curl -fsS http://127.0.0.1:8080/health` and `curl -fsS http://127.0.0.1:8080/v1/models`. Use the existing synthetic harnesses for controlled comparisons; do not assume all workloads speed up.

## Build from source

The release source archive is the complete tracked upstream b13499 source at commit `79513e8fbb9d1d668b5d5f085789576aa077b061` plus the following three patches, in order:
1. combined-guards-unified-qos-v0-b13499.patch
2. admission-global-shadow-b13499.patch
3. vision-text-compat-b13499.patch

All three public Git blobs exactly match the original build's recorded SHA-256 and were applied successfully to the pinned tree without whitespace overrides. The source archive retains upstream licenses. Build with Linux, CUDA 12.8.1, CMake, Ninja, GCC/G++, and Git. From this records repository run:

```bash
tar -xzf muse-glimmer-sm75-patched-source-b13499.tar.gz
bash runtime/build.sh ./muse-glimmer-sm75-source ./muse-build
./muse-build/bin/llama-server --version
```

The script builds the source and CUDA Q4_1 variant together (historically compiled as overlays). It is a source-equivalent recipe, not a claim of byte-identical compiler output or a fresh successful build. Use the release binary for the archived compiled artifacts; see `component-manifest.json`.

The unchanged historical measurements are in the repository README. The 34.1% result is from a synthetic four-GPU matched suite, not all workloads or a universal decode speedup. The vision candidate was separately tested; the package contains neither later exploratory overlays nor the retired private admission gateway.

## Licensing

Original llama.cpp / ggml and patches use the applicable upstream MIT terms; the source archive includes upstream and third-party notices. Benchmark records remain under the stated dataset terms (CC BY 4.0). The binary archive includes upstream notices. No model or NVIDIA runtime redistribution is included.
