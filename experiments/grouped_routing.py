"""Research-only grouped routing for mixed ContractIR plans.

No silent fallback: unavailable dependencies are a distinct operational
outcome, not a mathematical verdict. Explicit native opt-in. At most one
native batch; per-claim quota never exceeds original equal share.
"""
import importlib.util,json,sys
from collections import defaultdict
from qcontract_v0_preview import Circuit,Observable,ContractIR,state_eigen,verify
from qcontract_v0_preview.domains import NamedDomain,CleanInput,Equivalent,Reference
from qcontract_v0_preview.engine_selection import select
from qcontract_v0_preview.models import ProgramIR

def evaluate(program,plan,*,allow_native=False,max_work=2_000_000,references=None):
    if type(allow_native) is not bool:raise TypeError("explicit native opt-in")
    if type(max_work) is not int or not 1<=max_work<=2_000_000:raise ValueError("logical budget")
    if type(program) is not ProgramIR or type(plan) is not ContractIR or program.width!=plan.width:raise ValueError("matching plan")
    q=max_work//len(plan.claims);groups=defaultdict(list);out={}
    for c in plan.claims:
        r=select(program,ContractIR(plan.width,(c,)),engine="auto")
        groups[r.engine].append(c)
    def row(c,route,status,reason=None,work=None):
        out[c.name]={"name":c.name,"route":route,"verdict":status,"reason":reason,"quota":q,"logical_work":work}
    for route,claims in groups.items():
        if route=="unsupported":
            for c in claims:row(c,route,"UNSUPPORTED","outside admitted width or gate/domain profile",0)
        elif route=="native" and not allow_native:
            for c in claims:row(c,route,None,"native not authorized")
        elif route=="native" and importlib.util.find_spec("qcontract") is None:
            for c in claims:row(c,route,None,"native dependency absent")
        elif q==0:
            for c in claims:row(c,route,"INCONCLUSIVE","zero quota",0)
        else:
            batch=ContractIR(plan.width,tuple(claims))
            got=verify(program,batch,engine=route,max_work=q*len(claims),references=references)
            for c,v in zip(claims,got,strict=True):
                assert c.name==v.name and v.quota==q
                row(c,route,v.status,work=v.logical_work)
    rows=[out[c.name] for c in plan.claims]
    return {"program":program.digest,"contract":plan.digest,"requested_work":max_work,
            "quota_per_claim":q,"allocated_work":q*len(rows),"native_opt_in":allow_native,
            "accepted":all(r["verdict"]=="PASS" for r in rows),"rows":rows}

def main():
    native=importlib.util.find_spec("qcontract") is not None
    assert native==("--native" in sys.argv)
    rows=[]
    for n in (2,8,64,128,1024):
        label=Observable(n,0,1)
        plan=ContractIR(n,(state_eigen("zero",observable=label),NamedDomain("workspace",CleanInput((0,)))))
        for fault in (False,True):
            p=Circuit(n)
            if fault:p.x(0)
            p=p.snapshot();old=select(p,plan,engine="auto").engine
            report=evaluate(p,plan,allow_native=native)
            actual=[r["verdict"] for r in report["rows"]]
            want="FAIL" if fault else "PASS"
            assert actual[0]==want
            if n>64:assert actual[1]=="UNSUPPORTED"
            elif native:assert actual[1]==want
            else:assert actual[1] is None
            assert report["accepted"]==(native and n<=64 and not fault)
            for c,r in zip(plan.claims,report["rows"]):
                if r["verdict"] is not None and r["route"]!="unsupported":
                    v=verify(p,ContractIR(n,(c,)),engine=r["route"],max_work=r["quota"])[0]
                    assert (v.status,v.quota)==(r["verdict"],r["quota"])
            blocked=evaluate(p,plan,allow_native=False)
            assert not blocked["accepted"]
            if not native and n<=64:
                absent=evaluate(p,plan,allow_native=True)
                assert absent["rows"][0]["verdict"]==want and absent["rows"][1]["reason"]=="native dependency absent"
                assert not absent["accepted"]
            rows.append({"width":n,"fault":fault,"whole_plan_route":old,"report":report})
    p=Circuit(2).h(0).snapshot()
    plan=ContractIR(2,(state_eigen("plus",observable=Observable.from_label("IX")),NamedDomain("workspace",CleanInput((1,)))))
    exhausted=evaluate(p,plan,allow_native=native,max_work=1)
    assert exhausted["allocated_work"]==0 and not exhausted["accepted"]
    assert exhausted["rows"][0]["verdict"]=="INCONCLUSIVE"
    # Explicit non-Clifford route; no attempt to use a Clifford verifier.
    p=Circuit(2).h(0).t(0).snapshot()
    report=evaluate(p,plan,allow_native=native)
    assert all(r["route"]=="native" for r in report["rows"])
    assert not report["accepted"]
    if native:assert [r["verdict"] for r in report["rows"]]==["FAIL","PASS"]
    else:assert all(r["verdict"] is None for r in report["rows"])
    # References: malformed or missing identity must not be silently accepted.
    ref=Circuit(2).snapshot()
    plan=ContractIR(2,(NamedDomain("equivalent",Equivalent(Reference(2,ref.digest))),))
    if native:
        try:evaluate(ref,plan,allow_native=True)
        except ValueError:pass
        else:raise AssertionError("missing reference accepted")
        assert evaluate(ref,plan,allow_native=True,references={ref.digest:ref})["accepted"]
    else:assert not evaluate(ref,plan,allow_native=True)["accepted"]
    print(json.dumps({"scope":"prototype mixed plan partition, no API or mathematical domain expansion; budget units differ by engine",
        "native_installed":native,"cases":rows,"zero_quota":exhausted,"nonclifford":report},indent=2))
if __name__=="__main__":main()
