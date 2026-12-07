"""Internal local distribution rehearsal; no registry publication or name changes."""
import base64, csv, hashlib, io, json, os, shutil, subprocess, sys, tempfile, venv, zipfile
from email.parser import BytesParser
from pathlib import Path, PurePosixPath
from packaging.specifiers import SpecifierSet
from packaging.requirements import Requirement

ROOT=Path(__file__).resolve().parents[2]
DIST="qcontract-p02-core-local"
ALPHA="0.1.0a0"
BETA="0.1.0a0+beta.2"

def require(ok, why):
    if not ok: raise RuntimeError(why)

def run(args, cwd, capture=False):
    p=subprocess.run([str(x) for x in args],cwd=cwd,check=True,text=True,
                     stdout=subprocess.PIPE if capture else None)
    return p.stdout if capture else None

def validate_wheel(path,version):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        require(len(names)==len(set(names)),"Duplicate members")
        require(all(not n.startswith("/") and ".." not in PurePosixPath(n).parts and "\\" not in n for n in names),"Unsafe members")
        payload={n:z.read(n) for n in names if not n.endswith("/")}
        record=next(n for n in payload if n.endswith(".dist-info/RECORD"))
        metadata=next(n for n in payload if n.endswith(".dist-info/METADATA"))
        rows=list(csv.reader(io.StringIO(payload[record].decode("utf-8"))))
        require(len(rows)==len(payload) and {r[0] for r in rows}==set(payload),"Incomplete RECORD")
        for name,h,size in rows:
            if name==record:
                require(h==size=="","RECORD self row")
                continue
            expected="sha256="+base64.urlsafe_b64encode(hashlib.sha256(payload[name]).digest()).decode().rstrip("=")
            require(h==expected and size==str(len(payload[name])),"RECORD mismatch")
        md=BytesParser().parsebytes(payload[metadata])
        require(md["Name"]==DIST and md["Version"]==version,"Unexpected distribution identity")
        spec=SpecifierSet(md["Requires-Python"])
        require("3.12.0" in spec and "3.11.0" not in spec and "3.13.0" not in spec,"Python policy")
        reqs=[Requirement(x) for x in md.get_all("Requires-Dist",[])]
        require(all(r.marker is not None and not r.marker.evaluate({"extra":""}) for r in reqs),"Unexpected mandatory dependency")
        require(any(r.name=="qiskit" and r.marker.evaluate({"extra":"interop"}) for r in reqs),"Interop extra missing")
        require(("qcontract/experimental_beta.py" in payload)==(version==BETA),"Profile isolation")
        return {"version":version,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
                "filename":path.name,"record_entries":len(rows),"requires_python":md["Requires-Python"],
                "optional_requirements":[str(r) for r in reqs],"bytes":path.stat().st_size}

def corrupt_control(path,dest,version):
    with zipfile.ZipFile(path) as original, zipfile.ZipFile(dest,"w",compression=zipfile.ZIP_DEFLATED) as altered:
        for n in original.namelist():
            payload=original.read(n)
            if n=="qcontract/__init__.py":payload+=b"\n# corrupted fixture\n"
            altered.writestr(n,payload)
    try:validate_wheel(dest,version)
    except RuntimeError as e:
        require("RECORD mismatch" in str(e),"Wrong failure")
    else:raise RuntimeError("Corrupted wheel accepted")

SMOKE="""import importlib.util,importlib.metadata,json,sys
from qcontract import Circuit,ContractIR
from qcontract.sdk_workflow import bind
assert importlib.metadata.version('qcontract-p02-core-local')==sys.argv[1]
assert importlib.util.find_spec('qiskit') is None
assert importlib.util.find_spec('numpy') is None
assert (importlib.util.find_spec('qcontract.experimental_beta') is not None)==(sys.argv[1].endswith('+beta.2'))
c=Circuit(2).h(0).cx(0,1).snapshot()
m=Circuit.from_program(c).z(0).snapshot()
flow=bind(ContractIR.states(2,XX='XX',ZZ='ZZ'))
r=flow.verify(c).require(portable=True)
assert flow.replay(c,r.evidence).established
assert not flow.verify(m).accepted
assert not flow.replay(m,r.evidence).established
if sys.argv[1].endswith('+beta.2'):
    from qcontract.experimental_beta import ghz
    p,intent=ghz(3)
    assert bind(intent).verify(p).accepted
print(json.dumps({'profile':sys.argv[1],'first_use':'PASS','negative':'PASS','replay':'PASS'}))
"""

def install(path, version, directory, cwd):
    venv.EnvBuilder(with_pip=True,clear=True).create(directory)
    exe=directory/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    run([exe,"-m","pip","--isolated","install","--no-index","--no-deps",path],cwd)
    run([exe,"-m","pip","check"],cwd)
    cli=directory/("Scripts/qcontract.exe" if os.name=="nt" else "bin/qcontract")
    run([cli,"--help"],cwd,capture=True)
    return json.loads(run([exe,"-I","-c",SMOKE,version],cwd,capture=True)),exe

def main():
    require(sys.version_info[:2]==(3,12),"Use Python 3.12")
    output=ROOT/"local-profile-recovery.json"
    with tempfile.TemporaryDirectory(prefix="qcontract-local-profile-") as td:
        work=Path(td)
        alpha=work/"alpha"; beta=work/"beta"; alpha.mkdir();beta.mkdir()
        stage=work/"beta-stage"
        run([sys.executable,ROOT/"research/qcontract_v0/beta_stage_candidate.py",stage,"--variant","simplified"],work)
        for src,dest in ((ROOT/"packages/qcontract-core",alpha),(stage,beta)):
            run([sys.executable,"-m","pip","wheel","--no-build-isolation","--no-deps","--no-index","-w",dest,src],work)
        aw=list(alpha.glob("*.whl"));bw=list(beta.glob("*.whl"))
        require(len(aw)==len(bw)==1,"Expected one wheel per profile")
        aw,bw=aw[0],bw[0]
        records=[validate_wheel(aw,ALPHA),validate_wheel(bw,BETA)]
        corrupt_control(aw,work/aw.name,ALPHA)
        a,ae=install(aw,ALPHA,work/"alpha-venv",work)
        b,be=install(bw,BETA,work/"beta-venv",work)
        run([be,"-m","pip","--isolated","uninstall","-y",DIST],work)
        run([be,"-I","-c","import importlib.util; assert importlib.util.find_spec('qcontract') is None"],work)
        shutil.rmtree(work/"beta-venv")
        recovered,_=install(aw,ALPHA,work/"recovery-venv",work)
        require(a==recovered,"Recovery changed first-use results")
        data={"python":sys.version,"platform":sys.platform,"wheels":records,
              "alpha":a,"beta":b,"recovery":recovered,"corrupt_record_rejected":True,
              "uninstall_checked":True,"publication":False,
              "limitations":"Rebuilt local wheels from exact checkout, not the historical frozen wheel bytes. Python policy checked from METADATA, not actual unsupported interpreter. No native/interop profile, public metadata clearance, participant or external review."}
        output.write_text(json.dumps(data,indent=2),encoding="utf-8")
        print(json.dumps({"profiles":2,"rollback":"PASS","record":"PASS","offline":"PASS"}))
if __name__=="__main__":main()
