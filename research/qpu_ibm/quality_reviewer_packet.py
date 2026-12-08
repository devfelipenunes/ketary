"""Offline reviewer entry point for recorded results; never submits a job."""
import hashlib,json,math,subprocess,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
MANIFEST=ROOT/"docs/qcontract/quality-science-reproduction-manifest.json"
DATA=("qpu-defect-performance.json","qpu-state-contracts.json","qpu-nonclifford-review.json","qpu-application-review.json")
def run(args,cwd):
    return json.loads(subprocess.check_output([sys.executable,*map(str,args)],cwd=cwd,text=True,timeout=120))
def near(a,b):
    return math.isclose(a,b,rel_tol=0,abs_tol=1e-12)
def bell(data):
    assert data["mode"]=="physical"
    assert len(data["records"])==4
    rows=[]
    for r in data["records"]:
        c=r["counts"];assert set(c)<=set(("00","01","10","11"))
        assert all(type(v) is int and v>=0 for v in c.values())
        shots=sum(c.values());assert shots==r["shots"]==128
        even=c.get("00",0)+c.get("11",0);p=even/shots
        z=1.959963984540054;den=1+z*z/shots
        center=(p+z*z/(2*shots))/den
        half=z*math.sqrt(p*(1-p)/shots+z*z/(4*shots*shots))/den
        bounds=[2*(center-half)-1,2*(center+half)-1]
        corr=2*p-1
        key={"Z":"Z0Z1","X":"XX"}[r["basis"]]
        assert set(r["stabilizers"])=={key}
        assert near(corr,r["stabilizers"][key])
        assert len(r["stabilizer_95pct_wilson"][key])==2
        assert all(near(a,b) for a,b in zip(bounds,r["stabilizer_95pct_wilson"][key]))
        tv=sum(abs(c.get(x,0)/shots-r["ideal_distribution"].get(x,0)) for x in ("00","01","10","11"))/2
        assert near(tv,r["total_variation"])
        rows.append({"arm":r["arm"],"basis":r["basis"],"shots":shots,"even":even,
                     "correlation":corr,"wilson_95":bounds,"tv_to_ideal":tv})
    assert {(r["arm"],r["basis"]) for r in rows}=={(a,b) for a in ("qiskit","qcontract") for b in ("X","Z")}
    assert sum(r["shots"] for r in rows)==data["total_requested_shots"]==512
    for basis in ("X","Z"):
        arms=[r for r in data["records"] if r["basis"]==basis]
        assert arms[0]["isa_depth"]==arms[1]["isa_depth"] and arms[0]["isa_gates"]==arms[1]["isa_gates"] and arms[0]["layout"]==arms[1]["layout"]
    return {"job_id":data["job_id"],"backend":data["backend"],"shots":512,"rows":rows,
            "scope":"one recorded physical job; no causal superiority; Wilson intervals assume independent shots"}
def main():
    if len(sys.argv)!=2:raise SystemExit("usage: quality_reviewer_packet.py ARCHIVE_DIRECTORY")
    root=Path(sys.argv[1]).resolve()
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert manifest["schema"]=="qcontract.quality-science-archive/v1"
    # The existing verifier checks exact archive inventory, CRC and file hashes.
    integrity=run([ROOT/"research/qpu_ibm/quality_verify_archives.py",root],root)
    assert integrity["archives"]==5 and integrity["files"]==10 and integrity["integrity"]=="PASS"
    def read(artifact,name):
        with zipfile.ZipFile(root/f"github-actions-artifact-{artifact}.zip") as z:return z.read(name)
    origins=dict(zip(DATA,(15989477633,15989477633,16072100624,16072507711),strict=True))
    original={n:read(i,n) for n,i in origins.items()}
    rerun={n:read(16099566950,n) for n in DATA}
    equal={n:original[n]==rerun[n] for n in DATA}
    assert equal=={n:n!="qpu-defect-performance.json" for n in DATA}
    summaries={}
    with tempfile.TemporaryDirectory(prefix="qc-review-") as td:
        for label,files in (("original",original),("rerun",rerun)):
            dest=Path(td)/label;dest.mkdir()
            for n,b in files.items():(dest/n).write_bytes(b)
            summaries[label]=run([ROOT/"research/qpu_ibm/quality_science_recompute.py",dest],dest)
    assert summaries["original"]==summaries["rerun"]
    assert summaries["rerun"]==json.loads(read(16099566950,"quality-science.json"))
    physical=bell(json.loads(read(15897930221,"qpu-evidence.json")))
    result={"schema":"qcontract.reviewer-packet/v1","runtime":manifest["runtime"],
        "wheel_sha256":manifest["wheel_sha256"],"manifest_sha256":hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),
        "integrity":integrity,"offline_row_summary":summaries["original"],"original_rerun_byte_equality":equal,
        "physical":physical,"new_physical_jobs":0,"independent_review":False}
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
