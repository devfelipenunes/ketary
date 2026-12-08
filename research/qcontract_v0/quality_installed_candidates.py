"""Build separately versioned local performance candidates and compare installed behavior.
No source tree mutation, upload, registry action or physical quantum operation.
"""
import argparse,hashlib,json,os,random,shutil,statistics,subprocess,sys,tempfile,time,venv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
REPLAY_OLD='''        for j in range(n):
            if x>>j&1:xs[j]|=bit
            if z>>j&1:zs[j]|=bit'''
REPLAY_NEW='''        for mask,out in ((x,xs),(z,zs)):
            if mask.bit_count() <= n//4:
                while mask:
                    low=mask&-mask;out[low.bit_length()-1]|=bit;mask^=low
            else:
                for j in range(n):
                    if mask>>j&1:out[j]|=bit'''
JSON_OLD='''    def to_json(self):
        return canonical(self.to_data())'''
JSON_NEW='''    def to_json(self):
        # This fast path is only for validated exact ProgramIR instances.
        # Preserve subclass dispatch and leave the general canonical encoder alone.
        if type(self) is not ProgramIR:
            return canonical(self.to_data())
        rows=','.join('{"gate":"'+o.gate+'","wires":['+','.join(map(str,o.wires))+']}' for o in self.operations)
        return ('{"operations":['+rows+'],"schema":"qcontract.program/v1","width":'+str(self.width)+',"wire_order":"little-endian"}').encode("ascii")'''
def once(path,old,new):
    s=path.read_text(encoding="utf-8")
    if s.count(old)!=1:raise RuntimeError(f"unexpected source {path.name}")
    path.write_text(s.replace(old,new,1),encoding="utf-8",newline="\n")
def run(args,cwd,*,capture=False):
    p=subprocess.run([str(x) for x in args],cwd=cwd,text=True,check=True,timeout=480,
                     stdout=subprocess.PIPE if capture else None)
    return p.stdout
def sha(raw):return hashlib.sha256(raw).hexdigest()
def worker(out,profile,session):
    from qcontract import Circuit,ContractIR,transition
    from qcontract.models import ProgramIR,Operation,canonical
    from qcontract.sdk_workflow import bind,SDKPolicy
    import qcontract,importlib.metadata as md
    assert Path(qcontract.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
    expected="0.1.0a0" if profile=="baseline" else "0.1.0a0+quality."+profile+".1"
    assert md.version("qcontract-p02-core-local")==expected
    rng=random.Random(42)
    ledger=[];timings=[]
    def record(name,fn):
        a=[]
        for _ in range(3):fn()
        for _ in range(21):
            t=time.perf_counter_ns();fn();a.append(time.perf_counter_ns()-t)
        timings.append({"cell":name,"samples_ns":a,"median_ns":statistics.median(a),"p95_ns":sorted(a)[19]})
    # Every gate, signed/width boundary, empty/max-size program, and mixed arity.
    for n,k in ((1,0),(2,8),(8,64),(64,512),(1024,4096),(1024,30000),(1024,100000)):
        ops=[]
        for _ in range(k):
            g=rng.choice(("h","x","z","s","sdg","t","tdg","cx"))
            wires=tuple(rng.sample(range(n),2 if g=="cx" else 1))
            ops.append(Operation(g,wires))
        p=ProgramIR(n,tuple(ops));raw=p.to_json()
        assert raw==canonical(p.to_data()) and p.digest==sha(raw)
        assert ProgramIR.from_json(raw)==p
        ledger.append({"kind":"serialization","width":n,"gates":k,"digest":p.digest,"bytes":len(raw)})
        if k<100000:record(f"json/{n}/{k}",p.to_json)
    # All gates at extreme wire indices; subclass semantics remain intact.
    for gate in ("h","s","sdg","x","z","t","tdg","cx"):
        p=ProgramIR(1024,(Operation(gate,(1023,0) if gate=="cx" else (1023,)),))
        assert p.to_json()==canonical(p.to_data())
    class Custom(ProgramIR):
        def to_data(self):return {"custom":"é"}
    assert Custom(1).to_json()==canonical({"custom":"é"})
    for n,m in ((64,8),(256,32),(1024,64)):
        p=ProgramIR(n,tuple([Operation("h",(0,))]+[Operation("cx",(0,i)) for i in range(1,n)]))
        def label(wires):
            s=["I"]*n
            for w in wires:s[n-1-w]="Z"
            return "".join(s)
        plan=ContractIR(n,tuple([transition("x",before=label((0,)),after="X"*n)]+[transition(str(i),before=label((i,)),after=label((0,i))) for i in range(1,m)]))
        mutant=ProgramIR(n,p.operations+(Operation("z",(0,)),))
        for interval in (0,256):
            w=bind(plan,policy=SDKPolicy(interval=interval))
            report=w.verify(p).require(portable=True);raw=report.evidence
            assert w.replay(p,raw).established
            neg=w.verify(mutant);assert not neg.accepted
            bad=json.loads(raw);bad["rows"][0]["verdict"]="FAIL"
            controls=[w.replay(p,canonical(bad)),w.replay(mutant,raw),
                bind(plan,policy=SDKPolicy(max_work=n*m-1)).replay(p,raw)]
            assert all(not v.established for v in controls)
            ledger.append({"kind":"public-replay","width":n,"claims":m,"interval":interval,
                 "program":p.digest,"contract":plan.digest,"evidence":sha(raw),
                 "negative_evidence":sha(neg.evidence),"verdicts":[x.verdict for x in report.rows],
                 "negative_verdicts":[x.verdict for x in neg.rows],"controls":[v.status for v in controls]})
            record(f"verify/{n}/{interval}",lambda:w.verify(p))
            record(f"replay/{n}/{interval}",lambda:w.replay(p,raw))
    out.write_text(json.dumps({"profile":profile,"session":session,"version":expected,
        "ledger":ledger,"timings":timings},indent=2),encoding="utf-8")
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--worker",type=Path);p.add_argument("--profile");p.add_argument("--session",type=int,default=0)
    a=p.parse_args()
    if a.worker:return worker(a.worker,a.profile,a.session)
    assert sys.version_info[:2]==(3,12)
    profiles=("baseline","replay","serialize","combined","unified") if sys.platform=="linux" else ("baseline","combined","unified")
    with tempfile.TemporaryDirectory(prefix="qc-installed-candidates-") as td:
        tmp=Path(td);envs={};wheels={}
        for profile in profiles:
            work=tmp/profile;work.mkdir();src=work/"source"
            if profile=="unified":
                run([sys.executable,ROOT/"research/qcontract_v0/beta_stage_candidate.py",src,"--variant","simplified"],work)
                (src/"src/qcontract/experimental_beta.py").unlink()
                once(src/"pyproject.toml",'version = "0.1.0a0+beta.2"','version = "0.1.0a0"')
            else:
                shutil.copytree(ROOT/"packages/qcontract-core",src)
            pkg=src/"src/qcontract"
            if profile in ("replay","combined","unified"):once(pkg/"portable_clifford.py",REPLAY_OLD,REPLAY_NEW)
            if profile in ("serialize","combined","unified"):once(pkg/"models.py",JSON_OLD,JSON_NEW)
            if profile!="baseline":once(src/"pyproject.toml",'version = "0.1.0a0"',f'version = "0.1.0a0+quality.{profile}.1"')
            dest=work/"wheel";dest.mkdir()
            run([sys.executable,"-m","pip","wheel","--no-build-isolation","--no-index","--no-deps","-w",dest,src],work)
            wheel,=dest.glob("*.whl")
            wheels[profile]={"name":wheel.name,"sha256":sha(wheel.read_bytes()),"bytes":wheel.stat().st_size}
            env=work/"venv";venv.EnvBuilder(with_pip=True).create(env)
            exe=env/("Scripts/python.exe" if os.name=="nt" else "bin/python")
            run([exe,"-I","-m","pip","--isolated","install","--no-index","--no-deps",wheel],work)
            run([exe,"-I","-m","pip","check"],work)
            envs[profile]=exe
        results={k:[] for k in profiles};rng=random.Random(42)
        # Each installed process records its own samples; process order randomized
        # per session. These are shared-runner exploratory measurements.
        for session in range(3):
            order=list(profiles);rng.shuffle(order)
            for profile in order:
                output=tmp/f"{profile}-{session}.json"
                run([envs[profile],"-I",Path(__file__).resolve(),"--worker",output,"--profile",profile,"--session",session],tmp/profile)
                results[profile].append(json.loads(output.read_text(encoding="utf-8")))
        baseline=results["baseline"][0]["ledger"]
        assert all(r["ledger"]==baseline for v in results.values() for r in v)
        # Existing installed preview suite, not a substitute for complete
        # cross-platform release qualification. Keep test dependency outside core.
        architecture={}
        for profile in ("baseline","unified"):
            exe=envs[profile]
            work=tmp/profile
            args=[exe,"-I",ROOT/"research/qcontract_v0/quality_architecture_docs.py"]
            if profile=="unified":args.append("--unified")
            run(args,work)
            arch=json.loads((work/"quality-architecture-docs.json").read_text(encoding="utf-8"))
            ledger=json.loads(run([exe,"-I",ROOT/"research/qcontract_v0/beta_qualify_architecture.py"],work,capture=True))
            run([exe,"-I",ROOT/"research/qcontract_v0/quality_signature_gate.py"],work)
            architecture[profile]={"graph":arch,"factory_ledger":ledger}
        assert architecture["baseline"]["factory_ledger"]==architecture["unified"]["factory_ledger"]
        assert architecture["baseline"]["graph"]["exports"]==architecture["unified"]["graph"]["exports"]
        assert architecture["baseline"]["graph"]["members"]==architecture["unified"]["graph"]["members"]
        assert architecture["unified"]["graph"]["all_cycles"]==[]
        for profile in ("baseline","combined","unified"):
            exe=envs[profile]
            run([exe,"-m","pip","install","pytest==8.3.5"],tmp/profile)
            run([exe,"-I","-m","pytest","--import-mode=importlib","-q",ROOT/"docs/qcontract/preview_examples",
                "--junitxml="+str(ROOT/f"quality-candidate-{profile}.xml")],tmp/profile)
        (ROOT/"quality-installed-candidates.json").write_text(json.dumps({"profiles":profiles,"wheels":wheels,
             "sessions":results,"architecture":architecture,"ledger_equal":True,"ledger_rows":len(baseline),"scope":"actual separate installed wheels, shared runner; no runtime promotion, unsupported-input policy and full release qualification separate"},indent=2),encoding="utf-8")
        print(json.dumps({"profiles":profiles,"ledger_rows":len(baseline),"sessions":3,"installed_suite":"PASS"}))
if __name__=="__main__":main()
