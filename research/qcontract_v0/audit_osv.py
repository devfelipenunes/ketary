"""Scoped advisory audit of qualified bundle inventory using OSV.

Only explicitly recognized public Python dependencies and crates.io registry
packages are sent. Local distributions are not queried. No source, paths,
commit hashes or private package identities are sent. Findings require
review even for build/dev dependencies. Network/schema errors fail closed.
"""
import datetime,json,pathlib,re,sys,urllib.request
URL="https://api.osv.dev/v1/querybatch"
PUBLIC_PYTHON={"pip","setuptools","wheel","numpy","packaging","typing-extensions"}
LOCAL_PYTHON={"qcontract-native-alpha-local","qcontract-p02-native-local","qcontract-p02-core-local"}
REGISTRIES={"registry+https://github.com/rust-lang/crates.io-index","registry+https://index.crates.io"}
def normal(s):return re.sub(r"[-_.]+","-",s).lower()
def components(inventory):
    if inventory["schema"]!="qcontract.component-inventory/v1":raise ValueError("inventory schema")
    packages=set();skips=[];unknown=[]
    for p in inventory["python"]:
        name=normal(p["name"])
        if name in LOCAL_PYTHON:skips.append(("PyPI",name,p["version"]))
        elif name in PUBLIC_PYTHON:packages.add(("PyPI",name,p["version"]))
        else:unknown.append(("PyPI",name,p["version"]))
    root=inventory["cargo_resolution"]["root"]
    for p in inventory["rust"]:
        k=("crates.io",p["name"],p["version"])
        if p["id"]==root and p["source"] is None:skips.append(k)
        elif p["source"] in REGISTRIES:packages.add(k)
        else:unknown.append(k)
    if not packages or len(packages)>2000:raise ValueError("package count")
    return sorted(packages),sorted(skips),sorted(unknown)

def request(queries):
    data=json.dumps({"queries":queries}).encode("utf-8")
    req=urllib.request.Request(URL,data=data,headers={"Content-Type":"application/json","User-Agent":"QContract-local-audit/1"})
    with urllib.request.urlopen(req,timeout=30) as res:
        raw=res.read(4_000_001)
    if len(raw)>4_000_000:raise ValueError("response cap")
    return json.loads(raw)

def audit(packages,post=request):
    results={}
    for start in range(0,len(packages),100):
        batch=packages[start:start+100]
        pending=[(p,None) for p in batch]
        for p in batch:results[p]=set()
        seen=set()
        for _ in range(20):
            if not pending:break
            queries=[]
            for (ecosystem,name,version),token in pending:
                q={"package":{"ecosystem":ecosystem,"name":name},"version":version}
                if token is not None:q["page_token"]=token
                queries.append(q)
            reply=post(queries)
            rows=reply.get("results") if type(reply) is dict else None
            if type(rows) is not list or len(rows)!=len(pending):raise ValueError("OSV response cardinality")
            next_pending=[]
            for (p,_),row in zip(pending,rows):
                if type(row) is not dict or not set(row)<={"vulns","next_page_token"}:raise ValueError("OSV result fields")
                vulns=row.get("vulns",[])
                if type(vulns) is not list:raise ValueError("OSV vulnerability list")
                for v in vulns:
                    if type(v) is not dict or type(v.get("id")) is not str or not v["id"]:
                        raise ValueError("OSV advisory ID")
                    results[p].add(v["id"])
                token=row.get("next_page_token")
                if token:
                    if type(token) is not str or (p,token) in seen:raise ValueError("OSV pagination")
                    seen.add((p,token));next_pending.append((p,token))
            pending=next_pending
        if pending:raise ValueError("OSV page limit")
    return [{"ecosystem":e,"name":n,"version":v,"advisories":sorted(results[(e,n,v)])}
            for e,n,v in packages]

def main():
    inventory=json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    packages,local,unknown=components(inventory)
    report={"schema":"qcontract.osv-audit/v1","commit":inventory["commit"],"wheel_hashes":inventory["wheel_hashes"],
            "checked_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"source":URL,
            "local_not_queried":local,"unknown_not_queried":unknown,
            "scope":"core installed Python + locked public Cargo registry graph; advisory IDs only, not exploitability or security clearance"}
    try:
        rows=audit(packages)
        report["rows"]=rows
        report["status"]="review-required" if unknown or any(r["advisories"] for r in rows) else "no-known-advisories-in-scope"
    except Exception as exc:
        report["status"]="audit-incomplete";report["error_type"]=type(exc).__name__
    print(json.dumps(report,indent=2))
    if report["status"]!="no-known-advisories-in-scope":raise SystemExit(1)
if __name__=="__main__":main()
