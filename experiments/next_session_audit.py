"""Integrated benchmark and security controls, trusted process, shared CI."""
import json,random,time,statistics,sys
from qcontract_v0_preview import Circuit,Observable,ContractIR,state_eigen,transition,verify
from qcontract_v0_preview.domains import NamedDomain,CleanInput
from qcontract_v0_preview.next_session import VerificationSession
from qcontract_v0_preview.portable_report import make_report,check_report
from qcontract_v0_preview.portable_clifford import produce

def audit():
    s=VerificationSession();p=Circuit(2).h(0).cx(0,1).snapshot()
    c=state_eigen("coherence",observable=Observable.from_label("XX"))
    plan=ContractIR(2,(c,))
    r=s.evaluate(p,plan,evidence=True)
    assert r.accepted and r.portable_evidence_complete
    assert json.loads(r.summary())["portable_evidence_complete"]
    mixed=ContractIR(2,(c,NamedDomain("ancilla",CleanInput((1,)))))
    mr=s.evaluate(p,mixed,evidence=True)
    assert mr.wide_evidence_status=="valid" and not mr.portable_evidence_complete
    assert mr.wide_contract_digest==plan.digest and not mr.accepted
    assert check_report(p,mixed,mr.wide_evidence).status=="invalid"
    altered=p.then(Circuit(2).z(0).snapshot())
    assert check_report(altered,plan,r.wide_evidence).status=="invalid"
    assert not s.evaluate(altered,plan,evidence=True).accepted
    limited=s.evaluate(p,plan,evidence=True,max_work=1)
    assert not limited.accepted and not limited.portable_evidence_complete
    assert not s.evaluate(p,plan).portable_evidence_complete
    assert s.evaluate(p,plan,evidence=True)==r
    # Test exact keys, including claim name and certificate, eviction and tiny byte budget.
    z=Observable.from_label("Z");x=Observable.from_label("X")
    q=Circuit(1).h(0).snapshot()
    a=transition("a",before=z,after=x);b=transition("b",before=x,after=z)
    leaves=((q,a,produce(q,a)),(q,b,produce(q,b)))
    cap=VerificationSession(cache_entries=1)
    assert cap.compose(leaves).replayed_steps==2
    assert cap.compose(leaves).hits==0
    tiny=VerificationSession(cache_bytes=1)
    assert tiny.compose(leaves).status=="valid" and tiny.compose(leaves).hits==0
    full=VerificationSession();assert full.compose(leaves).hits==0
    assert full.compose(leaves).hits==2
    assert full.compose(leaves,max_work=1).status=="exhausted"
    aa=transition("renamed",before=z,after=x)
    assert full.compose(((q,aa,leaves[0][2]),leaves[1])).status=="invalid"
    assert full.compose(((q,aa,produce(q,aa)),leaves[1])).hits==1
    full.clear();assert full.compose(leaves).hits==0
    return {"complete_and_partial_evidence":True,"stale_report_rejected":True,"budget_preserved":True,"cache_eviction":True,"byte_cap":True,"claim_identity":True,"clear":True}

def boundary_and_soak():
    """Exact limits and repeated reuse; no wall-clock or RSS guarantee."""
    from collections import Counter
    from qcontract_v0_preview.models import ProgramIR,Operation,MAX_GATES,MAX_WIRES
    from qcontract_v0_preview.portable_clifford import MAX_TRACE
    counts=Counter()
    def rejects(exc,fn):
        try:fn()
        except exc:counts["exception_class"]+=1
        else:raise AssertionError("expected "+exc.__name__)

    s=VerificationSession()
    z=Observable.from_label("Z")
    claim=state_eigen("z",observable=z)
    plan=ContractIR(1,(claim,))
    op=Operation("z",(0,))
    for n in (0,1,MAX_TRACE-1,MAX_TRACE,MAX_TRACE+1,MAX_GATES):
        p=ProgramIR(1,(op,)*n)
        r=s.evaluate(p,plan,max_work=max(1,n),evidence=n<=MAX_TRACE+1)
        assert r.accepted and r.rows[0].logical_work==n
        counts["gate_boundary"]+=1
        if n<=MAX_TRACE+1:
            assert r.portable_evidence_complete==(n<=MAX_TRACE)
            assert check_report(p,plan,r.wide_evidence).status==("valid" if n<=MAX_TRACE else "partial")
            counts["trace_boundary"]+=1
        if n>1:
            low=s.evaluate(p,plan,max_work=n-1)
            assert not low.accepted and low.rows[0].verdict=="INCONCLUSIVE"
            counts["work_boundary"]+=1
    rejects(ValueError,lambda:ProgramIR(1,(op,)*(MAX_GATES+1)))
    for n in (0,MAX_WIRES+1,True):
        rejects(ValueError,lambda:ProgramIR(n))
    p=ProgramIR(1)
    for n in (1,63,64):
        many=ContractIR(1,tuple(state_eigen(str(i),observable=z) for i in range(n)))
        for budget in (1,n,2_000_000):
            r=s.evaluate(p,many,max_work=budget)
            assert r.accepted==(budget>=n)
            assert all(row.quota==budget//n and row.logical_work==0 for row in r.rows)
            counts["claim_quota_boundary"]+=1
    rejects(ValueError,lambda:ContractIR(1,()))
    rejects(ValueError,lambda:ContractIR(1,tuple(state_eigen(str(i),observable=z) for i in range(65))))
    for bad in (0,2_000_001,True,1.0,None):
        rejects(ValueError,lambda:s.evaluate(p,plan,max_work=bad))
        rejects(ValueError,lambda:s.compose((),max_work=bad))
    for bad in (0,257,True,1.0,None):
        rejects(ValueError,lambda:VerificationSession(cache_entries=bad))
    for bad in (0,16_000_001,True,1.0,None):
        rejects(ValueError,lambda:VerificationSession(cache_bytes=bad))
    rejects(TypeError,lambda:VerificationSession(allow_native=1))
    rejects(TypeError,lambda:s.evaluate(p,plan,evidence=1))
    rejects(TypeError,lambda:s.compose((),incremental=1))
    rejects(ValueError,lambda:s.evaluate(ProgramIR(2),plan))
    rejects(ValueError,lambda:s.compose(()))
    rejects(ValueError,lambda:s.compose([]))
    p=ProgramIR(1,(op,))
    leaf_claim=transition("leaf",before=z,after=z)
    raw=produce(p,leaf_claim)
    leaf=(p,leaf_claim,raw)
    for length in (1,255,256):
        leaves=(leaf,)*length
        for incremental in (False,True):
            r=s.compose(leaves,max_work=length,incremental=incremental)
            assert r.status=="valid" and len(r.program.operations)==length
            counts["chain_boundary"]+=1
            if length>1:
                assert s.compose(leaves,max_work=length-1,incremental=incremental).status=="exhausted"
                counts["chain_quota_boundary"]+=1
    rejects(ValueError,lambda:s.compose((leaf,)*257))
    # Distinct named leaves exercise eviction, followed by an immediate hit.
    # Repeated program replacements exercise the single prepared slot.
    fixtures=[]
    for i in range(8):
        q=ProgramIR(1,(op,)*(i+1))
        c=transition("leaf"+str(i),before=z,after=z)
        fixtures.append((q,c,produce(q,c)))
    s=VerificationSession(cache_entries=4)
    started=time.perf_counter()
    for i in range(1024):
        q,c,raw=fixtures[i%8]
        assert s.evaluate(q,plan).accepted
        assert s.compose(((q,c,raw),)).hits==0
        r=s.compose(((q,c,raw),))
        assert r.status=="valid" and r.hits==1 and r.logical_steps==len(q.operations) and r.replayed_steps==0
        counts["soak_iterations"]+=1
        if i%64==63:
            s.clear()
            counts["soak_clear"]+=1
    elapsed=time.perf_counter()-started
    return {"counts":dict(counts),"total":sum(counts.values()),"soak_seconds":elapsed,
            "scope":"1024 sequential iterations, no concurrency or memory ceiling claim"}


def main():
    controls=audit();boundaries=boundary_and_soak();rows=[];rng=random.Random(411)
    for n in (64,256,1024):
        for claims in (2,8):
            c=Circuit(n).h(0)
            for i in range(1,n):c.cx(0,i)
            p=c.snapshot()
            plan=ContractIR(n,tuple(state_eigen(str(i),observable=Observable(n,0,1|(1<<(i+1)))) for i in range(claims)))
            s=VerificationSession();base=verify(p,plan);report=s.evaluate(p,plan)
            assert [r.verdict for r in report.rows]==[r.status for r in base]
            evidence=s.evaluate(p,plan,evidence=True)
            assert evidence.portable_evidence_complete
            def prior_evidence():
                r=make_report(p,plan);return check_report(p,plan,r)
            fns={"legacy_verify":lambda:verify(p,plan),"session_cold":lambda:VerificationSession().evaluate(p,plan),
                 "session_warm":lambda:s.evaluate(p,plan),"session_summary":lambda:s.evaluate(p,plan).summary(),
                 "legacy_evidence":prior_evidence,"session_evidence":lambda:s.evaluate(p,plan,evidence=True)}
            samples={k:[] for k in fns}
            for f in fns.values():f()
            for _ in range(7):
                order=list(fns);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();fns[k]();samples[k].append((time.perf_counter_ns()-start)/1000)
            rows.append({"width":n,"claims":claims,"median_us":{k:statistics.median(v) for k,v in samples.items()},
                         "samples_us":samples,"report_bytes":len(evidence.wide_evidence)})
    print(json.dumps({"scope":"shared Linux CI; GHZ, different return structures; legacy evidence generation+replay vs session verification+generation+replay; no native performance claim","controls":controls,"boundaries":boundaries,"rows":rows,"python":sys.version},indent=2))
if __name__=="__main__":main()
