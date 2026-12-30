import concurrent.futures as cf, hashlib, json, sys, time, urllib.request
arm=sys.argv[1]; port=int(sys.argv[2])
def api(path,body=None):
    req=urllib.request.Request(f"http://127.0.0.1:{port}"+path,data=None if body is None else json.dumps(body).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=900) as f:return json.load(f)
def make(case,branch):
    n={"A":3000,"B":3500,"C":1800,"D":15}[branch]
    tag=case+"-COMMON" if case.startswith("shared") and branch in "AB" else case+"-"+branch
    count=3000 if case.startswith("shared") and branch in "AB" else n
    code=tag+"-E-9137"
    rows=[f"Ledger {tag} entry {i:05d}: sample inventory with no identifier." if i!=count//3 else f"Ledger entry {i:05d}: verification identifier {code}" for i in range(count)]
    if branch in "AB" and case.startswith("shared"):
        rows += [f"Independent extension {branch} item {i}: ordinary text." for i in range(100 if branch=="A" else 500)]
    tail=f"{case}-{branch}-TAIL-8732"
    q="\n".join(rows)+f"\nThe branch identifier is {tail}. Return only the verification identifier then the branch identifier, separated by one space."
    return q,code+" "+tail
def request(case,branch,slot,origin):
    q,want=make(case,branch)
    body={"model":"muse-glimmer-1.5-30b","messages":[{"role":"user","content":q}],"cache_prompt":True,"id_slot":slot,"stream":True,"stream_options":{"include_usage":True},"temperature":0,"seed":42,"max_tokens":256,"reasoning_effort":"low"}
    req=urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions",data=json.dumps(body).encode(),headers={"Content-Type":"application/json"})
    start=time.monotonic(); first=None; first_content=None; chunks=[]; reasons=[]; finish=None; usage=None
    with urllib.request.urlopen(req,timeout=900) as f:
        for line in f:
            if not line.startswith(b"data:"):continue
            payload=line[5:].strip()
            if payload==b"[DONE]":break
            data=json.loads(payload)
            if data.get("usage"):usage=data["usage"]
            for ch in data.get("choices",[]):
                d=ch.get("delta",{});content=d.get("content") or "";reason=d.get("reasoning_content") or ""
                if content or reason:
                    if first is None:first=time.monotonic()-start
                if content:
                    if first_content is None:first_content=time.monotonic()-start
                    chunks.append(content)
                if reason:reasons.append(reason)
                if ch.get("finish_reason"):finish=ch["finish_reason"]
    end=time.monotonic();answer="".join(chunks).strip()
    r=dict(arm=arm,case=case,branch=branch,slot=slot,arrival=start-origin,completed=end-origin,wall=end-start,ttft=first,first_content=first_content,finish=finish,exact=answer==want,usage=usage,answer_sha=hashlib.sha256(answer.encode()).hexdigest(),reason_sha=hashlib.sha256("".join(reasons).encode()).hexdigest())
    print(json.dumps(r),flush=True);return r
for case,order in [("shared1","ABCD"),("unrelated","ABCD"),("shared2","BACD")]:
    for slot in range(4):api(f"/slots/{slot}?action=erase",{})
    origin=time.monotonic()
    with cf.ThreadPoolExecutor(max_workers=4) as pool:
        futures=[]
        for slot,branch in enumerate(order):
            if branch=="D": time.sleep(max(0,12-(time.monotonic()-origin)))
            futures.append(pool.submit(request,case,branch,slot,origin));time.sleep(.8)
        results=[f.result() for f in futures]
    print(json.dumps(dict(kind="group",arm=arm,case=case,makespan=max(r["completed"] for r in results),all_exact=all(r["exact"] and r["finish"]=="stop" for r in results))),flush=True)
print("UNIFIED_QOS_ARM_DONE",arm,flush=True)