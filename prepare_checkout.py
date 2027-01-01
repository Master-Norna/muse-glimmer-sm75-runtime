#!/usr/bin/env python3
"""Materialize the archived Muse source overlay into a separate clean pinned checkout."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
PIN = (ROOT / "UPSTREAM_PIN").read_text().strip()
MANIFEST = json.loads((ROOT / "provenance/source-manifest.json").read_text())

def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])

def lf(data):
    return data.replace(b"\r\n", b"\n")

def digest(data):
    return hashlib.sha256(data).hexdigest()

def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 prepare_checkout.py PATH_TO_CLEAN_PINNED_LLAMA_CPP")
    repo = Path(sys.argv[1]).resolve()
    if repo == ROOT or ROOT in repo.parents:
        raise SystemExit("Use a separate checkout, not this records repository.")
    if git(repo, "rev-parse", "HEAD").decode().strip() != PIN:
        raise SystemExit(f"Expected upstream pin {PIN}")
    if git(repo, "status", "--porcelain", "--untracked-files=normal").strip():
        raise SystemExit("Refusing to overwrite a dirty checkout.")
    updates = []
    for entry in MANIFEST["source_files"]:
        rel = entry["path"]
        target = (repo / rel).resolve()
        if repo not in target.parents or not target.is_file():
            raise SystemExit(f"Unexpected target {rel}")
        archived = (ROOT / "overlay" / rel).read_bytes()
        if digest(archived) != entry["archive_sha256"] or digest(lf(archived)) != entry["normalized_lf_sha256"]:
            raise SystemExit(f"Invalid archive source hash: {rel}")
        if lf(target.read_bytes()) != lf(git(repo, "show", f"{PIN}:{rel}")):
            raise SystemExit(f"Local upstream file changed: {rel}")
        updates.append((target, archived))
    for target, archived in updates:
        target.write_bytes(archived)
    print(f"Applied {len(updates)} archive-exact source files to {PIN}.")

if __name__ == "__main__":
    main()
