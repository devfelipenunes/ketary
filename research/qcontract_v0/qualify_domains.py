"""Installed wheel integration controls, all ten typed domains."""
import pathlib
import sys
import json
from fractions import Fraction
ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from research.qcontract_v0.models import ProgramIR,Operation,Observable
from research.qcontract_v0.contracts import Claim,ContractIR
from research.qcontract_v0 import domains as d
from research.qcontract_v0.bridge import verify_program

def main():
    assert sys.flags.isolated
    import qcontract
    assert pathlib.Path(qcontract.__file__).resolve().is_relative_to(pathlib.Path(sys.prefix).resolve())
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
    zero=verify_program(p,plan,max_work=1,references={p.digest:p})
    assert all(r.status=="INCONCLUSIVE" for _,r in zero.results)
    print(json.dumps({"families":10,"identity":result.explain(),"mutant":mutant.explain(),
                      "zero_quota":10,"invalid_reference":2},default=str))

if __name__=="__main__":
    main()
