"""Isolated synthetic workflow: cold live fork, serialization + optional physical reconfiguration, warm work.
Call only against loopback test ports; no production data. The shell records full run time incl model start/stop.
"""
import concurrent.futures as cf,hashlib,json,time,urllib.request,sys,os
arm,phase=sys.argv[1:3]
p0,p1=map(int,sys.argv[3:5]);directory=sys.argv[5]
replica=phase=="replica"
def api(port,path,body):
    req=urllib.request.Request(f"http://127.0.0.1:{port}"+path,data=json.dumps(body).encode(),headers={"Content-Type":"application/json"})
    st=time.monotonic()
    with urllib.request.urlopen(req,timeout=600) as f:d=json.load(f)
    return d,time.monotonic()-st
def emit(**r): print(json.dumps(dict(arm=arm,phase=phase,**r)),flush=True)
def slot(port,slot_id,action,name=None):
    d,t=api(port,f"/slots/{slot_id}?action="+action,{} if name is None else {"filename":name})
    size=os.path.getsize(os.path.join(directory,name)) if name and os.path.isfile(os.path.join(directory,name)) else None
    emit(kind=action,port=port,slot=slot_id,wall=t,reply=d,bytes=size)
    if action=="save":assert d["n_written"]>0
    if action=="restore":assert d["n_restored"]>0
    return t
rows=4600
def archive(changed=False):
    mid="MID-9157" if changed else "MID-7294"
    text="\n".join(f"Archive ledger record {i:06d}: inventory type {['paper','metal','glass','wood'][i%4]}, count {i%91+1}, audit incomplete." if i not in [100,2300] else f"Archive ledger record {i:06d}: verification code {'EARLY-4831' if i==100 else mid}." for i in range(rows))
    return text,mid
def task(branch,case):
    history,mid=archive(case=="rewind")
    code=f"BRANCH-{branch}-8152"
    history+="\n"+"\n".join(f"Branch {branch} record {i:04d}: neutral note {i%73}." if i!=160 else f"Branch {branch} record {i:04d}: verification code {code}." for i in range(320))
    if case=="cold" or case=="rewind" or case=="replay":
        expected=f"EARLY-4831 {mid} {code} {case.upper()}"
        return history+f"\nReturn the early, middle and branch verification codes separated by one space, then the word {case.upper()}. No other text.",expected,"text"
    if case=="warm1":
        if branch=="A":
            expected=[{"code":code,"n":i,"parity":"odd" if i%2 else "even"} for i in range(1,13)]
            q="Return a JSON array with 12 objects, keys code,n,parity. Use the branch verification code in every object; n=1 through 12 in order, parity is odd or even. No markdown."
        else:
            expected={"mid":mid,"branch":code,"sum":143}
            q="Return JSON object with keys mid,branch,sum; middle verification code, branch verification code and 19+31+93. No markdown."
        return history+"\n"+q,expected,"json"
    if case=="warm2":
        if branch=="A":
            expected=[code+" "+str(i) for i in range(1,21)]
            q="Return JSON array of 20 strings, each the branch verification code, one space, then decimal integer 1 to 20 in ascending order. No markdown."
            return history+"\n"+q,expected,"json"
        return history+"\nCall the record_result function with branch verification code and integer 37+29. Do not respond with ordinary text.",{"code":code,"count":66},"tool"
    if case=="arithmetic":
        x=17 if branch=="A" else 29
        expected={"branch":code,"result":(x*13+37)//4,"remainder":(x*13+37)%4}
        q=f"Compute divmod({x}*13+37,4). Return JSON object with keys branch (branch code), result (quotient), remainder."
        return history+"\n"+q,expected,"json"
    if case=="python_trace":
        vals=[4,1,7,4,2,9,3] if branch=="A" else [3,8,3,1,5,6,5]
        expected={"code":code,"out":[v*v+i for i,v in enumerate(vals) if (v+i)%2==0]}
        q=f"Trace Python, do not write code: xs={vals}; out=[v*v+i for i,v in enumerate(xs) if (v+i)%2==0]. Return JSON object keys code (branch verification code), out (actual list)."
        return history+"\n"+q,expected,"json"
    if case=="sql_trace":
        rows2=[["a",8],["b",4],["a",3],["c",5],["b",9]] if branch=="A" else [["c",7],["b",2],["a",6],["b",8],["a",3]]
        groups={}
        for n,v in rows2: groups[n]=groups.get(n,0)+v
        expected={"code":code,"rows":[[n,groups[n]] for n in sorted(groups) if groups[n]>=9]}
        q=f"SQL table t(k,v) rows={rows2}. Evaluate SELECT k,SUM(v) FROM t GROUP BY k HAVING SUM(v)>=9 ORDER BY k. Return JSON object keys code (branch verification code), rows (actual rows)."
        return history+"\n"+q,expected,"json"
    if case=="graph":
        edges={"S":["A","B"],"A":["C"],"B":["C","D"],"C":["E"],"D":["E"],"E":[]} if branch=="A" else {"S":["B","C"],"A":["E"],"B":["A","D"],"C":["D"],"D":["E"],"E":[]}
        from collections import deque
        seen={"S"};todo=deque(["S"]);order=[]
        while todo:
            k=todo.popleft();order.append(k)
            for v in edges[k]:
                if v not in seen:seen.add(v);todo.append(v)
        expected={"code":code,"bfs":order}
        q=f"Directed adjacency list {json.dumps(edges)}. BFS from S, visit neighbors in listed order, mark seen when enqueuing. Return JSON object keys code (branch verification code) and bfs (visit order)."
        return history+"\n"+q,expected,"json"
    if case=="string_parse":
        s="p9:7,q2:13,p9:4,x0:8" if branch=="A" else "q2:2,x0:6,q2:11,p9:15"
        d={}
        for row in s.split(","):
            k,v=row.split(":");d[k]=d.get(k,0)+int(v)
        return history+f"\nParse {s}, sum values by key, return JSON object keys code (branch verification code), totals (mapping of keys to sums).",{"code":code,"totals":d},"json"
    if case=="regex_trace":
        vals=["ab24","aB25","abc12","xy99","zz01","x9"] if branch=="A" else ["ab00","a10","cd17","dd19","eE22","xx15"]
        import re
        expected={"code":code,"matches":[v for v in vals if re.fullmatch(r"[a-z]{2}[0-9]{2}",v)]}
        q=f"Select strings that fully match case-sensitive regex [a-z]{{2}}[0-9]{{2}}: {vals}. Return JSON object keys code (branch verification code) and matches (input order)."
        return history+"\n"+q,expected,"json"
    if case=="lookup_cross":
        return history+"\nReturn JSON object with keys early, middle, branch, and record100; the three verification codes and the numeric record index of the early code.",{"early":"EARLY-4831","middle":mid,"branch":code,"record100":100},"json"
    if case=="tool2":
        n=3 if branch=="A" else 7
        return history+f"\nCall record_result with code equal to MIDDLE verification code and count equal to {n}*11+5. Exactly one tool call.",{"code":mid,"count":n*11+5},"tool"
    if case=="unicode":
        q="Return JSON object keys code, text, values. code is branch code, text is exactly 南京-研究, values is an array with true, null, and 0 in that order. No markdown."
        return history+"\n"+q,{"code":code,"text":"南京-研究","values":[True,None,0]},"json"
    if case=="conditional":
        q="If the branch verification code starts with BRANCH-A, return JSON object code and group=1; otherwise group=2. Add key middle containing the middle verification code."
        return history+"\n"+q,{"code":code,"group":1 if branch=="A" else 2,"middle":mid},"json"
    raise ValueError(case)
def request(branch,case,origin,port,slot_id):
    q,expected,kind=task(branch,case)
    body={"model":"muse-glimmer-1.5-30b","messages":[{"role":"system","content":"Only call record_result when the user explicitly asks you to call that function. Otherwise answer the question directly in the requested format and do not call tools. When a question requests record_result, make exactly one valid call."},{"role":"user","content":q}],"cache_prompt":True,"id_slot":slot_id,"stream":False,"temperature":0,"seed":42,"max_tokens":1024 if branch=="A" and case.startswith("warm") else 512,"reasoning_effort":"low"}
    body["tools"]=[{"type":"function","function":{"name":"record_result","description":"Record result","parameters":{"type":"object","properties":{"code":{"type":"string"},"count":{"type":"integer"}},"required":["code","count"],"additionalProperties":False}}}]
    body["tool_choice"]="auto"
    started=time.monotonic();d,wall=api(port,"/v1/chat/completions",body);ch=d["choices"][0];a=ch["message"].get("content") or "";a=a.strip()
    try:
        if kind=="tool":
            calls=ch["message"].get("tool_calls") or [];actual=json.loads(calls[0]["function"]["arguments"]);exact=len(calls)==1 and calls[0]["function"]["name"]=="record_result" and json.dumps(actual,sort_keys=True,ensure_ascii=False)==json.dumps(expected,sort_keys=True,ensure_ascii=False) and ch["finish_reason"]=="tool_calls"
        else:
            actual=json.loads(a) if kind=="json" else a;exact=json.dumps(actual,sort_keys=True,ensure_ascii=False)==json.dumps(expected,sort_keys=True,ensure_ascii=False) and ch["finish_reason"]=="stop"
    except (ValueError,KeyError,IndexError,TypeError):actual=a;exact=False
    canonical=json.dumps(actual,sort_keys=True,ensure_ascii=False)
    result=dict(branch=branch,case=case,kind=kind,slot=slot_id,port=port,wall=wall,arrival=started-origin,completed=time.monotonic()-origin,usage=d["usage"],finish=ch["finish_reason"],exact=exact,answer_sha=hashlib.sha256(canonical.encode()).hexdigest(),reason_sha=hashlib.sha256((ch["message"].get("reasoning_content") or "").encode()).hexdigest(),timings=d.get("timings"))
    if not exact:
        result["failure"]={"expected":expected,"actual":actual,"tool_calls":ch["message"].get("tool_calls") or []}
    emit(**result);return result
def pair(case):
    origin=time.monotonic()
    with cf.ThreadPoolExecutor(max_workers=2) as pool:
        a=pool.submit(request,"A",case,origin,p0,0)
        time.sleep(.3 if case=="cold" else .8)
        b=pool.submit(request,"B",case,origin,p1,0 if replica else 1)
        l=[a.result(),b.result()]
    emit(kind="pair",case=case,makespan=max(x["completed"] for x in l),all_exact=all(x["exact"] for x in l),cache_sum=sum(x["usage"]["prompt_tokens_details"]["cached_tokens"] for x in l),prompt_sum=sum(x["usage"]["prompt_tokens"] for x in l))
    return l
if phase=="cold":
    slot(p0,0,"erase");slot(p0,1,"erase")
    pair("cold")
    if arm=="migrate":
        slot(p0,0,"save","combo-a.bin");slot(p0,1,"save","combo-b.bin")
elif phase in ("warm","replica"):
    if replica:
        slot(p0,0,"restore","combo-a.bin");slot(p1,0,"restore","combo-b.bin")
    for case in ("warm1","warm2","arithmetic","python_trace","sql_trace","graph","string_parse","regex_trace","lookup_cross","tool2","unicode","conditional","rewind","replay"):pair(case)
else:raise ValueError(phase)
emit(kind="finished")
