"""FRQ diagnostic on the installed core; independent NumPy matrix oracle.
No hardware, general proof, human evaluation or production claim.
"""
import collections, itertools, json, random, sys, hashlib
from pathlib import Path
import numpy as np
from qcontract import Circuit, ContractIR, ProgramIR, ExecutionPolicy, transition, state_eigen
from qcontract.models import Operation, canonical
from qcontract.sdk_workflow import bind, SDKPolicy
from qcontract.execution_policy import execute
rng=random.Random(20261203)
I=np.eye(2,dtype=complex); X=np.array([[0,1],[1,0]],complex)
Y=np.array([[0,-1j],[1j,0]],complex); Z=np.diag([1,-1]); H=(X+Z)/np.sqrt(2)
S=np.diag([1,1j]); T=np.diag([1,np.exp(1j*np.pi/4)])
G={'h':H,'x':X,'z':Z,'s':S,'sdg':S.conj().T,'t':T,'tdg':T.conj().T}
P={'I':I,'X':X,'Y':Y,'Z':Z}
def tensor(seq):
    a=np.array([[1]],complex)
    for x in seq: a=np.kron(a,x)
    return a
def pauli(label):
    return (-1 if label.startswith('-') else 1)*tensor(P[c] for c in label.lstrip('-'))
def gate(n,o):
    if o.gate=='cx':
        a,b=o.wires; v=np.zeros((2**n,2**n),complex)
        for j in range(2**n): v[j^((1<<b) if j&(1<<a) else 0),j]=1
        return v
    return tensor(G[o.gate] if j==o.wires[0] else I for j in reversed(range(n)))
def op(n,gs):
    g=rng.choice(gs)
    return Operation(g,tuple(rng.sample(range(n),2)) if g=='cx' else (rng.randrange(n),))
def label(n): return ''.join(rng.choice('IXYZ') for _ in range(n))
def main():
    counts=collections.Counter(); errors=[]; max_error=0.; raw_rows=[]
    for idx in range(300):
        n=1+idx%4; gs=['h','x','z','s','sdg']+(['cx'] if n>1 else [])
        ops=[op(n,gs) for _ in range(rng.randrange(0,30))]
        if idx%3==1:
            k=rng.randrange(len(ops)+1); ops[k:k]=[op(n,['t','tdg']) for _ in range(1+rng.randrange(9))]
        if idx%3==2: ops=[op(n,gs+['t','tdg']) for _ in range(rng.randrange(1,25))]
        p=ProgramIR(n,tuple(ops)); u=np.eye(2**n,dtype=complex)
        for o in ops: u=gate(n,o)@u
        state=u[:,0]
        for backend in ('dense','sparse','dense-vector'):
            out,_=execute(p,ExecutionPolicy(backend=backend))
            got=np.zeros(2**n,complex)
            if backend=='sparse':
                for i,v in out.amplitudes: got[i]=v
            else: got=np.array(out.amplitudes)
            err=float(np.max(np.abs(got-state))); max_error=max(max_error,err); counts['execution_'+backend]+=1
            if err>1e-10: errors.append(['execution',idx,backend,err])
        a=label(n); image=u.conj().T@pauli(a)@u; best=None
        for chars in itertools.product('IXYZ',repeat=n):
            q=''.join(chars); coeff=np.trace(pauli(q)@image)/(2**n)
            if abs(abs(coeff)-1)<1e-9 and abs(coeff.imag)<1e-9:
                best=('-' if coeff.real<0 else '')+q; break
        b=best if best and idx%2==0 else (('-'+best) if best and not best.startswith('-') else (best.lstrip('-') if best else label(n)))
        spec=ContractIR(n,(transition('transition',before=b,after=a),state_eigen('state',observable=a)))
        expected=[bool(np.max(np.abs(image-pauli(b)))<1e-9),bool(np.linalg.norm(pauli(a)@state-state)<1e-9)]
        for portable in (True,False):
            w=bind(spec,policy=SDKPolicy(portable=portable)); rep=w.verify(p)
            actual=[x.verdict for x in rep.rows]; counts['contract_rows']+=len(actual)
            raw_rows.append({'case':idx,'portable':portable,'program':p.digest,'expected':expected,'actual':actual})
            for i,v in enumerate(actual):
                counts[v]+=1
                if (v=='PASS' and not expected[i]) or (v=='FAIL' and expected[i]): errors.append(['oracle',idx,portable,i,v,expected[i]])
            if portable and rep.evidence:
                rr=w.replay(p,rep.evidence); counts['replays']+=1
                if rr.established != (rep.accepted and rep.portable_complete): errors.append(['replay',idx])
                if rep.portable_complete:
                    data=json.loads(rep.evidence); data['rows'][0]['verdict']='FAIL' if actual[0]=='PASS' else 'PASS'
                    bad=w.replay(p,canonical(data)); counts['tamper']+=1
                    if bad.established or bad.status=='valid': errors.append(['tamper',idx])
            try: w.run(p,execution_policy=ExecutionPolicy()); succeeded=True
            except ValueError: succeeded=False
            counts['execution_gates']+=1
            if succeeded != (rep.accepted and (not portable or rep.portable_complete)): errors.append(['gate',idx,portable])
    p=Circuit(2).h(0).cx(0,1).snapshot(); w=bind(ContractIR.states(2,XX='XX',ZZ='ZZ')); raw=w.verify(p).evidence
    for i in range(1000):
        b=bytearray(raw); pos=rng.randrange(len(b)); b[pos]=rng.randrange(256)
        if b==raw: continue
        counts['fuzz']+=1
        try:
            if w.replay(p,bytes(b)).established: errors.append(['fuzz accepted',i])
        except Exception as e: errors.append(['fuzz exception',i,type(e).__name__])
    result={'seed':20261203,'python':sys.version,'numpy':np.__version__,'counts':dict(counts),'max_amplitude_error':max_error,'errors':errors,'rows':raw_rows}
    Path('frq-runtime-results.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))
    assert not errors, errors[:10]
    assert counts['PASS'] and counts['FAIL'] and counts['UNSUPPORTED']
if __name__=='__main__': main()
