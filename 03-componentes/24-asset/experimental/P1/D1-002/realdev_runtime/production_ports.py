"""Inactive production port bindings. No CLI, credential use on construction,
or enabled workflow. Only the future approved stage runner may invoke them.
"""
import http.client,json,os,re,ssl
import runtime_bridge as bridge
import real_dev_runtime as runtime
import lifecycle_candidate as life
import real_dev_acquirer as a
from real_dev_contract import require
from real_dev_transport import bounded_get_candidate
from source_contract import canonical
import production_stages as stages

ROOT="/"+life.ROUTE
HEX="[0-9a-f]{40}"
RID="[1-9][0-9]{0,19}"
ANCHOR_PATH=r"real-dev/(?:genesis\.json|terminal/[0-9a-f]{32}/(?:receipt|provenance)\.json)"
STAGE_JOBS={"sign":"signer","publish":"publisher","finish":"finish"}
JOB_NAMES={"offline","authority","executor","verifier","signer","publisher","finish"}
def github_request(method,path,body,token):
    # Callers have already restricted route, method and body.
    require(method in ("GET","POST","PATCH") and path.startswith(ROOT+"/") and token,"fixed GitHub API")
    data=canonical(body) if body is not None else None
    require(data is None or len(data)<=256*1024,"GitHub request cap")
    conn=http.client.HTTPSConnection("api.github.com",443,timeout=15,context=ssl.create_default_context())
    try:
        conn.request(method,path,body=data,headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json",
                     "Content-Type":"application/json","User-Agent":"CPS-realdev-stage","X-GitHub-Api-Version":"2022-11-28","Accept-Encoding":"identity"})
        resp=conn.getresponse()
        require(resp.status in ((200,) if method in ("GET","PATCH") else (201,)) and not resp.getheader("Link") and resp.getheader("Content-Encoding") in (None,"identity"),"GitHub status/framing")
        raw=resp.read(1024*1024+1);require(len(raw)<=1024*1024,"GitHub response cap")
        item=json.loads(raw);require(type(item) is dict,"GitHub JSON object");return item
    finally:conn.close()

def anchor_api(stage,request):
    writable=stage=="publish"
    def route(method,path,body):
        require(type(path) is str and path.startswith(life.ROUTE+"/"),"Git route")
        p=path[len(life.ROUTE):]
        if method=="GET":
            require(body is None and (p=="/git/ref/heads/"+life.BRANCH or
              re.fullmatch(r"/git/commits/"+HEX,p) or re.fullmatch(r"/compare/"+HEX+r"\.\.\."+HEX,p) or
              re.fullmatch(r"/contents/"+ANCHOR_PATH+r"\?ref="+HEX,p)),"Git read route")
        else:
            require(writable and type(body) is dict,"Git write role")
            if method=="POST" and p=="/git/blobs":
                require(set(body)=={"content","encoding"} and body["encoding"]=="base64" and
                        isinstance(body["content"],str) and 0<len(body["content"])<=87500 and re.fullmatch(r"[A-Za-z0-9+/=]+",body["content"]),"Git blob payload")
            elif method=="POST" and p=="/git/trees":
                entries=body.get("tree")
                require(set(body)=={"tree","base_tree"} and a.hx(body["base_tree"],40) and type(entries) is list and len(entries)==2,"Git terminal tree")
                require(all(type(e) is dict and set(e)=={"path","mode","type","sha"} and e["mode"]=="100644" and e["type"]=="blob" and a.hx(e["sha"],40) and re.fullmatch(r"real-dev/terminal/[0-9a-f]{32}/(?:receipt|provenance)\.json",e["path"]) for e in entries),"Git terminal path")
                paths={e["path"] for e in entries}
                require(len(paths)==2 and len({p.rsplit("/",1)[0] for p in paths})==1 and {p.rsplit("/",1)[1] for p in paths}=={"receipt.json","provenance.json"},"Git exact terminal pair")
            elif method=="POST" and p=="/git/commits":
                require(set(body)=={"message","tree","parents"} and re.fullmatch(r"Real DEV terminal evidence [0-9a-f]{32}",body["message"]) and
                    a.hx(body["tree"],40) and type(body["parents"]) is list and len(body["parents"])==1 and a.hx(body["parents"][0],40),"Git terminal commit")
            elif method=="PATCH" and p=="/git/refs/heads/"+life.BRANCH:
                require(set(body)=={"sha","force"} and a.hx(body["sha"],40) and body["force"] is False,"Git non-force CAS")
            else:raise ValueError("Git write route denied")
        return request(method,"/"+path,body)
    return route

def metadata_reader(stage,request):
    require(stage in STAGE_JOBS,"metadata stage")
    current=STAGE_JOBS[stage]
    predecessors={"offline","authority","executor","verifier"}|({"signer"} if stage in ("publish","finish") else set())|({"publisher"} if stage=="finish" else set())
    def read(ctx):
        require(type(ctx) is stages.RunContext,"run context")
        url=ROOT+"/actions/runs/"+str(ctx.github_run_id);require(re.fullmatch(ROOT+"/actions/runs/"+RID,url),"run route")
        run=request("GET",url,None);listing=request("GET",url+"/attempts/1/jobs?per_page=100",None)
        jobs=listing["jobs"]
        require(type(jobs) is list and listing["total_count"]==len(jobs)<=len(JOB_NAMES),"job listing")
        names={j["name"] for j in jobs}
        require(len(names)==len(jobs) and names<=JOB_NAMES and predecessors|{current}<=names and len({j["id"] for j in jobs})==len(jobs),"stage roster")
        norm=[]
        for j in jobs:
            require(j.get("run_attempt",1)==1 and j["run_id"]==ctx.github_run_id and j["head_sha"]==ctx.runner_sha,"job binding")
            if j["name"] in predecessors:require(j["status"]=="completed" and j["conclusion"]=="success","predecessor status")
            elif j["name"]==current:require(j["status"]=="in_progress" and j["conclusion"] is None,"current stage")
            norm.append(j|{"run_attempt":1})
        life.validate_run(run,norm,runner_sha=ctx.runner_sha,run_id=ctx.github_run_id)
        return run,norm
    return read

def bind(stage,*,request=None):
    """Build only the named role's real adapter references, without I/O.
    No stage dispatch here. Future workflow must supply independent approval
    and budget readers; production_stages.live_entry remains disabled.
    """
    require(stage in {"admin_seed","issue","execute","verify","sign","publish","finish"},"stage binding")
    if request is None:
        request=lambda method,path,body:github_request(method,path,body,os.environ["GH_TOKEN"])
    result={"api":anchor_api(stage,request)}
    if stage in ("issue","finish"):result["pg"]=stages.role_port(bridge.pg,{"authority"})
    if stage in ("issue","sign"):result["signer"]=runtime.vault_sign
    if stage=="execute":result.update(pg=stages.role_port(bridge.pg,{"claim","dev_ingest"}),aws=stages.storage_port(bridge.aws,"RW"),transport=bounded_get_candidate)
    if stage=="verify":result.update(pg=stages.role_port(bridge.pg,{"control_verify","dev_verify"}),aws=stages.storage_port(bridge.aws,"RO"))
    if stage in STAGE_JOBS:result["run_metadata"]=metadata_reader(stage,request)
    return result
