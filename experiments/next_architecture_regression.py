"""Frozen-scope architecture regression: mixed domains and cache parity."""
import json,sys,random
from fractions import Fraction
from unittest.mock import patch
from qcontract_v0_preview import Circuit,Observable,ContractIR,state_eigen,transition,verify
from qcontract_v0_preview.domains import (NamedDomain,CleanInput,Equivalent,Reference,RelativeAction,Separable,ZBranch,Dyadic,SumTransition,NoiseAfter,Correctable)
from qcontract_v0_preview.next_session import VerificationSession
from qcontract_v0_preview.portable_clifford import produce
from qcontract_v0_preview.portable_report import check_report
from qcontract_v0_preview.wide_clifford import image

def mixed(native):
    count=0;rows=[]
    p=Circuit(2).snapshot()
    ref=Reference(2,p.digest);z=Observable.from_label("IZ");i=Observable.from_label("II")
    claims=(state_eigen("state",observable=z),
        NamedDomain("clean",CleanInput((0,))),NamedDomain("equiv",Equivalent(ref,strict=True)),
        NamedDomain("relative",RelativeAction(ref,(0,))),NamedDomain("separable",Separable(1)),
        NamedDomain("branch",ZBranch(0,0,z,Dyadic(1,0,0),Dyadic(1,0,0))),
        NamedDomain("sum",SumTransition(((z,Fraction(1)),),((z,Fraction(1)),))),
        NamedDomain("noise",NoiseAfter(z,z,((i,1),),1)),
        NamedDomain("correctable",Correctable((z,),(i,z))),
        transition("transition",before=z,after=z))
    references={p.digest:p}
    for program in (p,Circuit(2).x(0).snapshot(),Circuit(2).h(0).cx(0,1).snapshot(),Circuit(2).t(0).snapshot()):
        for order in (claims,claims[::-1]):
            plan=ContractIR(2,order)
            for budget in (1,100,2000000):
                s=VerificationSession(allow_native=native)
                r=s.evaluate(program,plan,max_work=budget,references=references,evidence=True)
                assert [x.name for x in r.rows]==[c.name for c in order]
                q=budget//len(order);assert all(x.quota==q for x in r.rows)
                assert r.accepted==all(x.verdict=="PASS" for x in r.rows)
                assert not r.portable_evidence_complete
                for route in ("wide-clifford","native"):
                    subset=tuple(c for c,row in zip(order,r.rows) if row.route==route)
                    rr=[x for x in r.rows if x.route==route]
                    if subset and q and (route=="wide-clifford" or native):
                        expected=verify(program,ContractIR(2,subset),engine=route,max_work=q*len(subset),references=references)
                        assert [(x.verdict,x.logical_work) for x in rr]==[(x.status,x.logical_work) for x in expected]
                    elif route=="native" and not native:
                        assert all(x.verdict is None for x in rr)
                    else:assert all(x.verdict=="INCONCLUSIVE" for x in rr)
                if r.wide_evidence is not None:
                    subset=tuple(c for c,row in zip(order,r.rows) if row.route=="wide-clifford")
                    assert check_report(program,ContractIR(2,subset),r.wide_evidence).status==r.wide_evidence_status
                    assert check_report(program,plan,r.wide_evidence).status=="invalid"
                assert s.evaluate(program,plan,max_work=budget,references=references,evidence=True)==r
                count+=len(order);rows.append({"program":program.digest,"budget":budget,"rows":[x.verdict for x in r.rows]})
    if native:
        s=VerificationSession(allow_native=True);plan=ContractIR(2,claims)
        for bad in ({},{p.digest:Circuit(2).x(0).snapshot()},{p.digest:Circuit(3).snapshot()}):
            try:s.evaluate(p,plan,references=bad)
            except ValueError:pass
            else:raise AssertionError("bad reference accepted")
            count+=1
        assert s.evaluate(p,plan,references=references).rows[2].verdict=="PASS"
        count+=1
    else:
        with patch("qcontract_v0_preview.next_session.verify",side_effect=AssertionError("unexpected native call")):
            r=VerificationSession(allow_native=True).evaluate(p,ContractIR(2,claims),references=references)
            assert r.rows[2].reason=="native dependency absent"
        count+=1
    return count,rows

def compositions():
    rng=random.Random(912);count=0
    for n in (2,64,1024):
        for length in (2,8,32):
            for rep in range(4):
                programs=[]
                for j in range(length):
                    c=Circuit(n)
                    for _ in range(rng.randrange(0,9)):
                        g=rng.choice(("h","s","sdg","x","z","cx"))
                        c.append(g,*rng.sample(range(n),2 if g=="cx" else 1))
                    programs.append(c.snapshot())
                after=Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2))
                leaves=[]
                for j,p in reversed(list(enumerate(programs))):
                    before=image(p,after).image
                    c=transition(str(j),before=before,after=after)
                    leaves.append((p,c,produce(p,c)));after=before
                leaves=tuple(reversed(leaves));s=VerificationSession()
                linear=s.compose(leaves,incremental=False);cold=s.compose(leaves);hot=s.compose(leaves)
                assert linear.status==cold.status==hot.status=="valid"
                assert (linear.program,linear.claim)==(cold.program,cold.claim)==(hot.program,hot.claim)
                assert cold.replayed_steps==linear.checked_steps and hot.replayed_steps==0 and hot.hits==length
                assert s.evaluate(hot.program,ContractIR(n,(hot.claim,))).accepted
                p,c,raw=leaves[-1];tamper=leaves[:-1]+((p,c,b"{}"),)
                bad_width=leaves[:-1]+((Circuit(n+1 if n<1024 else n-1).snapshot(),c,raw),)
                for seq,budget in ((tamper,2000000),(bad_width,2000000),(leaves,max(1,linear.checked_steps-1))):
                    assert s.compose(seq,max_work=budget).status==s.compose(seq,max_work=budget,incremental=False).status
                s.clear();assert s.compose(leaves).hits==0
                count+=8
    return count

if __name__=="__main__":
    native="--native" in sys.argv
    c,rows=mixed(native)
    print(json.dumps({"native":native,"mixed_claim_controls":c,"composition_controls":compositions(),"rows":rows,
        "scope":"existing ten contract families, grouped vs legacy same route/budget, random composition parity; no new semantics"},indent=2))
