"""Run in a clean isolated virtual environment, outside the source import path."""
import sys
import pathlib
import json
import importlib.util
from dataclasses import replace
from qcontract_v0_preview import Circuit,Observable,ContractIR,transition,state_eigen,verify,compile_checked,run_checked

def main():
    assert sys.flags.isolated
    assert importlib.util.find_spec("qiskit") is None
    assert importlib.util.find_spec("qcontract") is None
    import qcontract_v0_preview as sdk
    assert pathlib.Path(sdk.__file__).resolve().is_relative_to(pathlib.Path(sys.prefix).resolve())
    rows=[]
    for n in (2,16,1024):
        b=Circuit(n).h(0)
        for i in range(1,n):b.cx(0,i)
        b.x(0).x(0)
        p=b.snapshot()
        allx=Observable(n,(1<<n)-1,0)
        zz=Observable(n,0,1|(1<<(n-1)))
        plan=ContractIR(n,(state_eigen("X correlation",observable=allx),state_eigen("Z correlation",observable=zz)))
        a=compile_checked(p,plan)
        assert len(a.program.operations)==len(p.operations)-2
        r=run_checked(a,plan)
        assert abs(r.expectation(allx)-1)<1e-10
        assert set(r.sample(64,seed=7))=={"0"*n,"1"*n}
        bad=ContractIR(n,(state_eigen("wrong",observable=Observable(n,allx.x,allx.z,1)),))
        for fn in (lambda:compile_checked(p,bad),lambda:run_checked(a,bad),
                   lambda:run_checked(replace(a,program=p),plan)):
            try:fn()
            except ValueError:pass
            else:raise AssertionError("unsafe acceptance")
        rows.append({"width":n,"source":p.digest,"target":a.program.digest,"plan":plan.digest})
    noncliff=Circuit(1).t(0).snapshot()
    z=Observable.from_label("Z")
    assert verify(noncliff,ContractIR(1,(transition("z",before=z,after=z),)))[0].status=="UNSUPPORTED"
    assert not any(k.startswith("qiskit") for k in sys.modules)
    import subprocess,tempfile
    with tempfile.TemporaryDirectory() as d:
        target=pathlib.Path(d)/"bell"
        def cli(*args):
            return subprocess.run([sys.executable,"-I","-m","qcontract_v0_preview.preview_cli",*map(str,args)],capture_output=True,text=True)
        assert cli("init",target).returncode==0
        files=(target/"program.json",target/"contract.json")
        assert json.loads(cli("describe").stdout)["profile"]=="core-only-clifford"
        for cmd in ("check","verify","explain","export"):
            result=cli(cmd,*files)
            assert result.returncode==0,result.stderr
            json.loads(result.stdout)
        result=cli("run",*files,"--shots","64","--seed","7")
        assert result.returncode==0,result.stderr
        assert set(json.loads(result.stdout)["counts"])=={"00","11"}
        bad=cli("verify",*files,"--max-work","1")
        assert bad.returncode==1,bad.stderr
        assert cli("init",target).returncode==2
    from qcontract_v0_preview.isolated_verify import ProcessPolicy,verify_isolated
    from unittest.mock import patch
    bell=Circuit(2).h(0).cx(0,1).snapshot()
    intent=ContractIR(2,(state_eigen("X",observable=Observable.from_label("XX")),))
    policy=ProcessPolicy(10,256 if sys.platform=="linux" else None)
    report=verify_isolated(bell,intent,policy=policy)
    assert report["status"]=="completed" and report["rows"][0]["status"]=="PASS",report
    # Exercise the real subprocess timeout, not only a mocked exception.
    timed=verify_isolated(bell,intent,policy=ProcessPolicy(0.000001))
    assert timed=={"program":bell.digest,"contract":intent.digest,"status":"timeout","rows":[]},timed
    # Check that the installed worker handles an unsupported gate without
    # silently switching into a different verification profile.
    unsupported=verify_isolated(noncliff,ContractIR(1,(transition("z",before=z,after=z),)),policy=policy)
    assert unsupported["status"]=="completed" and unsupported["rows"][0]["status"]=="UNSUPPORTED",unsupported
    limited=verify_isolated(bell,intent,policy=policy,max_work=1)
    assert limited["status"]=="completed" and limited["rows"][0]["status"]=="INCONCLUSIVE"
    with patch("qcontract_v0_preview.isolated_verify.subprocess.run",side_effect=subprocess.TimeoutExpired("worker",1)):
        assert verify_isolated(bell,intent,policy=policy)=={"program":bell.digest,"contract":intent.digest,"status":"timeout","rows":[]}
    with patch("qcontract_v0_preview.isolated_verify.subprocess.run",return_value=subprocess.CompletedProcess([],1,b"",b"")):
        assert verify_isolated(bell,intent,policy=policy)["status"]=="worker-error"
    if sys.platform!="linux":
        try:ProcessPolicy(10,256)
        except ValueError:pass
        else:raise AssertionError("unsupported limit silently accepted")
    print(json.dumps({"scope":"core-only Clifford checked workflow; numeric execution not proof","cases":rows},indent=2))
if __name__=="__main__":main()
