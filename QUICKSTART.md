# Quickstart: a local OpenAI-compatible runtime

This is a model-specialized deployment profile of the Nor.na Inference Runtime Series. The goal is to exchange tedious model flags, downloads, checks and start commands for a small, inspectable launcher, not to hide experimental status.

## Prerequisites

- Linux x86-64, security-patched Python 3.10+ (tarfile data filter required for the archived Muse binary), NVIDIA driver, four RTX 2080 Ti-class SM75 cards with 22 GiB each available. The doctor conservatively requires at least 21,500 MiB total and 20,000 MiB free on each selected card. That is a preflight threshold, not an OOM guarantee.
- Muse: compatible CUDA 12.8 runtime (cuBLAS, cuBLASLt, cudart), standard Linux shared libraries, coreutils. Nano source preview: CUDA 12.8 toolkit, GCC/G++ 11, Git, CMake, Ninja and Python venv/pip. Install these separately; no sudo, drivers or system startup changes are performed.
- Separate official model weight license applies. No model files or proprietary NVIDIA runtime libraries are redistributed.
- Disk: model bytes + runtime/build space. Use `--state-dir /large/disk/norna-runtime` to store artifacts separately. The launcher checks free disk before download but build disk requirements can vary.

## Commands

```bash
python3 quickstart.py plan
python3 quickstart.py doctor
```

`plan` is offline and does not write, download, probe GPUs or start a process. `doctor` performs a local read-only hardware/dependency preflight.

For an existing verified GGUF, run the appropriate README command with `--model /path/to/model.gguf`. To explicitly download the pinned model, use `--download-model --accept-model-license` after reviewing the linked license. `--verify` forces a full SHA-256 digest again; by default an unchanged previously verified file uses a local stat receipt. Downloads resume if the server accepts the exact byte range and never accept wrong length or SHA-256.

`--gpus 0,1,2,3` selects distinct GPU indices; default chooses four eligible devices. This uses GPU UUIDs for CUDA_VISIBLE_DEVICES, and repeats preflight before starting. `--port` adjusts the local API; Nano also has `--worker-port` and `--build-jobs`. The launcher will not kill an existing process to make space or claim an unverified topology is supported.

The launcher checks both /health and /v1/models, prints the local API URL, and keeps runtime logs in its own state directory. Use `--chat` for a simple foreground chat in the same terminal. Exit with /exit in chat or Ctrl+C; only the launcher-owned server processes are stopped. The API listens on loopback only and does not open firewall ports or create persistent services. Configure the model ID returned by /v1/models in your own OpenAI-compatible client; use a dummy API key only if your client requires it for a local endpoint.

## Availability boundary

Muse automatically retrieves the SHA-pinned historical binary; no new compilation required. Nano requires explicit `--allow-source-preview`: the standalone source integration has not yet passed fresh end-to-end GPU validation, so it builds a pinned candidate and runs its CPU ledger test before any model process starts. Its gateway is text-only in this public source preview. If compilation or startup fails, keep the logs and report hardware, exact versions, flags and error without sharing credentials or private model traffic. Neither README nor this launcher claims certified Windows, other GPU architectures, or all clients. A GPU-validated prebuilt Nano artifact and independent multi-architecture tests are separate release gates.

## Test status

Run `python3 -B -m unittest test_quickstart -q`. These offline tests cover hardware selection, model/asset integrity, resume, malicious archive path rejection, readiness, source-preview gating, no-side-effect planning, and owned process cleanup using mocks. They do not imply that the new launcher has been executed on a second four-card GPU host. Historical runtime performance evidence remains separate.
