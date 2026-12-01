"""Installed next candidate acceptance and negative controls."""
import json,sys,random
from qcontract import Circuit,Observable,ContractIR,state_eigen,transition,verify
from qcontract.domains import NamedDomain,CleanInput,Equivalent,Reference
from qcontract.next_session import VerificationSession
from qcontract.portable_clifford import produce
from qcontract.portable_report import check_report
from qcontract.wide_clifford import image
def main():
    native="--native" in sys.argv
    session=VerificationSession(allow_native=native);checks=0
    for n in (2,8,64,128,1024):
        for fault in (False,True):
            p=Circuit(n)
            if fault:p.x(0)
            p=p.snapshot()
            c=state_eigen("zero",observable=Observable(n,0,1))
            plan=ContractIR(n,(c,NamedDomain("clean",CleanInput((0,)))))
            r=session.evaluate(p,plan,evidence=True)
            want="FAIL" if fault else "PASS"
            assert r.rows[0].verdict==want and r.wide_evidence_status=="valid"
            assert r.rows[1].verdict==(want if n<=64 and native else "UNSUPPORTED" if n>64 else None)
            assert r.accepted==(native and n<=64 and not fault)
            assert check_report(p,ContractIR(n,(c,)),r.wide_evidence).rows[0].verdict==want
            assert not session.evaluate(p,plan,max_work=1).accepted
            assert session.evaluate(p,plan,evidence=True)==r
            checks+=6
    rng=random.Random(820)
    for n in (2,64,1024):
        for seed in range(12):
            p=Circuit(n)
            for _ in range(32):
                g=rng.choice(("h","s","sdg","x","z","cx"))
                p.append(g,*rng.sample(range(n),2 if g=="cx" else 1))
            p=p.snapshot();after=Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2))
            actual=image(p,after).image
            plan=ContractIR(n,(transition("exact",before=actual,after=after),
                transition("negative",before=Observable(n,actual.x,actual.z,actual.sign^1),after=after)))
            for q in (1,16,64,2000000):
                r=session.evaluate(p,plan,max_work=q)
                assert [(v.verdict,v.logical_work,v.quota) for v in r.rows]==[(v.status,v.logical_work,v.quota) for v in verify(p,plan,max_work=q)]
                checks+=2
    p=Circuit(2).h(0).t(0).snapshot();plan=ContractIR(2,(state_eigen("phase",observable=Observable.from_label("IX")),))
    r=session.evaluate(p,plan,evidence=True)
    assert r.rows[0].verdict==("FAIL" if native else None) and r.wide_evidence is None and not r.accepted
    if not native:
        r=VerificationSession(allow_native=True).evaluate(p,plan)
        assert r.rows[0].reason=="native dependency absent" and not r.accepted
    checks+=2
    # Explicit native dispatch is exercised in both installed profiles.
    bell=Circuit(2).h(0).cx(0,1).snapshot()
    named=ContractIR.states(2,XX="XX",ZZ="ZZ")
    explicit=VerificationSession(allow_native=True)
    for program in (bell,Circuit.from_program(bell).z(0).snapshot()):
        r=explicit.evaluate(program,named,engine="native",evidence=True)
        assert all(v.route=="native" for v in r.rows)
        assert r.wide_evidence is None and not r.portable_evidence_complete
        if native:
            direct=verify(program,named,engine="native")
            assert [(v.name,v.verdict,v.quota,v.logical_work) for v in r.rows]==[(v.name,v.status,v.quota,v.logical_work) for v in direct]
            assert r.accepted==(program==bell)
        else:
            assert all(v.verdict is None and v.reason=="native dependency absent" for v in r.rows)
            assert not r.accepted
        checks+=4
    z,x=map(Observable.from_label,("Z","X"))
    leaves=[]
    for i in range(64):
        p=Circuit(1).h(0).snapshot()
        c=transition(str(i),before=z if i%2==0 else x,after=x if i%2==0 else z)
        leaves.append((p,c,produce(p,c)))
    leaves=tuple(leaves)
    cold=session.compose(leaves);assert cold.status=="valid" and cold.replayed_steps==64
    p,c,raw=leaves[20];p=p.then(Circuit(1).h(0).h(0).snapshot())
    changed=leaves[:20]+((p,c,produce(p,c)),)+leaves[21:]
    hot=session.compose(changed);linear=session.compose(changed,incremental=False)
    assert hot.status=="valid" and (hot.program,hot.claim)==(linear.program,linear.claim)
    assert hot.hits==63 and hot.replayed_steps==3
    assert session.evaluate(hot.program,ContractIR(1,(hot.claim,)),evidence=True).accepted
    assert session.compose(changed,max_work=65).status=="exhausted"
    assert session.compose(changed[:20]+((p,c,raw),)+changed[21:]).status=="invalid"
    session.clear();assert session.compose(changed).replayed_steps==66
    checks+=7
    print(json.dumps({"status":"passed","native":native,"controls":checks,"incremental_hits":hot.hits,
                      "incremental_replayed_steps":hot.replayed_steps,"logical_steps":hot.logical_steps},indent=2))

def verified_execution_probe(native):
    from qcontract import Circuit, ContractIR, ExecutionPolicy
    from qcontract.next_session import VerificationSession
    from qcontract.execution_policy import execute
    p=Circuit(2).h(0).t(0).cx(0,1).snapshot()
    bad=Circuit.from_program(p).x(0).snapshot()
    plan=ContractIR.states(2,paired="ZZ")
    policy=ExecutionPolicy(max_support=4,max_work=1000)
    session=VerificationSession(allow_native=True)
    def reject(program,portable,message):
        try:session.execute_verified(program,plan,engine="native",require_portable=portable,execution_policy=policy)
        except ValueError as exc:assert message in str(exc),str(exc)
        else:raise AssertionError("unestablished native execution admitted")
    if native:
        r=session.execute_verified(p,plan,engine="native",require_portable=False,execution_policy=policy)
        assert r.report.accepted and not r.report.portable_evidence_complete
        assert (r.result,r.usage)==execute(p,policy)
        reject(p,True,"portable evidence unavailable")
        reject(bad,False,"FAIL")
    else:
        reject(p,False,"native dependency absent")

if __name__=="__main__":
    verified_execution_probe("--native" in __import__("sys").argv)
    main()
