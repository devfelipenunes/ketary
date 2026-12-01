"""Installed wheel integration controls, all ten typed domains."""
import pathlib
import sys
import json
from fractions import Fraction
from qcontract.models import ProgramIR,Operation,Observable
from qcontract.contracts import Claim,ContractIR
from qcontract import domains as d,verify
import importlib.util

def verify_program(program,plan,**kw):
    from types import SimpleNamespace
    rows=verify(program,plan,engine='native',**kw)
    return SimpleNamespace(results=tuple((r.name,r) for r in rows),explain=lambda:[{'name':r.name,'status':r.status,'route':r.route} for r in rows])

def main():
    assert sys.flags.isolated
    assert importlib.util.find_spec('qiskit') is None
    import _qcontract_native_api as qcontract
    import qcontract as qcontract_v0_preview
    assert pathlib.Path(qcontract_v0_preview.__file__).resolve().is_relative_to(pathlib.Path(sys.prefix).resolve())
    assert pathlib.Path(qcontract.__file__).resolve().is_relative_to(pathlib.Path(sys.prefix).resolve())
    import runpy
    compatibility=runpy.run_path(str(pathlib.Path(__file__).with_name("check_api_baseline.py")))["check"]()
    # The removed frontend must never be imported, even if present on sys.path.
    from _qcontract_native_api._core.native9 import RustSession
    from _qcontract_native_api._core.facade17 import signed
    from _qcontract_native_api._core.planner19 import snapshot_id
    import hashlib,struct
    assert not hasattr(RustSession,"from_circuit")
    assert signed("IZ",2)==(0,1,0)
    assert signed((0,1,0),2)==(0,1,0)
    for bad in (object(),[0,1,0],(0,4,0)):
        try:signed(bad,2)
        except (TypeError,ValueError):pass
        else:raise AssertionError("invalid Pauli admitted")
    packed=bytes((0,0,0,5,0,1))
    identity=hashlib.sha256(bytes.fromhex("6b65746172792d72657365617263682f7061756c692d7061636b65642f763300")+struct.pack(">BI",2,2)+packed).hexdigest()
    assert RustSession(2,packed).identity==snapshot_id(2,packed)==identity
    p=ProgramIR(2)
    x,z,i=map(Observable.from_label,("IX","IZ","II"))
    ref=d.Reference(2,p.digest)
    specs=(
        d.CleanInput((1,)),d.RelativeAction(ref,(1,)),d.Equivalent(ref,True),
        d.Separable(1),d.ZBranch(0,0,z,d.Dyadic(1,0,0),d.Dyadic(1,0,0)),
        d.SumTransition(((z,Fraction(1,3)),),((z,Fraction(1,3)),)),
        d.NoiseAfter(z,z,((i,1),),1),
        d.Correctable((Observable.from_label("ZZ"),),(i,)),
    )
    plan=ContractIR(2,(Claim("transition","transition",z,z),Claim("state","state-eigen",z))+
                    tuple(d.NamedDomain(str(k),s) for k,s in enumerate(specs)))
    plan=ContractIR.from_json(plan.to_json())
    result=verify_program(p,plan,references={p.digest:p})
    assert all(r.status=="PASS" for _,r in result.results),result.explain()
    bad=ProgramIR(2,(Operation("x",(0,)),))
    mutant=verify_program(bad,plan,references={p.digest:p})
    expected=("FAIL","FAIL","PASS","FAIL","FAIL","PASS","FAIL","FAIL","FAIL","PASS")
    assert tuple(r.status for _,r in mutant.results)==expected,mutant.explain()
    for refs in ({},{p.digest:bad}):
        try: verify_program(p,plan,references=refs)
        except ValueError: pass
        else: raise AssertionError("reference admission")
    from qcontract.verification_summary import summarize
    summary=summarize(p,plan,engine="native",references={p.digest:p})
    assert len(summary["rows"])==10
    assert all(r["status"]=="PASS" and not r["evidence"]["independently_replayed"]
               and r["resources"]["reported_query_work"] is None for r in summary["rows"])
    zero=verify_program(p,plan,max_work=1,references={p.digest:p})
    assert all(r.status=="INCONCLUSIVE" for _,r in zero.results)
    assert not any(k=="qiskit" or k.startswith("qiskit.") for k in sys.modules)
    print(json.dumps({"qiskit_installed":False,"families":10,"identity":result.explain(),"mutant":mutant.explain(),
                      "zero_quota":10,"invalid_reference":2,"api_compatibility":compatibility},default=str))

if __name__=="__main__":
    main()
