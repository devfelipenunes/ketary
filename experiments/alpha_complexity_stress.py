"""Post-Alpha stress qualification. Numerical comparisons are not proofs.
Keep actual failures and resource boundaries; independent Stim/Qiskit oracles.
"""
import json, math, random, statistics, sys, time, traceback, importlib.metadata as md
from pathlib import Path
import numpy as np
import stim
from qiskit.quantum_info import Statevector, Operator
from qiskit.circuit.library import RXGate, RYGate, RZGate
from qcontract import ContractIR, Observable, transition
from qcontract.models import Operation, ProgramIR, canonical
from qcontract.next_session import VerificationSession
from qcontract.portable_report import check_report
from qcontract.execution_policy import execute, ExecutionPolicy
from qcontract.sparse_backend import ResourceLimit
from qcontract.qiskit_adapter import to_qiskit
from qcontract.variational import RotationLibrary, minimize_grid
NAMES={"h":"H","s":"S","sdg":"S_DAG","x":"X","z":"Z","cx":"CX"}
def need(ok,msg):
    if not ok:raise AssertionError(msg)
def timed(fn):
    t=time.perf_counter_ns();v=fn();return v,(time.perf_counter_ns()-t)/1e6
def random_program(n,k,seed,clifford=False):
    rng=random.Random(seed);gates=tuple(NAMES) if clifford else (*NAMES,"t","tdg")
    return ProgramIR(n,tuple(Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1))) for g in (rng.choice(gates) for _ in range(k))))
def tableau(p):
    c=stim.Circuit();c.append("I",[p.width-1])
    for o in p.operations:c.append(NAMES[o.gate],list(o.wires))
    return stim.Tableau.from_circuit(c)
def pauli(o):
    return stim.PauliString(("-" if o.sign else "+")+"".join("IXZY"[((o.x>>i)&1)+2*((o.z>>i)&1)] for i in range(o.width)))
def obs(p,n):
    x=z=0
    for i in range(n):
        a=p[i]
        if a in (1,2):x|=1<<i
        if a in (2,3):z|=1<<i
    need(p.sign in (1,-1),"Hermitian oracle")
    return Observable(n,x,z,int(p.sign==-1))
def rejects(fn,exc=ResourceLimit):
    try:fn()
    except exc:return
    raise AssertionError("expected resource/admission rejection")
def wide():
    for n,k,count in ((32,1024,64),(128,4096,64),(512,8192,32),(1024,16384,8),(1024,100000,1)):
        for seed in (17,31):
            p=random_program(n,k,seed,True);rng=random.Random(seed+n)
            tab,t=timed(lambda:tableau(p).inverse());claims=[]
            for i in range(count):
                after=Observable(n,rng.getrandbits(n),rng.getrandbits(n),i%2)
                before=obs(tab(pauli(after)),n)
                if i%4==3:before=Observable(n,before.x,before.z,1-before.sign)
                claims.append(transition(str(i),before=before,after=after))
            plan=ContractIR(n,tuple(claims));sess=VerificationSession()
            r,ms=timed(lambda:sess.evaluate(p,plan,engine="wide-clifford",evidence=True))
            expected=["FAIL" if i%4==3 else "PASS" for i in range(count)]
            need([x.verdict for x in r.rows]==expected,"independent Stim verdict parity")
            replay=check_report(p,plan,r.wide_evidence)
            need(replay.status in ("valid","partial"),"portable report replay")
            need(all(x.status!="valid" or x.verdict==e for x,e in zip(replay.rows,expected)),"replay parity")
            need(r.portable_evidence_complete==(replay.status=="valid"),"evidence admission mismatch")
            low=sess.evaluate(p,plan,engine="wide-clifford",max_work=1,evidence=False)
            need(not low.accepted and all(x.verdict=="INCONCLUSIVE" for x in low.rows),"warm cache quota bypass")
            altered=json.loads(r.wide_evidence);altered["program"]="0"*64
            need(check_report(p,plan,canonical(altered)).status=="invalid","tampered identity")
            yield dict(width=n,gates=k,claims=count,seed=seed,stim_ms=t,verification_ms=ms,evidence=replay.status,valid_rows=sum(x.status=="valid" for x in replay.rows),report_bytes=len(r.wide_evidence))
def dense():
    for n,k in ((6,1000),(8,4000),(10,3000),(12,976)):
        for seed in (17,31,79):
            p=random_program(n,k,seed);q=to_qiskit(p);ref,qt=timed(lambda:Statevector.from_instruction(q).data)
            pol=lambda arm:ExecutionPolicy(backend=arm,max_support=1<<n,max_work=k*(1<<n))
            result={}
            for arm in ("dense","dense-vector"):
                (v,u),ms=timed(lambda:execute(p,pol(arm)))
                a=np.asarray(v.amplitudes);delta=float(np.max(abs(a-ref)))
                need(delta<1e-9 and abs(float(np.vdot(a,a).real)-1)<1e-10,"state parity")
                need(u.work==k*(1<<n) and v.program_digest==p.digest,"resource accounting")
                need(sum(v.sample(1024,seed=seed).values())==1024,"sample count")
                rejects(lambda:execute(p,ExecutionPolicy(backend=arm,max_work=k*(1<<n)-1,max_support=1<<n)))
                result[arm]=dict(ms=ms,delta=delta)
            yield dict(width=n,gates=k,seed=seed,qiskit_ms=qt,arms=result)
def sparse():
    for n in (64,256,512,1024):
        for active in (1,8,12,16):
            # GHZ over disjoint blocks, independent analytic amplitudes.
            roots=tuple(range(active));ops=[Operation("h",(i,)) for i in roots]
            for i in range(active,n):ops.append(Operation("cx",(i%active,i)))
            # Phase on each root; amplitude is exp(i*pi*popcount/4)/sqrt(2^active).
            ops.extend(Operation("t",(i,)) for i in roots)
            p=ProgramIR(n,tuple(ops))
            # Large support at high width must respect work cap: record boundary explicitly.
            estimated=2*((1<<active)-1)+(n-active+active)*(1<<active)
            policy=ExecutionPolicy(backend="sparse",max_support=1<<active)
            if estimated>4_000_000:
                rejects(lambda:execute(p,policy));yield dict(width=n,active=active,status="work-cap-rejected",estimated_work=estimated);continue
            (v,u),ms=timed(lambda:execute(p,policy))
            masks=[sum(1<<i for i in range(j,n,active)) for j in roots]
            need(len(v.amplitudes)==1<<active and u.work==estimated,"support/work accounting")
            expected={0:1+0j}
            for mask in masks:
                expected.update({i|mask:a*complex(math.sqrt(.5),math.sqrt(.5)) for i,a in list(expected.items())})
            norm=math.sqrt(1<<active);delta=max(abs(a-expected[i]/norm) for i,a in v.amplitudes)
            need(delta<1e-9,"analytic phase parity")
            rejects(lambda:execute(p,ExecutionPolicy(backend="sparse",max_support=(1<<active)-1)))
            yield dict(width=n,active=active,support=len(v.amplitudes),work=u.work,ms=ms,delta=delta,status="evaluated")
def composition():
    for n,segments,k in ((16,32,128),(64,128,32),(128,256,16)):
        rng=random.Random(n);before=Observable(n,rng.getrandbits(n),rng.getrandbits(n))
        session=VerificationSession();leaves=[];cur=before
        for i in range(segments):
            p=random_program(n,k,i+n,True);after=obs(tableau(p)(pauli(cur)),n)
            leaves.append(session.certify_transition(p,transition(str(i),before=cur,after=after)));cur=after
        leaves=tuple(leaves)
        cold,ct=timed(lambda:session.compose(leaves))
        warm,wt=timed(lambda:session.compose(leaves))
        lin,lt=timed(lambda:session.compose(leaves,incremental=False))
        need(cold.status==warm.status==lin.status=="valid","chain status")
        need(cold.program==warm.program==lin.program and cold.claim==warm.claim==lin.claim,"composition parity")
        need(warm.logical_steps==segments*k and lin.checked_steps==segments*k,"logical cache charge")
        need(obs(tableau(lin.program)(pauli(before)),n)==cur,"independent composed image")
        need(session.compose(leaves,max_work=segments*k-1).status=="exhausted","cached budget bypass")
        p,c,raw=leaves[-1];bad=leaves[:-1]+((p,c,raw[:-1]+b"x"),)
        need(session.compose(bad).status!="valid","tampered cached leaf")
        yield dict(width=n,segments=segments,gates=segments*k,cold_ms=ct,warm_ms=wt,linear_ms=lt,warm_hits=warm.hits,replayed_steps=warm.replayed_steps)
def qaoa():
    # 12q p=3 on three independently seeded degree-varying graphs, exact optimum.
    n=12
    for seed in (17,31,79):
        rng=random.Random(seed);edges=sorted({(i,i+1) for i in range(n-1)}|{tuple(sorted(rng.sample(range(n),2))) for _ in range(20)})
        costs=np.array([sum(((i>>a)&1)!=((i>>b)&1) for a,b in edges) for i in range(1<<n)])
        optimum=int(max(costs))
        def program(params):
            ops=[Operation("h",(i,)) for i in range(n)]
            for gamma,beta in zip(params[::2],params[1::2]):
                for a,b in edges:
                    ops.append(Operation("cx",(a,b)))
                    ops.extend(Operation("t",(b,)) for _ in range(gamma))
                    ops.append(Operation("cx",(a,b)))
                for w in range(n):
                    ops.append(Operation("h",(w,)))
                    ops.extend(Operation("t",(w,)) for _ in range(beta))
                    ops.append(Operation("h",(w,)))
            return ProgramIR(n,tuple(ops))
        def score(params,arm):
            p=program(params)
            if arm=="qiskit":a=Statevector.from_instruction(to_qiskit(p)).data
            else:a=np.asarray(execute(p,ExecutionPolicy(backend="dense-vector"))[0].amplitudes)
            return -float(np.dot(abs(a)**2,costs))
        a,at=timed(lambda:minimize_grid(lambda p:score(p,"qcontract"),6,levels=4,max_evaluations=128,seed=seed))
        b,bt=timed(lambda:minimize_grid(lambda p:score(p,"qiskit"),6,levels=4,max_evaluations=128,seed=seed))
        need([p for p,_ in a.trace]==[p for p,_ in b.trace],"candidate drift")
        delta=max(abs(x-y) for (_,x),(_,y) in zip(a.trace,b.trace))
        need(delta<1e-9 and -a.loss<=optimum+1e-9,"objective parity")
        yield dict(width=n,p=3,seed=seed,edges=len(edges),evaluations=128,optimum=optimum,ratio=-a.loss/optimum,uniform=float(costs.mean())/optimum,qcontract_ms=at,qiskit_ms=bt,objective_delta=delta)
def synthesis():
    lib=RotationLibrary(max_depth=24,max_states=32768);rng=random.Random(9201)
    for axis,gate in zip("xyz",(RXGate,RYGate,RZGate)):
        for _ in range(24):
            angle=rng.uniform(-math.pi,math.pi)
            old=lib.synthesize(axis,angle,tolerance=.025)
            r,ms=timed(lambda:lib.synthesize(axis,angle,tolerance=.025,strategy="bounded_shortest"))
            a=Operator(gate(angle)).data;b=Operator(to_qiskit(r.program)).data
            a=a/np.sqrt(np.linalg.det(a));b=b/np.sqrt(np.linalg.det(b))
            delta=float(min(np.linalg.norm(a-b,2),np.linalg.norm(a+b,2)))
            need(abs(delta-r.estimated_error)<1e-9,"independent rotation error")
            need(r.within_tolerance==(r.estimated_error<=.025),"admission")
            if old.within_tolerance:need(r.within_tolerance and len(r.program.operations)<=len(old.program.operations),"incumbent regression")
            yield dict(axis=axis,angle=angle,admitted=r.within_tolerance,old_admitted=old.within_tolerance,error=delta,gates=len(r.program.operations),ms=ms)
def certificate_boundary():
    # Explicit trace boundary and report splitting; no new proof format.
    for n in (32,128,1024):
        for k in (4095,4096,4097):
            p=random_program(n,k,900+n+k,True)
            after=Observable(n,1,1);before=obs(tableau(p).inverse()(pauli(after)),n)
            plan=ContractIR(n,(transition("fixed",before=before,after=after),))
            sess=VerificationSession()
            r,ms=timed(lambda:sess.evaluate(p,plan,engine="wide-clifford",evidence=True))
            need(r.accepted,"verdict mismatch")
            need(r.portable_evidence_complete==(k<=4096),"unexpected trace boundary")
            if k>4096:rejects(lambda:r.require(evidence=True),ValueError)
            yield dict(kind="trace",width=n,gates=k,complete=r.portable_evidence_complete,bytes=len(r.wide_evidence),ms=ms)
    n=128;p=random_program(n,4096,1239,True);inv=tableau(p).inverse();rng=random.Random(193)
    claims=[]
    for i in range(64):
        a=Observable(n,rng.getrandbits(n),rng.getrandbits(n))
        claims.append(transition(str(i),before=obs(inv(pauli(a)),n),after=a))
    sess=VerificationSession()
    whole=sess.evaluate(p,ContractIR(n,tuple(claims)),engine="wide-clifford",evidence=True)
    need(whole.accepted,"whole verdict")
    for group in (8,16,32):
        complete=0;size=0;t=time.perf_counter_ns()
        for i in range(0,64,group):
            plan=ContractIR(n,tuple(claims[i:i+group]))
            r=sess.evaluate(p,plan,engine="wide-clifford",evidence=True)
            need(r.accepted,"partition verdict")
            checked=check_report(p,plan,r.wide_evidence)
            complete+=sum(row.status=="valid" for row in checked.rows);size+=len(r.wide_evidence)
        yield dict(kind="partition",width=n,gates=4096,claims=64,group=group,independently_replayed=complete,total_bytes=size,ms=(time.perf_counter_ns()-t)/1e6,whole_complete=whole.portable_evidence_complete)
def sparse_boundary():
    for n in (32,128,1024):
        p=ProgramIR(n,tuple(Operation("h",(i,)) for i in range(16)))
        (v,u),ms=timed(lambda:execute(p,ExecutionPolicy(backend="sparse",max_support=65536)))
        need(len(v.amplitudes)==65536 and u.peak_support==65536,"support maximum")
        need(all(i==j and abs(a-1/256)<1e-12 for j,(i,a) in enumerate(v.amplitudes)),"analytic maximum support")
        rejects(lambda:execute(p,ExecutionPolicy(backend="sparse",max_support=65535)))
        expanded=ProgramIR(n,p.operations+(Operation("h",(16,)),))
        rejects(lambda:execute(expanded,ExecutionPolicy(backend="sparse",max_support=65536)))
        yield dict(width=n,support=65536,work=u.work,ms=ms,one_below_rejected=True,one_extra_h_rejected=True)
def scalable_evidence():
    # Diagnostic only: existing certificates vs a checkpoint witness whose
    # independent checker recomputes EVERY gate. Not a succinct proof.
    from qcontract.portable_clifford import independent_step
    from hashlib import sha256
    def encoded(o):return [o.x,o.z,o.sign]
    def verify_checkpoints(program,claim,raw,*,max_work):
        if len(raw)>1_000_000:return "invalid"
        try:
            obj=json.loads(raw)
            if canonical(obj)!=raw or set(obj)!={"schema","program","claim","chunk","points"}:return "invalid"
            if obj["schema"]!="experimental-checkpoints/v1" or obj["program"]!=program.digest or canonical(obj["claim"])!=canonical(claim.to_data()):return "invalid"
            if claim.domain!="transition" or type(obj["chunk"]) is not int or not 1<=obj["chunk"]<=4096:return "invalid"
            if any(o.gate not in NAMES for o in program.operations):return "unavailable"
            if len(program.operations)>max_work:return "exhausted"
            expected=(len(program.operations)+obj["chunk"]-1)//obj["chunk"]
            if type(obj["points"]) is not list or len(obj["points"])!=expected:return "invalid"
            cur=claim.after;idx=0
            for j,op in enumerate(reversed(program.operations),1):
                cur=independent_step(cur,op)
                if j%obj["chunk"]==0 or j==len(program.operations):
                    if canonical(obj["points"][idx])!=canonical([j,*encoded(cur)]):return "invalid"
                    idx+=1
            return "valid" if cur==claim.before else "refuted"
        except (ValueError,TypeError,KeyError,RecursionError,OverflowError):return "invalid"
    for n,k in ((32,8192),(128,32768),(512,32768),(1024,100000)):
        for seed in (17,31):
            p=random_program(n,k,seed+4000,True);rng=random.Random(n+seed)
            before=Observable(n,rng.getrandbits(n),rng.getrandbits(n),seed%2)
            after=obs(tableau(p)(pauli(before)),n)
            claim=transition("original",before=before,after=after)
            # Produce intermediate points with external Stim, not replay.
            # Segment direction follows U_i P_i U_i^dagger = P_{i+1}.
            sess=VerificationSession();leaves=[];points=[];cur=before;chunk=4096;raw_bytes=0
            start=time.perf_counter_ns()
            # Equal segments from the END make reverse replay checkpoints agree.
            cuts=list(range(k,0,-chunk));cuts=sorted([0,*cuts])
            for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
                part=ProgramIR(n,p.operations[a:b])
                nxt=obs(tableau(part)(pauli(cur)),n)
                leaf=sess.certify_transition(part,transition(str(i),before=cur,after=nxt))
                raw_bytes+=len(leaf[2]);leaves.append(leaf)
                need(raw_bytes<=128_000_000,"diagnostic evidence byte cap")
                points.append([k-a,*encoded(cur)]);cur=nxt
            need(cur==after,"external segment composition")
            prep_ms=(time.perf_counter_ns()-start)/1e6
            leaves=tuple(leaves)
            traditional,traditional_ms=timed(lambda:sess.compose(leaves,incremental=False))
            need(traditional.status==("valid" if raw_bytes<=16_000_000 else "unavailable"),"composition admission")
            if traditional.status=="valid":need(traditional.program==p and traditional.claim.before==before and traditional.claim.after==after and traditional.checked_steps==k,"composition identity")
            witness=canonical(dict(schema="experimental-checkpoints/v1",program=p.digest,claim=claim.to_data(),chunk=chunk,points=list(reversed(points))))
            status,check_ms=timed(lambda:verify_checkpoints(p,claim,witness,max_work=k))
            need(status=="valid","full independent checkpoint replay")
            need(verify_checkpoints(p,claim,witness,max_work=k-1)=="exhausted","budget bypass")
            mutated=json.loads(witness);mutated["points"][-1][-1]^=1
            need(verify_checkpoints(p,claim,canonical(mutated),max_work=k)=="invalid","checkpoint tamper")
            mutated=json.loads(witness);mutated["points"].reverse()
            need(verify_checkpoints(p,claim,canonical(mutated),max_work=k)=="invalid","reordered checkpoints")
            altered=ProgramIR(n,p.operations[:-1]+(Operation("x",(0,)),))
            if altered!=p:need(verify_checkpoints(altered,claim,witness,max_work=k)=="invalid","program substitution")
            bad=transition("original",before=Observable(n,before.x,before.z,1-before.sign),after=after)
            mutated=json.loads(witness);mutated["claim"]=bad.to_data()
            need(verify_checkpoints(p,bad,canonical(mutated),max_work=k)=="refuted","false endpoint acceptance")
            yield dict(width=n,gates=k,seed=seed,segments=len(leaves),legacy_bytes=raw_bytes,legacy_status=traditional.status,legacy_ms=traditional_ms,checkpoint_bytes=len(witness),checkpoint_ms=check_ms,prep_ms=prep_ms,checked_steps=k,checkpoint_sha256=sha256(witness).hexdigest(),tamper_rejected=True)
def multi_evidence():
    # Compare bare independent recomputation against checkpoint transport.
    # This tests a prototype envelope, not a new SDK public proof format.
    from qcontract.portable_clifford import independent_step
    from qcontract.models import unique_object
    def replay_all(p,plan,raw,cap):
        if type(cap) is not int or not 1<=cap<=2_000_000:raise ValueError("budget")
        count=len(p.operations)*len(plan.claims)
        if count>cap:return "exhausted",[]
        if any(o.gate not in NAMES for o in p.operations):return "unsupported",[]
        payload=None
        if raw is not None:
            try:
                if type(raw) is not bytes or len(raw)>8_000_000:return "invalid",[]
                payload=json.loads(raw,object_pairs_hook=unique_object)
                if type(payload) is not dict or set(payload)!={"schema","program","contract","chunk","points"} or canonical(payload)!=raw:return "invalid",[]
                if payload["schema"]!="experimental-multi-checkpoint/v1" or payload["program"]!=p.digest or payload["contract"]!=plan.digest:return "invalid",[]
                chunk=payload["chunk"];points=payload["points"]
                if type(chunk) is not int or not 1<=chunk<=4096 or type(points) is not list or len(points)!=len(plan.claims):return "invalid",[]
                if any(type(row) is not list or len(row)!=(len(p.operations)+chunk-1)//chunk for row in points):return "invalid",[]
            except (ValueError,TypeError,RecursionError,OverflowError):return "invalid",[]
        verdicts=[]
        for i,claim in enumerate(plan.claims):
            cur=claim.after;j=0
            for step,o in enumerate(reversed(p.operations),1):
                cur=independent_step(cur,o)
                if payload is not None and (step%chunk==0 or step==len(p.operations)):
                    if canonical(points[i][j])!=canonical([step,cur.x,cur.z,cur.sign]):return "invalid",[]
                    j+=1
            verdicts.append("PASS" if cur==claim.before else "FAIL")
        return "valid",verdicts
    for n,k,count in ((128,4096,64),(512,32768,16),(1024,100000,16)):
        p=random_program(n,k,792+n,True);rng=random.Random(n);chunk=4096
        claims=[];points=[]
        # External Stim derives every intermediate in reverse order.
        invs=[tableau(ProgramIR(n,p.operations[max(0,b-chunk):b])).inverse() for b in range(k,0,-chunk)]
        start=time.perf_counter_ns()
        for i in range(count):
            a=Observable(n,rng.getrandbits(n),rng.getrandbits(n),i%2);cur=a;row=[]
            for j,inv in enumerate(invs):
                cur=obs(inv(pauli(cur)),n);row.append([min((j+1)*chunk,k),cur.x,cur.z,cur.sign])
            before=cur if i%4!=3 else Observable(n,cur.x,cur.z,cur.sign^1)
            claims.append(transition(str(i),before=before,after=a));points.append(row)
        plan=ContractIR(n,tuple(claims));cap=k*count
        raw=canonical(dict(schema="experimental-multi-checkpoint/v1",program=p.digest,contract=plan.digest,chunk=chunk,points=points))
        prep=(time.perf_counter_ns()-start)/1e6
        expected=["FAIL" if i%4==3 else "PASS" for i in range(count)]
        bare,bt=timed(lambda:replay_all(p,plan,None,cap))
        checked,ct=timed(lambda:replay_all(p,plan,raw,cap))
        need(bare==checked==("valid",expected),"full multi-claim replay")
        need(replay_all(p,plan,raw,cap-1)==("exhausted",[]),"aggregate quota")
        bad=json.loads(raw);bad["points"][0][0][-1]^=1
        need(replay_all(p,plan,canonical(bad),cap)==("invalid",[]),"altered checkpoint")
        bad=json.loads(raw);bad["points"].pop()
        need(replay_all(p,plan,canonical(bad),cap)==("invalid",[]),"missing claim")
        reordered=ContractIR(n,tuple(reversed(plan.claims)))
        need(replay_all(p,reordered,raw,cap)==("invalid",[]),"claim ordering")
        yield dict(width=n,gates=k,claims=count,work=cap,correct=count,checkpoint_bytes=len(raw),bare_ms=bt,checkpoint_ms=ct,prep_ms=prep,negative_claims=expected.count("FAIL"))
def native_clifford_t():
    # Native exact verification on the frozen qualified Alpha bundle.
    # C D C† with D diagonal T phases: conjugated Z commutes, conjugated
    # X does not unless all phases cancel. No statevector at large widths.
    from qcontract import verify
    from qiskit.quantum_info import Pauli
    for n in (4,8,16,32,64):
        for sites in (1,2,4,8,12):
            if sites>n:continue
            for mode in ("distributed","cancelled"):
                c=random_program(n,4*n,771+n+sites,True)
                ops=tuple(Operation("t",(i,)) for i in range(sites))
                if mode=="cancelled":ops+=tuple(Operation("tdg",(i,)) for i in reversed(range(sites)))
                p=c.adjoint().then(ProgramIR(n,ops)).then(c)
                tab=tableau(c);mask=(1<<sites)-1
                z=obs(tab(pauli(Observable(n,0,mask))),n)
                x=obs(tab(pauli(Observable(n,mask,0))),n)
                wrong=Observable(n,z.x,z.z,z.sign^1)
                plan=ContractIR(n,(transition("commuting",before=z,after=z),transition("phase",before=x,after=x),transition("wrong-sign",before=wrong,after=z)))
                expected=["PASS","PASS" if mode=="cancelled" else "FAIL","FAIL"]
                if n<=8:
                    u=Operator(to_qiskit(p)).data
                    for claim,want in zip(plan.claims,expected):
                        def mat(o):
                            return Pauli(("-" if o.sign else "+")+"".join("IXZY"[((o.x>>i)&1)+2*((o.z>>i)&1)] for i in reversed(range(n)))).to_matrix()
                        delta=np.max(abs(u.conj().T@mat(claim.after)@u-mat(claim.before)))
                        need(("PASS" if delta<1e-9 else "FAIL")==want,"independent numeric oracle")
                last=None
                for budget in (1000,100000,2000000):
                    result,ms=timed(lambda:verify(p,plan,engine="native",max_work=budget))
                    got=[v.status for v in result]
                    need(all(g in (e,"INCONCLUSIVE","UNSUPPORTED") for g,e in zip(got,expected)),"wrong exact decision")
                    if last is not None:need(all(a not in ("PASS","FAIL") or b not in ("PASS","FAIL") or a==b for a,b in zip(last,got)),"contradiction")
                    last=got
                    if n==4 and sites==1 and budget==2000000:need(got==expected,"small native positive control")
                    yield dict(width=n,sites=sites,mode=mode,t_count=len(ops),gates=len(p.operations),budget=budget,expected=expected,observed=got,decided=sum(g in ("PASS","FAIL") for g in got),ms=ms)
def aer_comparison():
    from qiskit_aer import AerSimulator
    # Same static program, compiled circuit object prepared outside timings.
    # Aer saves full statevector, QContract returns full tuple; conversion included.
    sim=AerSimulator(method="statevector",device="CPU",max_parallel_threads=1,max_parallel_experiments=1)
    for n,k in ((6,1000),(8,4000),(10,3000),(12,976)):
        for seed in (17,31,79):
            p=random_program(n,k,seed);qc=to_qiskit(p);aq=qc.copy();aq.save_statevector()
            funcs={"statevector":lambda:np.asarray(Statevector.from_instruction(qc).data),
                   "aer":lambda:np.asarray(sim.run(aq).result().get_statevector(aq)),
                   "qcontract":lambda:np.asarray(execute(p,ExecutionPolicy(backend="dense-vector"))[0].amplitudes)}
            reference=funcs["statevector"]();times={a:[] for a in funcs};deltas={a:0. for a in funcs}
            for a,fn in funcs.items():fn()
            rng=random.Random(seed)
            for _ in range(5):
                arms=list(funcs);rng.shuffle(arms)
                for a in arms:
                    v,ms=timed(funcs[a]);delta=float(np.max(abs(v-reference)))
                    need(delta<1e-9,"Aer/QContract parity")
                    times[a].append(ms);deltas[a]=max(deltas[a],delta)
            yield dict(width=n,gates=k,seed=seed,median_ms={a:statistics.median(t) for a,t in times.items()},samples_ms=times,max_delta=deltas,aer_version=md.version("qiskit-aer"))
def clifford_t_factorization():
    # Exact diagnostic on C1 D C2, D a contiguous product of single-wire T/TDG.
    # Odd phase on a transverse Pauli gives >=2 DISTINCT Pauli terms;
    # Clifford conjugation is bijective on signed Paulis, so no cancellation.
    from qcontract.portable_clifford import independent_step
    from qcontract import verify
    from qiskit.quantum_info import Pauli
    def decide(p,claim,budget):
        if len(p.operations)>budget:return "INCONCLUSIVE"
        indices=[i for i,o in enumerate(p.operations) if o.gate in ("t","tdg")]
        if not indices:return "UNSUPPORTED"
        a,b=indices[0],indices[-1]+1
        if b-a!=len(indices):return "UNSUPPORTED"
        cur=claim.after
        for o in reversed(p.operations[b:]):cur=independent_step(cur,o)
        residues={}
        for o in p.operations[a:b]:
            wire=o.wires[0];residues[wire]=(residues.get(wire,0)+(1 if o.gate=="t" else -1))%8
        for wire,k in residues.items():
            if cur.x&(1<<wire) and k%2:return "FAIL"
            # Z/I commute; even residue is an exact Clifford phase.
            for _ in range(k//2):cur=independent_step(cur,Operation("s",(wire,)))
        for o in reversed(p.operations[:a]):cur=independent_step(cur,o)
        return "PASS" if cur==claim.before else "FAIL"
    def mat(o):
        return Pauli(("-" if o.sign else "+")+"".join("IXZY"[((o.x>>i)&1)+2*((o.z>>i)&1)] for i in reversed(range(o.width)))).to_matrix()
    for n in (4,8,16,32,64):
        for sites in (1,4,12,32):
            if sites>n:continue
            for mode in ("odd","even","cancelled"):
                c=random_program(n,4*n,771+n+sites,True);tab=tableau(c)
                seq=tuple(Operation("t",(i,)) for i in range(sites))
                if mode=="even":seq+=seq
                elif mode=="cancelled":seq+=tuple(Operation("tdg",(i,)) for i in reversed(range(sites)))
                p=c.adjoint().then(ProgramIR(n,seq)).then(c)
                mask=(1<<sites)-1
                z=obs(tab(pauli(Observable(n,0,mask))),n)
                x=obs(tab(pauli(Observable(n,mask,0))),n)
                # Independent expected result: D† X D changes X for any nonzero residue.
                plan=ContractIR(n,(transition("commuting",before=z,after=z),transition("phase",before=x,after=x),transition("wrong-sign",before=Observable(n,z.x,z.z,1-z.sign),after=z)))
                expected=["PASS","PASS" if mode=="cancelled" else "FAIL","FAIL"]
                if n<=8:
                    u=Operator(to_qiskit(p)).data
                    for claim,want in zip(plan.claims,expected):
                        need(("PASS" if np.max(abs(u.conj().T@mat(claim.after)@u-mat(claim.before)))<1e-9 else "FAIL")==want,"matrix oracle")
                native,nt=timed(lambda:verify(p,plan,engine="native",max_work=2_000_000))
                new,ms=timed(lambda:[decide(p,c,len(p.operations)) for c in plan.claims])
                need(new==expected,"factorization exact parity")
                need(all(v.status in (e,"INCONCLUSIVE","UNSUPPORTED") for v,e in zip(native,expected)),"native incorrect decision")
                need(all(decide(p,c,len(p.operations)-1)=="INCONCLUSIVE" for c in plan.claims),"budget rejection")
                interleaved=ProgramIR(n,(Operation("t",(0,)),Operation("h",(0,)),Operation("t",(0,))))
                need(decide(interleaved,plan.claims[0],100)=="UNSUPPORTED","out-of-scope admission")
                yield dict(width=n,sites=sites,mode=mode,t_count=len(seq),gates=len(p.operations),expected=expected,native=[v.status for v in native],factorized=new,native_ms=nt,factorized_ms=ms)
def qec_codes():
    from qcontract import verify
    from qcontract.domains import NamedDomain,Correctable
    from qiskit.quantum_info import Pauli
    def single(n,axes):
        return ["I"*n]+["I"*i+a+"I"*(n-i-1) for i in range(n) for a in axes]
    for n,stabs,logical,models in (
        (5,("XZZXI","IXZZX","XIXZZ","ZXIXZ"),"XXXXX",("X","Z","XYZ")),
        (7,tuple("".join(a if b=="1" else "I" for b in row) for a in "XZ" for row in ("1111000","1100110","1010101")),"XXXXXXX",("X","Z","XYZ")),
        (9,tuple("I"*i+"ZZ"+"I"*(8-i-1) for i in range(8)),"X"*9,("X","Z","XYZ")),
        (15,tuple("I"*i+"ZZ"+"I"*(14-i-1) for i in range(14)),"X"*15,("X","Z","XYZ")),
        (31,tuple("I"*i+"ZZ"+"I"*(30-i-1) for i in range(30)),"X"*31,("X","Z","XYZ"))):
        stabilizers=tuple(map(Observable.from_label,stabs));p=ProgramIR(n)
        # Small independent code-space projector; larger repetition code
        # oracle follows known classical bit-flip distance / phase ambiguity.
        basis=None
        if n<=7:
            proj=np.eye(1<<n,dtype=complex)
            for st in stabs:proj=(proj+Pauli(st).to_matrix()@proj)/2
            values,vectors=np.linalg.eigh(proj);basis=vectors[:,values>.5]
            need(basis.shape==(1<<n,2),"code space dimension")
        for axes in models:
            for mutant in (False,True):
                labels=single(n,axes)
                if mutant:labels.append(logical)
                want="PASS" if (n<=7 or axes=="X") and not mutant else "FAIL"
                if basis is not None:
                    states=[Pauli(e).to_matrix()@basis for e in labels]
                    oracle="PASS"
                    for a in states:
                        for b in states:
                            m=a.conj().T@b
                            if not np.allclose(m,np.eye(2)*np.trace(m)/2,rtol=0,atol=1e-9):oracle="FAIL"
                    need(oracle==want,"matrix KL oracle")
                plan=ContractIR(n,(NamedDomain("finite-errors",Correctable(stabilizers,tuple(map(Observable.from_label,labels)))),))
                r,ms=timed(lambda:verify(p,plan,engine="native",max_work=2_000_000))
                got=r[0].status
                need(got in (want,"INCONCLUSIVE","UNSUPPORTED"),"incorrect QEC decision")
                if n<=7:need(got==want,"small code decision missing")
                yield dict(width=n,stabilizers=len(stabs),errors=len(labels),model=axes,logical_mutation=mutant,expected=want,observed=got,ms=ms,oracle="matrix-KL" if basis is not None else "analytic repetition")
def qcec_stress():
    from qcontract import verify
    from qcontract.domains import NamedDomain,Equivalent,Reference
    from mqt import qcec
    for n in (4,8,16,32):
        for seed in (17,31):
            a=random_program(n,8*n,seed)
            # T cancellation; commuting T's on distinct wires; a nontrivial X mutant.
            tails=(( "cancelled",ProgramIR(n,(Operation("t",(0,)),Operation("tdg",(0,)))),"PASS"),
                   ("global-phase",ProgramIR(n,tuple(Operation(g,(0,)) for g in ("x","z","x","z"))),"PASS"),
                   ("mutant",ProgramIR(n,(Operation("x",(0,)),)),"FAIL"))
            for case,tail,want in tails:
                b=a.then(tail)
                plan=ContractIR(n,(NamedDomain("equivalent",Equivalent(Reference(n,b.digest),strict=False)),))
                if n<=8:
                    u=Operator(to_qiskit(a)).data;v=Operator(to_qiskit(b)).data
                    overlap=abs(np.trace(u.conj().T@v))/(1<<n)
                    need(("PASS" if abs(overlap-1)<1e-9 else "FAIL")==want,"matrix equivalence")
                x,y=to_qiskit(a),to_qiskit(b)
                def native():
                    return verify(a,plan,engine="native",references={b.digest:b},max_work=2_000_000)[0].status
                def external():
                    raw=qcec.verify(x,y,method="alternating",timeout=5).equivalence
                    v=str(raw).split(".")[-1].lower()
                    return "PASS" if v in ("equivalent","equivalent_up_to_global_phase") else "FAIL" if v=="not_equivalent" else "INCONCLUSIVE"
                q,qt=timed(native);m,mt=timed(external)
                need(q in (want,"INCONCLUSIVE","UNSUPPORTED") and m in (want,"INCONCLUSIVE"),"incorrect equivalence")
                yield dict(width=n,seed=seed,gates=len(a.operations),case=case,expected=want,qcontract=q,qcec=m,qcontract_ms=qt,qcec_ms=mt)
def factorization_heldout():
    """Independent C1/C2, all phase residues, signed non-invariant images.
    A contiguous diagonal block conjugates a transverse Pauli into multiple
    distinct Paulis iff any transverse site's residue is odd. Clifford
    conjugation preserves distinctness. This is NOT general Clifford+T.
    """
    from qcontract.portable_clifford import independent_step
    from qiskit.quantum_info import Pauli
    def decide(p,claim,budget):
        if type(budget) is not int or not 1<=budget<=2_000_000:raise ValueError("budget")
        if claim.domain!="transition" or claim.before.width!=p.width or claim.after.width!=p.width:return "UNSUPPORTED"
        if len(p.operations)>budget:return "INCONCLUSIVE"
        indices=[i for i,o in enumerate(p.operations) if o.gate in ("t","tdg")]
        if not indices:return "UNSUPPORTED"
        a,b=indices[0],indices[-1]+1
        if b-a!=len(indices):return "UNSUPPORTED"
        cur=claim.after
        for o in reversed(p.operations[b:]):cur=independent_step(cur,o)
        residues={}
        for o in p.operations[a:b]:
            wire=o.wires[0];residues[wire]=(residues.get(wire,0)+(1 if o.gate=="t" else -1))%8
        for wire,k in residues.items():
            if cur.x&(1<<wire) and k%2:return "FAIL"
            for _ in range(k//2):cur=independent_step(cur,Operation("s",(wire,)))
        for o in reversed(p.operations[:a]):cur=independent_step(cur,o)
        return "PASS" if cur==claim.before else "FAIL"
    def mat(o):
        return Pauli(("-" if o.sign else "+")+"".join("IXZY"[((o.x>>i)&1)+2*((o.z>>i)&1)] for i in reversed(range(o.width)))).to_matrix()
    for n in (2,4,8,16,64,128,1024):
        for seed in (101,307,911):
            rng=random.Random(seed+n)
            c1=random_program(n,3*n,seed+123,True);c2=random_program(n,5*n,seed+987,True)
            tab1=tableau(c1).inverse();tab2=tableau(c2)
            # Every residue 0..7 appears for n>=8; mixed T and TDG sequences.
            residues=[(i+seed)%8 for i in range(n)]
            seq=[]
            for i,k in enumerate(residues):
                for _ in range(k):seq.append(Operation("t",(i,)))
                seq.extend((Operation("t",(i,)),Operation("tdg",(i,))))
            rng.shuffle(seq)
            p=c1.then(ProgramIR(n,tuple(seq))).then(c2)
            odd_mask=sum(1<<i for i,k in enumerate(residues) if k%2)
            # Independent Stim oracle for the Clifford image on the admitted
            # Pauli-preserving portion, and exact tensor-product criterion otherwise.
            diagonal=stim.Circuit();diagonal.append("I",[n-1])
            for i,k in enumerate(residues):
                for _ in range(k//2):diagonal.append("S",[i])
            dt=stim.Tableau.from_circuit(diagonal).inverse()
            checks=0;positive=negative=nonpauli=0;different=0;sign_changes=0
            u=Operator(to_qiskit(p)).data if n<=8 else None
            start=time.perf_counter_ns()
            for q in range(24):
                x=rng.getrandbits(n);z=rng.getrandbits(n);sign=rng.randrange(2)
                if q%3!=2:x&=~odd_mask
                elif odd_mask:x|=odd_mask&-odd_mask
                mid=Observable(n,x,z,sign)
                after=obs(tab2(pauli(mid)),n)
                if x&odd_mask:
                    before=Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2));want="FAIL";nonpauli+=1
                else:
                    before=obs(tab1(dt(pauli(mid))),n)
                    if q%3==1:before=Observable(n,before.x,before.z,1-before.sign);want="FAIL"
                    else:want="PASS"
                if u is not None:
                    delta=np.max(abs(u.conj().T@mat(after)@u-mat(before)))
                    need(("PASS" if delta<1e-9 else "FAIL")==want,"heldout matrix oracle")
                claim=transition("heldout",before=before,after=after)
                need(decide(p,claim,len(p.operations))==want,"heldout exact parity")
                need(decide(p,claim,len(p.operations)-1)=="INCONCLUSIVE","quota")
                positive+=want=="PASS";negative+=want=="FAIL";different+=(before.x,before.z)!=(after.x,after.z);sign_changes+=before.sign!=after.sign;checks+=1
            interleaved=ProgramIR(n,(Operation("t",(0,)),Operation("h",(0,)),Operation("tdg",(0,))))
            need(decide(interleaved,claim,10)=="UNSUPPORTED","interleaved admission")
            yield dict(width=n,seed=seed,gates=len(p.operations),checks=checks,positive=positive,negative=negative,nonpauli=nonpauli,different_images=different,sign_changes=sign_changes,ms=(time.perf_counter_ns()-start)/1e6)
def equivalence_reduction():
    """Exact common-prefix/suffix cancellation, plus residual Clifford
    generator images. Up-to-phase equivalence only; no strict-phase claim.
    Non-Clifford residuals stay on the existing verifier.
    """
    from qcontract import verify
    from qcontract.domains import NamedDomain,Equivalent,Reference
    from mqt import qcec
    from qcontract.portable_clifford import independent_step
    def residual(a,b):
        x,y=a.operations,b.operations;i=0
        while i<min(len(x),len(y)) and x[i]==y[i]:i+=1
        x,y=x[i:],y[i:];j=0
        while j<min(len(x),len(y)) and x[-1-j]==y[-1-j]:j+=1
        if j:x,y=x[:-j],y[:-j]
        return ProgramIR(a.width,x),ProgramIR(b.width,y)
    def exact(a,b):
        x,y=residual(a,b)
        if any(o.gate not in NAMES for o in x.operations+y.operations):return "UNSUPPORTED",len(x.operations)+len(y.operations)
        n=x.width
        # Equal conjugation on 2n Pauli generators iff unitaries differ
        # by scalar phase. Use independent step, not the external comparator.
        for i in range(n):
            for q in (Observable(n,1<<i,0),Observable(n,0,1<<i)):
                l=r=q
                for o in reversed(x.operations):l=independent_step(l,o)
                for o in reversed(y.operations):r=independent_step(r,o)
                if l!=r:return "FAIL",len(x.operations)+len(y.operations)
        return "PASS",len(x.operations)+len(y.operations)
    for n in (4,8,16,32,64):
        for seed in (17,31,307):
            a=random_program(n,8*n,seed)
            head=random_program(n,4*n,seed+321);tail=random_program(n,4*n,seed+654)
            empty=ProgramIR(n)
            for case,l,r,want in (
                ("phase-tail",a,a.then(ProgramIR(n,tuple(Operation(g,(0,)) for g in ("x","z","x","z")))),"PASS"),
                ("mutant-tail",a,a.then(ProgramIR(n,(Operation("x",(0,)),))),"FAIL"),
                ("internal-CX-inverse",head.then(ProgramIR(n,(Operation("cx",(0,1)),Operation("cx",(0,1))))).then(tail),head.then(tail),"PASS"),
                ("internal-HZH",head.then(ProgramIR(n,(Operation("h",(0,)),Operation("z",(0,)),Operation("h",(0,))))).then(tail),head.then(ProgramIR(n,(Operation("x",(0,)),))).then(tail),"PASS"),
                ("internal-HXH-mutant",head.then(ProgramIR(n,(Operation("h",(0,)),Operation("x",(0,)),Operation("h",(0,))))).then(tail),head.then(ProgramIR(n,(Operation("x",(0,)),))).then(tail),"FAIL"),
                ("nonclifford-residual",head.then(ProgramIR(n,(Operation("t",(0,)),))).then(tail),head.then(tail),"FAIL")):
                (got,rg),ms=timed(lambda:exact(l,r))
                plan=ContractIR(n,(NamedDomain("equivalent",Equivalent(Reference(n,r.digest),strict=False)),))
                native,nt=timed(lambda:verify(l,plan,engine="native",references={r.digest:r},max_work=2_000_000)[0].status)
                ql,qr=to_qiskit(l),to_qiskit(r)
                def external():
                    v=str(qcec.verify(ql,qr,method="alternating",timeout=5).equivalence).split(".")[-1].lower()
                    return "PASS" if v in ("equivalent","equivalent_up_to_global_phase") else "FAIL" if v=="not_equivalent" else "INCONCLUSIVE"
                ext,et=timed(external)
                if n<=8:
                    u,v=Operator(ql).data,Operator(qr).data
                    need(("PASS" if abs(abs(np.trace(u.conj().T@v))/(1<<n)-1)<1e-9 else "FAIL")==want,"matrix oracle")
                need(got==(want if case!="nonclifford-residual" else "UNSUPPORTED"),"exact residual admission")
                need(native in (want,"INCONCLUSIVE","UNSUPPORTED") and ext in (want,"INCONCLUSIVE"),"wrong comparator")
                yield dict(width=n,seed=seed,case=case,expected=want,native=native,qcec=ext,reduced=got,combined=got if got!="UNSUPPORTED" else native,residual_gates=rg,source_gates=len(l.operations),target_gates=len(r.operations),reduced_ms=ms,native_ms=nt,qcec_ms=et)
def external_corpus(corrected=False):
    # New externally generated circuits, no approximation of rotation angles.
    from mqt.bench import BenchmarkLevel,get_benchmark
    from qiskit import QuantumCircuit
    from qiskit.quantum_info import Pauli,Clifford
    from qiskit.circuit.library import HGate,SGate,SdgGate,XGate,ZGate,CXGate,TGate,TdgGate,CZGate,SwapGate,CCXGate
    from qcontract import verify
    classes=(HGate,SGate,SdgGate,XGate,ZGate,CXGate,TGate,TdgGate,CZGate,SwapGate,CCXGate)
    types={t:c for c in classes for t in (c,type(c()))}
    for family in (("cdkm_ripple_carry_adder",) if corrected else ("ghz","graphstate","dj","bv","qft","cdkm_ripple_carry_adder")):
        for size in ((3,5,7,9,11,13) if corrected else (3,5,8,12,16,32)):
            opts={"kind":"fixed"} if family=="cdkm_ripple_carry_adder" else {}
            try:qc=get_benchmark(benchmark=family,level=BenchmarkLevel.ALG,circuit_size=size,seed=20261201,**opts)
            except Exception as e:
                yield dict(family=family,size=size,status="generation-error",reason=str(e));continue
            n=qc.num_qubits;row=dict(family=family,size=size,width=n,source_ops=dict(qc.count_ops()))
            ops=[];measure=False;native=QuantumCircuit(n);removed=0;visits=0
            def emit(g,ws,depth=0):
                nonlocal visits
                visits+=1
                if visits>100000 or depth>8 or len(ops)>100000:raise ValueError("decomposition cap")
                cls=types.get(type(g))
                if g.params or g.num_clbits:raise ValueError("parameterized/classical gate: "+g.name)
                if cls is not None and g.base_class is cls:
                    if g.mutable and g.definition!=cls().definition:raise ValueError("modified gate")
                    if g.name=="cz":
                        a,b=ws;ops.extend(Operation(x,y) for x,y in (("h",(b,)),("cx",(a,b)),("h",(b,))))
                    elif g.name=="swap":
                        a,b=ws;ops.extend(Operation("cx",x) for x in ((a,b),(b,a),(a,b)))
                    elif g.name=="ccx":
                        a,b,t=ws
                        ops.extend(Operation(x,y) for x,y in (("h",(t,)),("cx",(b,t)),("tdg",(t,)),("cx",(a,t)),("t",(t,)),("cx",(b,t)),("tdg",(t,)),("cx",(a,t)),("t",(b,)),("t",(t,)),("h",(t,)),("cx",(a,b)),("t",(a,)),("tdg",(b,)),("cx",(a,b))))
                    else:ops.append(Operation(g.name,ws))
                elif g.name.lower() in ("oracle","maj","uma") and type(g.definition) is QuantumCircuit and not g.definition.global_phase and not g.definition.num_clbits:
                    for child in g.definition.data:
                        if child.clbits:raise ValueError("classical child")
                        emit(child.operation,tuple(ws[g.definition.find_bit(q).index] for q in child.qubits),depth+1)
                else:raise ValueError("unsupported gate: "+g.name)
            try:
                if qc.num_parameters or qc.global_phase!=0:raise ValueError("parameters/global phase")
                for ins in qc.data:
                    g=ins.operation
                    if g.name=="measure":measure=True;removed+=1;continue
                    if g.name=="barrier":continue
                    if measure or ins.clbits:raise ValueError("nonterminal measurement")
                    ws=tuple(qc.find_bit(q).index for q in ins.qubits)
                    emit(g,ws);native.append(g,list(ws))
                p=ProgramIR(n,tuple(ops))
            except ValueError as e:
                yield dict(**row,status="excluded",reason=str(e));continue
            # Compare exact ideal unitary prefix, not terminal measurement.
            clifford=all(o.gate in NAMES for o in p.operations);checked=0;numeric=None
            if n<=12 and len(p.operations)*(1<<n)<=4_000_000:
                expected=Statevector.from_instruction(native).data
                actual=np.asarray(execute(p,ExecutionPolicy(backend="dense-vector"))[0].amplitudes)
                numeric=float(np.max(abs(expected-actual)));need(numeric<1e-9,"external numerical mismatch")
            if corrected:
                # Test nonzero computational-basis inputs, not just |0>.
                # Reference uses original MQT gates; SDK uses decomposed gates.
                rng=random.Random(892+n);samples=sorted({0,(1<<n)-1,*[rng.randrange(1<<n) for _ in range(8)]})
                deltas=[]
                for bits in samples:
                    prefix=ProgramIR(n,tuple(Operation("x",(i,)) for i in range(n) if bits&(1<<i)))
                    q=QuantumCircuit(n)
                    for o in prefix.operations:q.x(o.wires[0])
                    q.compose(native,inplace=True)
                    expected=Statevector.from_instruction(q).data
                    v=execute(prefix.then(p),ExecutionPolicy(backend="sparse"))[0]
                    actual=np.zeros(1<<n,dtype=complex)
                    for i,a in v.amplitudes:actual[i]=a
                    delta=float(np.max(abs(expected-actual)));need(delta<1e-9,"external nonzero basis mismatch")
                    deltas.append(delta)
                row.update(basis_samples=len(samples),basis_max_delta=max(deltas))
                numeric=max(deltas)
            if clifford:
                inv=Clifford(native).adjoint();rng=random.Random(n+173)
                claims=[];want=[]
                for i in range(16):
                    a=Observable(n,rng.getrandbits(n),rng.getrandbits(n),i%2)
                    label=("-" if a.sign else "+")+"".join("IXZY"[((a.x>>j)&1)+2*((a.z>>j)&1)] for j in reversed(range(n)))
                    got=Pauli(label).evolve(inv,frame="s")
                    b=Observable(n,sum(int(v)<<j for j,v in enumerate(got.x)),sum(int(v)<<j for j,v in enumerate(got.z)),int(got.phase)//2)
                    if i%2:b=Observable(n,b.x,b.z,1-b.sign)
                    claims.append(transition(str(i),before=b,after=a));want.append("FAIL" if i%2 else "PASS")
                v=verify(p,ContractIR(n,tuple(claims)),engine="wide-clifford")
                need([x.status for x in v]==want,"external Clifford oracle mismatch")
                checked=len(claims)
            yield dict(**row,status="evaluated" if numeric is not None or checked else "admitted-unchecked",gates=len(p.operations),clifford=clifford,removed_terminal_measurements=removed,numeric_delta=numeric,checked_claims=checked)
def residual_t_exact():
    # Scope: a residual diagonal T/S/Z product on either side. Mod 8
    # per wire is exact for these gates, not a generic equivalence algorithm.
    from mqt import qcec
    from qiskit.quantum_info import Operator
    weights={"t":1,"tdg":-1,"s":2,"sdg":-2,"z":4}
    def decide(a,b):
        if a.width!=b.width:raise ValueError("width")
        x,y=a.operations,b.operations;i=0
        while i<min(len(x),len(y)) and x[i]==y[i]:i+=1
        x,y=x[i:],y[i:];j=0
        while j<min(len(x),len(y)) and x[-1-j]==y[-1-j]:j+=1
        if j:x,y=x[:-j],y[:-j]
        if any(o.gate not in weights for o in x+y):return "UNSUPPORTED"
        res={}
        for seq,sign in ((x,1),(y,-1)):
            for o in seq:res[o.wires[0]]=(res.get(o.wires[0],0)+sign*weights[o.gate])%8
        return "PASS" if not any(res.values()) else "FAIL"
    for n in (4,8,16,32,64,128):
        for seed in (17,31,307):
            h=random_program(n,4*n,seed+321);t=random_program(n,4*n,seed+654)
            def middle(ops):return h.then(ProgramIR(n,tuple(ops))).then(t)
            cases=(("single-T",middle([Operation("t",(0,))]),middle([]),"FAIL"),
                   ("T-square",middle([Operation("t",(0,))]*2),middle([Operation("s",(0,))]),"PASS"),
                   ("T-eight",middle([Operation("t",(0,))]*8),middle([]),"PASS"),
                   ("disjoint-commute",middle([Operation("t",(0,)),Operation("tdg",(1,))]),middle([Operation("tdg",(1,)),Operation("t",(0,))]),"PASS"),
                   ("wrong-phase",middle([Operation("tdg",(0,))]),middle([Operation("t",(0,))]),"FAIL"),
                   ("unsupported",middle([Operation("t",(0,)),Operation("h",(0,))]),middle([]),"UNSUPPORTED"))
            for case,a,b,want in cases:
                got,ms=timed(lambda:decide(a,b));need(got==want,"residual exact parity")
                ext=None
                if n<=64:
                    v=str(qcec.verify(to_qiskit(a),to_qiskit(b),method="alternating",timeout=5).equivalence).split(".")[-1].lower()
                    ext="PASS" if v in ("equivalent","equivalent_up_to_global_phase") else "FAIL" if v=="not_equivalent" else "INCONCLUSIVE"
                    if want!="UNSUPPORTED":need(ext in (want,"INCONCLUSIVE"),"QCEC oracle mismatch")
                if n<=8:
                    u,v=Operator(to_qiskit(a)).data,Operator(to_qiskit(b)).data
                    numeric="PASS" if abs(abs(np.trace(u.conj().T@v))/(1<<n)-1)<1e-9 else "FAIL"
                    if want!="UNSUPPORTED":need(numeric==want,"matrix oracle")
                yield dict(width=n,seed=seed,case=case,expected=want,observed=got,qcec=ext,ms=ms)
def corrected_adders():
    rows=list(external_corpus(True))
    need(len(rows)==6 and all(r["status"]=="evaluated" for r in rows),"corrected corpus incomplete")
    yield from rows
def architecture_gate():
    """Experimental routing contract. No public API change.
    Charge both full input scans plus worst-case residual Clifford replay.
    Strict phase is never inferred from conjugation. All checks are exact.
    """
    from qcontract.portable_clifford import independent_step
    from qiskit.quantum_info import Operator
    weights={"t":1,"tdg":-1,"s":2,"sdg":-2,"z":4}
    def route(a,b,strict,budget):
        if type(strict) is not bool or type(budget) is not int or not 1<=budget<=2_000_000:raise ValueError("policy")
        if a.width!=b.width:raise ValueError("width")
        scan=len(a.operations)+len(b.operations)
        if scan>budget:return "INCONCLUSIVE","scan",scan
        if strict:return "UNSUPPORTED","strict-phase",scan
        x,y=a.operations,b.operations;i=0
        while i<min(len(x),len(y)) and x[i]==y[i]:i+=1
        x,y=x[i:],y[i:];j=0
        while j<min(len(x),len(y)) and x[-1-j]==y[-1-j]:j+=1
        if j:x,y=x[:-j],y[:-j]
        if all(o.gate in weights for o in x+y):
            required=scan+len(x)+len(y)
            if required>budget:return "INCONCLUSIVE","diagonal",required
            res={}
            for seq,sign in ((x,1),(y,-1)):
                for o in seq:res[o.wires[0]]=(res.get(o.wires[0],0)+sign*weights[o.gate])%8
            return ("FAIL" if any(res.values()) else "PASS"),"diagonal",required
        if any(o.gate not in NAMES for o in x+y):return "UNSUPPORTED","mixed",scan
        required=scan+2*a.width*(len(x)+len(y))
        if required>budget:return "INCONCLUSIVE","clifford",required
        for i in range(a.width):
            for q in (Observable(a.width,1<<i,0),Observable(a.width,0,1<<i)):
                l=r=q
                for o in reversed(x):l=independent_step(l,o)
                for o in reversed(y):r=independent_step(r,o)
                if l!=r:return "FAIL","clifford",required
        return "PASS","clifford",required
    for n in (4,8,16,32,64,128,1024):
        for seed in (17,31,307):
            h=random_program(n,4*n,seed+321);t=random_program(n,4*n,seed+654)
            def mid(seq):return h.then(ProgramIR(n,tuple(Operation(g,ws) for g,ws in seq))).then(t)
            cases=(("phase",[("x",(0,)),("z",(0,)),("x",(0,)),("z",(0,))],[],"PASS"),
                   ("single-X",[("x",(0,))],[],"FAIL"),
                   ("cx-cancel",[("cx",(0,1)),("cx",(0,1))],[],"PASS"),
                   ("HZH",[("h",(0,)),("z",(0,)),("h",(0,))],[("x",(0,))],"PASS"),
                   ("HXH-mutant",[("h",(0,)),("x",(0,)),("h",(0,))],[("x",(0,))],"FAIL"),
                   ("single-T",[("t",(0,))],[],"FAIL"),
                   ("T-square",[("t",(0,)),("t",(0,))],[("s",(0,))],"PASS"),
                   ("T-commute",[("t",(0,)),("tdg",(1,))],[("tdg",(1,)),("t",(0,))],"PASS"),
                   ("mixed",[("t",(0,)),("h",(0,))],[],"UNSUPPORTED"))
            counts={"PASS":0,"FAIL":0,"UNSUPPORTED":0};routes={};budget_checks=0
            for name,x,y,want in cases:
                a,b=mid(x),mid(y);got,arm,work=route(a,b,False,2_000_000)
                need(got==want,"combined exact decision")
                need(route(a,b,True,2_000_000)[0]=="UNSUPPORTED","strict-phase bypass")
                if got!="UNSUPPORTED":
                    need(route(a,b,False,work)[0]==want,"exact budget")
                    need(route(a,b,False,work-1)[0]=="INCONCLUSIVE","budget bypass")
                    budget_checks+=2
                    if n<=8:
                        u,v=Operator(to_qiskit(a)).data,Operator(to_qiskit(b)).data
                        need(("PASS" if abs(abs(np.trace(u.conj().T@v))/(1<<n)-1)<1e-9 else "FAIL")==want,"matrix oracle")
                counts[got]+=1;routes[arm]=routes.get(arm,0)+1
            yield dict(width=n,seed=seed,cases=len(cases),counts=counts,routes=routes,budget_checks=budget_checks,strict_rejections=len(cases))
def installed_structured():
    from qcontract.structured_t import structured_transition,replay_structured
    """Independent C1/C2, all phase residues, signed non-invariant images.
    A contiguous diagonal block conjugates a transverse Pauli into multiple
    distinct Paulis iff any transverse site's residue is odd. Clifford
    conjugation preserves distinctness. This is NOT general Clifford+T.
    """
    from qcontract.portable_clifford import independent_step
    from qiskit.quantum_info import Pauli
    def decide(p,claim,budget):
        if type(budget) is not int or not 1<=budget<=2_000_000:raise ValueError("budget")
        if claim.domain!="transition" or claim.before.width!=p.width or claim.after.width!=p.width:return "UNSUPPORTED"
        if len(p.operations)>budget:return "INCONCLUSIVE"
        indices=[i for i,o in enumerate(p.operations) if o.gate in ("t","tdg")]
        if not indices:return "UNSUPPORTED"
        a,b=indices[0],indices[-1]+1
        if b-a!=len(indices):return "UNSUPPORTED"
        cur=claim.after
        for o in reversed(p.operations[b:]):cur=independent_step(cur,o)
        residues={}
        for o in p.operations[a:b]:
            wire=o.wires[0];residues[wire]=(residues.get(wire,0)+(1 if o.gate=="t" else -1))%8
        for wire,k in residues.items():
            if cur.x&(1<<wire) and k%2:return "FAIL"
            for _ in range(k//2):cur=independent_step(cur,Operation("s",(wire,)))
        for o in reversed(p.operations[:a]):cur=independent_step(cur,o)
        return "PASS" if cur==claim.before else "FAIL"
    def mat(o):
        return Pauli(("-" if o.sign else "+")+"".join("IXZY"[((o.x>>i)&1)+2*((o.z>>i)&1)] for i in reversed(range(o.width)))).to_matrix()
    for n in (2,4,8,16,64,128,1024):
        for seed in (101,307,911):
            rng=random.Random(seed+n)
            c1=random_program(n,3*n,seed+123,True);c2=random_program(n,5*n,seed+987,True)
            tab1=tableau(c1).inverse();tab2=tableau(c2)
            # Every residue 0..7 appears for n>=8; mixed T and TDG sequences.
            residues=[(i+seed)%8 for i in range(n)]
            seq=[]
            for i,k in enumerate(residues):
                for _ in range(k):seq.append(Operation("t",(i,)))
                seq.extend((Operation("t",(i,)),Operation("tdg",(i,))))
            rng.shuffle(seq)
            p=c1.then(ProgramIR(n,tuple(seq))).then(c2)
            odd_mask=sum(1<<i for i,k in enumerate(residues) if k%2)
            # Independent Stim oracle for the Clifford image on the admitted
            # Pauli-preserving portion, and exact tensor-product criterion otherwise.
            diagonal=stim.Circuit();diagonal.append("I",[n-1])
            for i,k in enumerate(residues):
                for _ in range(k//2):diagonal.append("S",[i])
            dt=stim.Tableau.from_circuit(diagonal).inverse()
            checks=0;positive=negative=nonpauli=0;different=0;sign_changes=0
            u=Operator(to_qiskit(p)).data if n<=8 else None
            start=time.perf_counter_ns()
            for q in range(24):
                x=rng.getrandbits(n);z=rng.getrandbits(n);sign=rng.randrange(2)
                if q%3!=2:x&=~odd_mask
                elif odd_mask:x|=odd_mask&-odd_mask
                mid=Observable(n,x,z,sign)
                after=obs(tab2(pauli(mid)),n)
                if x&odd_mask:
                    before=Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2));want="FAIL";nonpauli+=1
                else:
                    before=obs(tab1(dt(pauli(mid))),n)
                    if q%3==1:before=Observable(n,before.x,before.z,1-before.sign);want="FAIL"
                    else:want="PASS"
                if u is not None:
                    delta=np.max(abs(u.conj().T@mat(after)@u-mat(before)))
                    need(("PASS" if delta<1e-9 else "FAIL")==want,"heldout matrix oracle")
                claim=transition("heldout",before=before,after=after)
                result=structured_transition(p,claim);replayed=replay_structured(p,claim)
                need(result==replayed and result.status==want,"installed structured oracle parity")
                need(structured_transition(p,claim,max_work=result.work-1).status=="INCONCLUSIVE","installed quota")
                need(decide(p,claim,len(p.operations))==want,"heldout exact parity")
                need(decide(p,claim,len(p.operations)-1)=="INCONCLUSIVE","quota")
                positive+=want=="PASS";negative+=want=="FAIL";different+=(before.x,before.z)!=(after.x,after.z);sign_changes+=before.sign!=after.sign;checks+=1
            interleaved=ProgramIR(n,(Operation("t",(0,)),Operation("h",(0,)),Operation("tdg",(0,))))
            need(decide(interleaved,claim,10)=="UNSUPPORTED","interleaved admission")
            yield dict(width=n,seed=seed,gates=len(p.operations),checks=checks,positive=positive,negative=negative,nonpauli=nonpauli,different_images=different,sign_changes=sign_changes,ms=(time.perf_counter_ns()-start)/1e6)
def installed_residual():
    from qcontract.residual_equivalence import residual_equivalence,replay_residual
    """Experimental routing contract. No public API change.
    Charge both full input scans plus worst-case residual Clifford replay.
    Strict phase is never inferred from conjugation. All checks are exact.
    """
    from qcontract.portable_clifford import independent_step
    from qiskit.quantum_info import Operator
    weights={"t":1,"tdg":-1,"s":2,"sdg":-2,"z":4}
    def route(a,b,strict,budget):
        if type(strict) is not bool or type(budget) is not int or not 1<=budget<=2_000_000:raise ValueError("policy")
        if a.width!=b.width:raise ValueError("width")
        scan=len(a.operations)+len(b.operations)
        if scan>budget:return "INCONCLUSIVE","scan",scan
        if strict:return "UNSUPPORTED","strict-phase",scan
        x,y=a.operations,b.operations;i=0
        while i<min(len(x),len(y)) and x[i]==y[i]:i+=1
        x,y=x[i:],y[i:];j=0
        while j<min(len(x),len(y)) and x[-1-j]==y[-1-j]:j+=1
        if j:x,y=x[:-j],y[:-j]
        if all(o.gate in weights for o in x+y):
            required=scan+len(x)+len(y)
            if required>budget:return "INCONCLUSIVE","diagonal",required
            res={}
            for seq,sign in ((x,1),(y,-1)):
                for o in seq:res[o.wires[0]]=(res.get(o.wires[0],0)+sign*weights[o.gate])%8
            return ("FAIL" if any(res.values()) else "PASS"),"diagonal",required
        if any(o.gate not in NAMES for o in x+y):return "UNSUPPORTED","mixed",scan
        required=scan+2*a.width*(len(x)+len(y))
        if required>budget:return "INCONCLUSIVE","clifford",required
        for i in range(a.width):
            for q in (Observable(a.width,1<<i,0),Observable(a.width,0,1<<i)):
                l=r=q
                for o in reversed(x):l=independent_step(l,o)
                for o in reversed(y):r=independent_step(r,o)
                if l!=r:return "FAIL","clifford",required
        return "PASS","clifford",required
    for n in (4,8,16,32,64,128,1024):
        for seed in (17,31,307):
            h=random_program(n,4*n,seed+321);t=random_program(n,4*n,seed+654)
            def mid(seq):return h.then(ProgramIR(n,tuple(Operation(g,ws) for g,ws in seq))).then(t)
            cases=(("phase",[("x",(0,)),("z",(0,)),("x",(0,)),("z",(0,))],[],"PASS"),
                   ("single-X",[("x",(0,))],[],"FAIL"),
                   ("cx-cancel",[("cx",(0,1)),("cx",(0,1))],[],"PASS"),
                   ("HZH",[("h",(0,)),("z",(0,)),("h",(0,))],[("x",(0,))],"PASS"),
                   ("HXH-mutant",[("h",(0,)),("x",(0,)),("h",(0,))],[("x",(0,))],"FAIL"),
                   ("single-T",[("t",(0,))],[],"FAIL"),
                   ("T-square",[("t",(0,)),("t",(0,))],[("s",(0,))],"PASS"),
                   ("T-commute",[("t",(0,)),("tdg",(1,))],[("tdg",(1,)),("t",(0,))],"PASS"),
                   ("mixed",[("t",(0,)),("h",(0,))],[],"UNSUPPORTED"))
            counts={"PASS":0,"FAIL":0,"UNSUPPORTED":0};routes={};budget_checks=0
            for name,x,y,want in cases:
                a,b=mid(x),mid(y);got,arm,work=route(a,b,False,2_000_000)
                installed=residual_equivalence(a,b);replayed=replay_residual(a,b)
                need(installed==replayed and installed.status==want,"installed residual oracle parity")
                need(residual_equivalence(a,b,strict=True).status=="UNSUPPORTED","installed strict phase")
                if want!="UNSUPPORTED":
                    need(residual_equivalence(a,b,max_work=installed.work).status==want,"installed exact quota")
                    need(residual_equivalence(a,b,max_work=installed.work-1).status=="INCONCLUSIVE","installed quota rejection")
                need(got==want,"combined exact decision")
                need(route(a,b,True,2_000_000)[0]=="UNSUPPORTED","strict-phase bypass")
                if got!="UNSUPPORTED":
                    need(route(a,b,False,work)[0]==want,"exact budget")
                    need(route(a,b,False,work-1)[0]=="INCONCLUSIVE","budget bypass")
                    budget_checks+=2
                    if n<=8:
                        u,v=Operator(to_qiskit(a)).data,Operator(to_qiskit(b)).data
                        need(("PASS" if abs(abs(np.trace(u.conj().T@v))/(1<<n)-1)<1e-9 else "FAIL")==want,"matrix oracle")
                counts[got]+=1;routes[arm]=routes.get(arm,0)+1
            yield dict(width=n,seed=seed,cases=len(cases),counts=counts,routes=routes,budget_checks=budget_checks,strict_rejections=len(cases))
def installed_compact():
    from qcontract.compact_evidence import produce_compact,check_compact
    from qcontract.sdk_session import SDKSession
    # Compare bare independent recomputation against checkpoint transport.
    # This tests a prototype envelope, not a new SDK public proof format.
    from qcontract.portable_clifford import independent_step
    from qcontract.models import unique_object
    def replay_all(p,plan,raw,cap):
        if type(cap) is not int or not 1<=cap<=2_000_000:raise ValueError("budget")
        count=len(p.operations)*len(plan.claims)
        if count>cap:return "exhausted",[]
        if any(o.gate not in NAMES for o in p.operations):return "unsupported",[]
        payload=None
        if raw is not None:
            try:
                if type(raw) is not bytes or len(raw)>8_000_000:return "invalid",[]
                payload=json.loads(raw,object_pairs_hook=unique_object)
                if type(payload) is not dict or set(payload)!={"schema","program","contract","chunk","points"} or canonical(payload)!=raw:return "invalid",[]
                if payload["schema"]!="experimental-multi-checkpoint/v1" or payload["program"]!=p.digest or payload["contract"]!=plan.digest:return "invalid",[]
                chunk=payload["chunk"];points=payload["points"]
                if type(chunk) is not int or not 1<=chunk<=4096 or type(points) is not list or len(points)!=len(plan.claims):return "invalid",[]
                if any(type(row) is not list or len(row)!=(len(p.operations)+chunk-1)//chunk for row in points):return "invalid",[]
            except (ValueError,TypeError,RecursionError,OverflowError):return "invalid",[]
        verdicts=[]
        for i,claim in enumerate(plan.claims):
            cur=claim.after;j=0
            for step,o in enumerate(reversed(p.operations),1):
                cur=independent_step(cur,o)
                if payload is not None and (step%chunk==0 or step==len(p.operations)):
                    if canonical(points[i][j])!=canonical([step,cur.x,cur.z,cur.sign]):return "invalid",[]
                    j+=1
            verdicts.append("PASS" if cur==claim.before else "FAIL")
        return "valid",verdicts
    for n,k,count in ((128,4096,64),(512,32768,16),(1024,100000,16)):
        p=random_program(n,k,792+n,True);rng=random.Random(n);chunk=4096
        claims=[];points=[]
        # External Stim derives every intermediate in reverse order.
        invs=[tableau(ProgramIR(n,p.operations[max(0,b-chunk):b])).inverse() for b in range(k,0,-chunk)]
        start=time.perf_counter_ns()
        for i in range(count):
            a=Observable(n,rng.getrandbits(n),rng.getrandbits(n),i%2);cur=a;row=[]
            for j,inv in enumerate(invs):
                cur=obs(inv(pauli(cur)),n);row.append([min((j+1)*chunk,k),cur.x,cur.z,cur.sign])
            before=cur if i%4!=3 else Observable(n,cur.x,cur.z,cur.sign^1)
            claims.append(transition(str(i),before=before,after=a));points.append(row)
        plan=ContractIR(n,tuple(claims));cap=k*count
        raw=canonical(dict(schema="experimental-multi-checkpoint/v1",program=p.digest,contract=plan.digest,chunk=chunk,points=points))
        prep=(time.perf_counter_ns()-start)/1e6
        expected=["FAIL" if i%4==3 else "PASS" for i in range(count)]
        bare,bt=timed(lambda:replay_all(p,plan,None,cap))
        checked,ct=timed(lambda:replay_all(p,plan,raw,cap))
        need(bare==checked==("valid",expected),"full multi-claim replay")
        for interval in (0,4096):
            artifact,pm=timed(lambda:produce_compact(p,plan,max_work=cap,interval=interval))
            need(artifact is not None,"installed evidence admission")
            check,rm=timed(lambda:check_compact(p,plan,artifact,max_work=cap))
            need(check.status=="valid" and list(check.verdicts)==expected and check.checked_steps==cap,"installed replay oracle parity")
            need(check_compact(p,plan,artifact,max_work=cap-1).status=="exhausted","installed replay quota")
            changed=json.loads(artifact);changed["rows"][0]["verdict"]="FAIL" if expected[0]=="PASS" else "PASS"
            need(check_compact(p,plan,canonical(changed)).status=="invalid","installed verdict tamper")
            report=SDKSession().verify(p,plan,portable=True,interval=interval,max_work=cap)
            need(report.portable_complete and [r.verdict for r in report.rows]==expected,"installed session parity")
            yield dict(width=n,gates=k,claims=count,interval=interval,work=cap,correct=count,bytes=len(artifact),produce_ms=pm,replay_ms=rm)

        need(replay_all(p,plan,raw,cap-1)==("exhausted",[]),"aggregate quota")
        bad=json.loads(raw);bad["points"][0][0][-1]^=1
        need(replay_all(p,plan,canonical(bad),cap)==("invalid",[]),"altered checkpoint")
        bad=json.loads(raw);bad["points"].pop()
        need(replay_all(p,plan,canonical(bad),cap)==("invalid",[]),"missing claim")
        reordered=ContractIR(n,tuple(reversed(plan.claims)))
        need(replay_all(p,reordered,raw,cap)==("invalid",[]),"claim ordering")
def installed_specialized():
    # End-to-end portable evidence on independent Clifford blocks with
    # mixed exact T/S representations and explicit false obligations.
    from qcontract.sdk_session import SDKSession
    from qcontract.specialized_evidence import check_specialized
    from qcontract.domains import NamedDomain,Equivalent,Reference
    from qiskit.quantum_info import Pauli
    for n in (4,8,64,1024):
        for seed in (101,307,911):
            for odd in (False,True):
                c1=random_program(n,3*n,seed+19,True)
                c2=random_program(n,5*n,seed+83,True)
                seq=[];reduced=[]
                for i in range(n):
                    if odd and i%2==0:
                        seq.append(Operation("t",(i,)));reduced.append(Operation("t",(i,)))
                    else:
                        seq.extend((Operation("t",(i,)),Operation("t",(i,))))
                        reduced.append(Operation("s",(i,)))
                p=c1.then(ProgramIR(n,tuple(seq))).then(c2)
                ref=c1.then(ProgramIR(n,tuple(reduced))).then(c2)
                mutant=p.then(ProgramIR(n,(Operation("x",(0,)),)))
                # A diagonal block preserves Z-type middle observables;
                # derive independently through the two unrelated Clifford blocks.
                middle=Observable(n,0,(1<<n)-1,seed%2)
                before=obs(tableau(c1).inverse()(pauli(middle)),n)
                after=obs(tableau(c2)(pauli(middle)),n)
                bad=Observable(n,before.x,before.z,1-before.sign)
                plan=ContractIR(n,(transition("commute",before=before,after=after),
                    transition("wrong-sign",before=bad,after=after),
                    NamedDomain("equivalent",Equivalent(Reference(n,ref.digest))),
                    NamedDomain("wrong-reference",Equivalent(Reference(n,mutant.digest)))))
                refs={ref.digest:ref,mutant.digest:mutant}
                expected=("PASS","FAIL","PASS","FAIL")
                if n<=8:
                    u=Operator(to_qiskit(p)).data
                    def matrix(o):
                        label=("-" if o.sign else "+")+"".join("IXZY"[((o.x>>j)&1)+2*((o.z>>j)&1)] for j in reversed(range(n)))
                        return Pauli(label).to_matrix()
                    for c,want in zip(plan.claims[:2],expected[:2]):
                        delta=np.max(abs(u.conj().T@matrix(c.after)@u-matrix(c.before)))
                        need(("PASS" if delta<1e-9 else "FAIL")==want,"matrix transition")
                    for r,want in zip((ref,mutant),expected[2:]):
                        v=Operator(to_qiskit(r)).data
                        need(("PASS" if abs(abs(np.trace(u.conj().T@v))/(1<<n)-1)<1e-9 else "FAIL")==want,"matrix equivalent")
                report,ms=timed(lambda:SDKSession().verify(p,plan,portable=True,references=refs))
                need(report.portable_complete and not report.accepted and tuple(r.verdict for r in report.rows)==expected,"session mixed replay")
                replay=check_specialized(p,plan,report.evidence,references=refs)
                need(replay.status=="valid" and replay.verdicts==expected,"independent envelope")
                need(sum(replay.work)<=2_000_000,"global quota")
                for key,value in (("verdict","PASS"),("work",True),("route","wrong")):
                    obj=json.loads(report.evidence);obj["rows"][1][key]=value
                    need(check_specialized(p,plan,canonical(obj),references=refs).status=="invalid","tamper")
                partial=SDKSession().verify(p,plan,portable=True,references=refs,max_work=1)
                need(not partial.portable_complete and not partial.accepted,"budget block")
                strict=ContractIR(n,(NamedDomain("strict",Equivalent(Reference(n,ref.digest),strict=True)),))
                sr=SDKSession().verify(p,strict,portable=True,references={ref.digest:ref})
                need(sr.rows[0].verdict=="UNSUPPORTED" and not sr.portable_complete,"strict phase admission")
                yield dict(width=n,seed=seed,odd=odd,gates=len(p.operations),checks=4,work=sum(replay.work),bytes=len(report.evidence),session_ms=ms,verdicts=list(replay.verdicts))
def main():
    task,out=sys.argv[1:];rows=[];error=None
    try:
        for row in globals()[task]():
            rows.append(row);print(json.dumps(dict(task=task,row=row)),flush=True)
    except Exception:
        error=traceback.format_exc()
    result=dict(schema="qcontract.complexity-stress/v1",task=task,rows=rows,error=error,versions={p:md.version(p) for p in ("qcontract-p02-core-local","qiskit","numpy","stim")})
    Path(out).write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(dict(task=task,count=len(rows),error=error)),flush=True)
    if error:raise SystemExit(1)
if __name__=="__main__":main()
