#!/usr/bin/env python3
"""Nor.na runtime series: pinned, local-only deployment entry point (preview).
Stdlib only. No root, driver changes, global packages, or detached services.
"""
import argparse, csv, hashlib, json, os, pathlib, platform, re, shutil, signal
import socket, subprocess, sys, tarfile, tempfile, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
PROFILE = json.loads((ROOT / "quickstart-profile.json").read_text(encoding="utf-8"))
def say(s): print(s, flush=True)
def fail(s): raise RuntimeError(s)
def sha256(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for data in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(data)
    return h.hexdigest()
def identity(p):
    s = p.stat()
    return [str(p.resolve()), s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns]
def verify(p, spec, receipt=None, force=False):
    if not p.is_file() or p.stat().st_size != spec["size"]:
        fail(f"Missing file or wrong size: {p}\nExpected {spec['size']:,} bytes.")
    before = identity(p)
    if receipt and receipt.exists() and not force:
        try:
            if json.loads(receipt.read_text()) == [before, spec["sha256"]]:
                say(f"Previously verified, unchanged: {p.name}")
                return p
        except (OSError, ValueError): pass
    say(f"Verifying SHA-256: {p.name} ({spec['size']/1e9:.2f} GB)")
    if sha256(p) != spec["sha256"] or identity(p) != before:
        fail(f"SHA-256 mismatch or file changed during verification: {p}")
    if receipt:
        receipt.write_text(json.dumps([before, spec["sha256"]]), encoding="utf-8")
    return p
def fetch(spec, p, receipt=None, force=False):
    """Resume only a controlled .part file, check Content-Range and final SHA."""
    if p.exists():
        return verify(p, spec, receipt, force)
    p.parent.mkdir(parents=True, exist_ok=True)
    part = p.with_name(p.name + ".part")
    if part.is_symlink(): fail("Refusing symlink at download staging path")
    n = part.stat().st_size if part.exists() else 0
    total = spec["size"]
    if n > total: fail(f"Oversized partial download: {part}")
    if shutil.disk_usage(p.parent).free < max(0, total-n) + 512*1024**2:
        fail(f"Not enough disk space for {p.name}; choose --state-dir.")
    if n < total:
        hdr = {"User-Agent": "Norna-runtime-quickstart/1"}
        if n: hdr["Range"] = f"bytes={n}-"
        say(f"Downloading {p.name} ({total/1e9:.2f} GB), existing partial {n/1e9:.2f} GB.")
        with urllib.request.urlopen(urllib.request.Request(spec["url"], headers=hdr), timeout=60) as r:
            if n and r.status == 206:
                expected = f"bytes {n}-{total-1}/{total}"
                if r.headers.get("Content-Range") != expected: fail("Unexpected range response")
                mode = "ab"
            elif r.status == 200:
                n = 0; mode = "wb"
            else: fail(f"Unexpected download status {r.status}")
            last = time.monotonic()
            with part.open(mode) as out:
                while True:
                    b = r.read(1024*1024)
                    if not b: break
                    n += len(b)
                    if n > total: fail("Download exceeds known size")
                    out.write(b)
                    if time.monotonic() - last > 15:
                        say(f"  {n/1e9:.2f}/{total/1e9:.2f} GB"); last=time.monotonic()
    verify(part, spec, force=True)
    if p.exists(): fail("Download destination appeared concurrently")
    part.rename(p)
    if receipt: receipt.write_text(json.dumps([identity(p), spec["sha256"]]), encoding="utf-8")
    return p
def parse_gpus(text):
    out = []
    for row in csv.reader(text.splitlines(), skipinitialspace=True):
        if len(row) != 6: fail("Unexpected nvidia-smi response")
        index, uuid, name, cap, total, free = [s.strip() for s in row]
        if not index.isdigit() or not re.fullmatch(r"GPU-[0-9A-Fa-f-]+", uuid):
            fail("Invalid GPU identity")
        out.append(dict(index=index, uuid=uuid, name=name, cap=cap,
                        total=int(total), free=int(free)))
    return out
def choose_gpus(gpus, requested=None):
    def eligible(g):
        return g["cap"] == "7.5" and g["total"] >= 21500 and g["free"] >= 20000
    if requested:
        ids = requested.split(",")
        if len(ids) != PROFILE["gpus"] or len(set(ids)) != len(ids):
            fail(f"Use {PROFILE['gpus']} distinct GPU indices")
        by_id = {g["index"]:g for g in gpus}
        selected = [by_id.get(i) for i in ids]
        if any(g is None or not eligible(g) for g in selected):
            fail("Selected GPUs do not meet the SM75 / free-memory preflight")
    else:
        selected = [g for g in gpus if eligible(g)][:PROFILE["gpus"]]
        if len(selected) != PROFILE["gpus"]:
            fail(f"Need {PROFILE['gpus']} SM75 GPUs, each >=21,500 MiB total and >=20,000 MiB free. This is not a universal hardware installer.")
    return selected
def host_gate():
    if platform.system() != "Linux" or platform.machine().lower() not in ("x86_64","amd64"):
        fail("This published profile targets Linux x86_64. Windows, WSL and other hardware are unvalidated.")
    if sys.version_info < (3,10):
        fail("Python 3.10+ is required.")
def doctor(requested):
    host_gate()
    required = ["nvidia-smi", "ldd", "sha256sum"] + (["git","cmake","ninja","gcc","g++","nvcc"] if PROFILE["kind"]=="source-preview" else [])
    missing=[x for x in required if not shutil.which(x)]
    if missing: fail("Missing prerequisites (install separately; no automatic sudo): "+", ".join(missing))
    raw=subprocess.check_output(["nvidia-smi","--query-gpu=index,uuid,name,compute_cap,memory.total,memory.free","--format=csv,noheader,nounits"],text=True,timeout=15)
    gpus=parse_gpus(raw)
    for g in gpus: say(f"GPU {g['index']}: {g['name']} SM{g['cap']} {g['free']}/{g['total']} MiB free")
    selected=choose_gpus(gpus, requested)
    say("Selected GPU indices: "+",".join(g["index"] for g in selected))
    if PROFILE["kind"]=="source-preview":
        nvcc=subprocess.check_output(["nvcc","--version"],text=True,timeout=15)
        if "release 12.8" not in nvcc: fail("Source profile expects CUDA 12.8 toolkit; other versions unverified.")
        gcc=subprocess.check_output(["g++","-dumpfullversion"],text=True,timeout=15).strip()
        if not gcc.startswith("11."): fail("Nano source profile expects GCC/G++ 11.")
    else:
        say("Archived binary also requires driver and CUDA 12.8 runtime libraries; ldd is checked after extraction.")
    return selected
def check_port(p):
    if not 1024 <= p <= 65535: fail("Port must be 1024..65535")
    with socket.socket() as s:
        try: s.bind(("127.0.0.1", p))
        except OSError: fail(f"Local API port {p} unavailable. Select --port or --worker-port; no existing process is stopped.")
def proc_env(selected):
    env={k:v for k,v in os.environ.items() if not k.startswith(("LLAMA_EXPERIMENT_","LLAMA_ARG_"))}
    env["CUDA_VISIBLE_DEVICES"]=",".join(g["uuid"] for g in selected)
    env["CUDA_DEVICE_ORDER"]="PCI_BUS_ID"
    env.update(PROFILE["runtime_env"])
    return env
def enrich_ld(env, directory):
    env=env.copy()
    paths=[str(directory)]
    if env.get("CUDA_HOME"): paths.append(str(pathlib.Path(env["CUDA_HOME"])/"lib64"))
    if pathlib.Path("/usr/local/cuda-12.8/lib64").is_dir(): paths.append("/usr/local/cuda-12.8/lib64")
    if pathlib.Path("/usr/local/cuda/lib64").is_dir(): paths.append("/usr/local/cuda/lib64")
    if env.get("LD_LIBRARY_PATH"): paths.append(env["LD_LIBRARY_PATH"])
    env["LD_LIBRARY_PATH"]=":".join(paths)
    return env
def command(args, **kwargs):
    say("+ "+" ".join(map(str,args)))
    subprocess.run([str(x) for x in args], check=True, **kwargs)
def check_deps(exe, env):
    r=subprocess.run(["ldd",str(exe)],env=env,text=True,capture_output=True)
    if r.returncode or "not found" in r.stdout or "not found" in r.stderr:
        fail("Missing runtime libraries; install compatible CUDA 12.8 runtime or set CUDA_HOME/LD_LIBRARY_PATH.\n"+r.stdout+r.stderr)
def extract_archive(archive, dest):
    if not hasattr(tarfile,"data_filter"):
        fail("Python tarfile lacks safe data filter; update to a security-patched Python 3.10+ or Python 3.12+.")
    stage=pathlib.Path(tempfile.mkdtemp(prefix="extract-",dir=dest.parent))
    try:
        with tarfile.open(archive,"r:gz") as tf:
            tf.extractall(stage,filter="data")
        root=stage/"muse-glimmer-sm75"
        if not root.is_dir() or not (root/"llama-server").is_file():fail("Wrong archive layout")
        if dest.exists():fail("Runtime destination already exists")
        root.rename(dest)
    finally: shutil.rmtree(stage)
def muse_runtime(state,env):
    spec=PROFILE["archive"]; archive=fetch(spec,state/"downloads"/spec["name"])
    dest=state/("muse-runtime-"+spec["sha256"][:12])
    if not dest.exists(): extract_archive(archive,dest)
    command(["sha256sum","-c","SHA256SUMS"],cwd=dest)
    env=enrich_ld(env,dest/"lib")
    exe=dest/"llama-server"
    for candidate in [exe,dest/"lib"/"libggml-cuda.so.1.3.0"]:
        check_deps(candidate,env)
    command([exe,"--version"],env=env)
    return exe,env
def nano_runtime(state,env,jobs):
    patch=ROOT/"patches"/"runtime-overlay.patch"
    pin=(ROOT/"UPSTREAM_PIN").read_text().strip()
    key=hashlib.sha256((pin+sha256(patch)+sha256(ROOT/"portable"/"portable.cmake")).encode()).hexdigest()[:16]
    dest=state/f"nano-{key}"; dest.mkdir(exist_ok=True)
    src=dest/"source"; build=dest/"build"
    if not src.exists():
        stage=pathlib.Path(tempfile.mkdtemp(prefix="source-",dir=dest))
        try:
            command(["git","init",stage])
            command(["git","-C",stage,"fetch","--depth","1","https://github.com/ggml-org/llama.cpp.git",pin])
            command(["git","-C",stage,"checkout","--detach","FETCH_HEAD"])
            command([sys.executable,ROOT/"prepare_checkout.py",stage])
            if src.exists():fail("Source destination appeared concurrently")
            stage.rename(src)
        finally:
            if stage.exists():shutil.rmtree(stage)
    flags=PROFILE["cmake"]
    command(["cmake","-S",src,"-B",build,"-G","Ninja",*flags])
    command(["cmake","--build",build,"--target","nano_slot_ledger_test","nano_production","--parallel",str(jobs)])
    command([build/"bin"/"nano_slot_ledger_test"])
    env=enrich_ld(env,build/"bin");exe=build/"bin"/"nano_production"
    check_deps(exe,env)
    venv=dest/"gateway-venv"; py=venv/"bin"/"python"
    if not py.exists():command([sys.executable,"-m","venv",venv])
    req=ROOT/"gateway"/"requirements.txt"; receipt=venv/"requirements.sha256"
    if not receipt.exists() or receipt.read_text().strip()!=sha256(req):
        command([py,"-m","pip","install","--disable-pip-version-check","-r",req])
        receipt.write_text(sha256(req),encoding="utf-8")
    return exe,env,py
def muse_args(exe,model,port):
    return [str(exe),"--host","127.0.0.1","--port",str(port),"--model",str(model),*PROFILE["args"]]
def open_health(port,path="/health"):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}",timeout=2) as r:
            data=json.load(r)
            return r.status==200 and isinstance(data,dict) and (data.get("status")=="ok" if path=="/health" else bool(data.get("data") and data["data"][0].get("id")))
    except Exception:return False
def wait_ready(procs,port,deadline):
    while time.monotonic()<deadline:
        if any(p.poll() is not None for p in procs):fail("A runtime process stopped before health check; inspect logs.")
        if open_health(port) and open_health(port,"/v1/models"):return
        time.sleep(1)
    fail("Runtime readiness timeout; inspect logs.")
def stop_owned(p):
    if p.poll() is None:
        try: p.terminate();p.wait(timeout=15)
        except subprocess.TimeoutExpired: p.kill();p.wait(timeout=5)
def terminal_chat(port):
    # Local, text-only, standard API. No transcript files or remote calls.
    base=f"http://127.0.0.1:{port}/v1"
    with urllib.request.urlopen(base+"/models",timeout=10) as r: model=json.load(r)["data"][0]["id"]
    messages=[]
    say("Local chat: /exit to stop, /reset to clear this conversation.")
    while True:
        try: user=input("You: ").strip()
        except EOFError:return
        if not user:continue
        if user=="/exit":return
        if user=="/reset":messages.clear();continue
        messages.append({"role":"user","content":user})
        request=urllib.request.Request(base+"/chat/completions",data=json.dumps({"model":model,"messages":messages,"stream":True,"max_tokens":2048}).encode(),headers={"Content-Type":"application/json"})
        chunks=[]; print("Assistant: ",end="",flush=True)
        try:
            with urllib.request.urlopen(request,timeout=600) as r:
                for line in r:
                    if not line.startswith(b"data:"):continue
                    line=line[5:].strip()
                    if line==b"[DONE]":break
                    x=json.loads(line)
                    if x.get("error"):fail(str(x["error"]))
                    for choice in x.get("choices",[]):
                        word=choice.get("delta",{}).get("content")
                        if isinstance(word,str):chunks.append(word);print(word,end="",flush=True)
            print()
            if not chunks:fail("No visible content returned.")
            messages.append({"role":"assistant","content":"".join(chunks)})
        except (RuntimeError,OSError,ValueError) as e:
            print();say(f"Chat request failed: {e}");messages.pop()
def run_servers(state,exe,env,model,port,worker,py=None,chat=False):
    logs=state/"logs";logs.mkdir(exist_ok=True)
    stamp=time.strftime("%Y%m%d-%H%M%S")
    procs=[]; handles=[]
    def launch(name,cmd,childenv):
        log=logs/f"{stamp}-{name}.log"; out=log.open("xb");handles.append(out)
        say(f"Starting {name}; log: {log}")
        p=subprocess.Popen(cmd,env=childenv,stdout=out,stderr=subprocess.STDOUT,start_new_session=True)
        procs.append(p);return p
    try:
        check_port(port)
        if py:
            check_port(worker)
            launch("worker",[str(exe),str(model),str(worker)],env)
            wait_ready(procs,worker,time.monotonic()+900)
            genv=env.copy();genv.update(GLIMMER_UPSTREAM=f"http://127.0.0.1:{worker}",GLIMMER_GATEWAY_PORT=str(port))
            launch("gateway",[str(py),str(ROOT/"gateway"/"gateway.py")],genv)
        else: launch("server",muse_args(exe,model,port),env)
        wait_ready(procs,port,time.monotonic()+900)
        say(f"Ready: http://127.0.0.1:{port}/v1  (OpenAI-compatible, local only; use /v1/models for ID)")
        say("Press Ctrl+C to stop only this launch's processes.")
        if chat:
            terminal_chat(port);return
        while all(p.poll() is None for p in procs):time.sleep(1)
        fail("Runtime process exited; inspect logs.")
    finally:
        for p in reversed(procs):stop_owned(p)
        for h in handles:h.close()
def plan(args,state):
    spec=PROFILE["model"]
    return dict(profile=PROFILE["id"],availability=PROFILE["kind"],target="Linux x86_64, 4x SM75 22 GiB",model={k:spec[k] for k in ("name","size","sha256","url","license_url")},
                runtime=PROFILE.get("archive",{"upstream":(ROOT/"UPSTREAM_PIN").read_text().strip(),"cmake":PROFILE.get("cmake")}),
                state_dir=str(state),api=f"http://127.0.0.1:{args.port}/v1",worker=args.worker_port if PROFILE["kind"]=="source-preview" else None,
                args=PROFILE.get("args"),requires_source_preview=PROFILE["kind"]=="source-preview",
                notes="Plan only. No downloads, hardware probes, file writes, builds or process launch.")
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["doctor","plan","start"])
    p.add_argument("--state-dir",type=pathlib.Path,default=pathlib.Path.home()/".cache"/"norna-runtime"/PROFILE["id"])
    p.add_argument("--model",type=pathlib.Path)
    p.add_argument("--download-model",action="store_true")
    p.add_argument("--accept-model-license",action="store_true")
    p.add_argument("--allow-source-preview",action="store_true")
    p.add_argument("--verify",action="store_true")
    p.add_argument("--chat",action="store_true",help="Try a local terminal chat after server readiness.")
    p.add_argument("--gpus",help="Four comma-separated NVIDIA GPU indices. Default auto-selects eligible GPUs.")
    p.add_argument("--port",type=int,default=18061 if PROFILE["kind"]=="source-preview" else 8080)
    p.add_argument("--worker-port",type=int,default=18060)
    p.add_argument("--build-jobs",type=int,default=4,choices=range(1,9))
    args=p.parse_args(argv); state=args.state_dir.expanduser().resolve()
    lock=None
    try:
        if args.action=="plan":say(json.dumps(plan(args,state),indent=2));return 0
        if args.action=="start":
            if PROFILE["kind"]=="source-preview" and not args.allow_source_preview:
                fail("Nano is an unverified standalone source preview, not a ready-to-run binary. Read BUILD.md; pass --allow-source-preview to try the build.")
            if args.model and args.download_model:fail("Choose --model or --download-model, not both.")
            if not args.model and not (args.download_model and args.accept_model_license):
                fail("Provide --model PATH, or review model license then pass --download-model --accept-model-license.")
            if args.port == args.worker_port and PROFILE["kind"]=="source-preview":fail("Gateway and worker need different ports")
        selected=doctor(args.gpus)
        if args.action=="doctor":return 0
        check_port(args.port)
        if PROFILE["kind"]=="source-preview":check_port(args.worker_port)
        state.mkdir(parents=True,exist_ok=True)
        # One launcher per state directory; never stop another owner.
        import fcntl
        lock=(state/".launch.lock").open("a")
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:fail("Another launcher is using this state directory.")
        spec=PROFILE["model"]; receipt=state/"model-receipt.json"
        model=verify(args.model.expanduser().resolve(),spec,receipt,force=args.verify) if args.model else fetch(spec,state/"models"/spec["name"],receipt,args.verify)
        env=proc_env(selected)
        if PROFILE["kind"]=="source-preview":
            exe,env,py=nano_runtime(state,env,args.build_jobs)
        else:
            exe,env=muse_runtime(state,env);py=None
        # Hardware availability may have changed during the build/download.
        selected2=doctor(",".join(g["index"] for g in selected))
        if [g["uuid"] for g in selected2]!=[g["uuid"] for g in selected]:fail("GPU identity changed; rerun doctor.")
        run_servers(state,exe,env,model,args.port,args.worker_port,py,args.chat)
    except KeyboardInterrupt:
        say("Stopped."); return 130
    except (RuntimeError,OSError,ValueError,subprocess.SubprocessError) as e:
        say(f"ERROR: {e}"); return 1
    finally:
        if lock:lock.close()
    return 0
if __name__=="__main__":
    signal.signal(signal.SIGTERM,lambda *_: signal.raise_signal(signal.SIGINT))
    sys.exit(main())
