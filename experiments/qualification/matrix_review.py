"""Auxiliary matrix oracle, installed wheel only; not an independent human audit."""
import itertools,json,random,sys
import numpy as np
from qcontract_v0_preview import Circuit,Observable,ContractIR,transition
from qcontract_v0_preview.next_session import VerificationSession
from qcontract_v0_preview.portable_report import check_report
I=np.eye(2,dtype=complex);X=np.array([[0,1],[1,0]],complex);Y=np.array([[0,-1j],[1j,0]],complex);Z=np.diag([1,-1]).astype(complex);H=(X+Z)/np.sqrt(2);S=np.diag([1,1j]);D={'I':I,'X':X,'Y':Y,'Z':Z};G={'h':H,'s':S,'sdg':S.conj().T,'x':X,'z':Z}
def kron(xs):
    r=np.array([[1]],complex)
    for x in xs:r=np.kron(r,x)
    return r
def matrix(n,op):
    g,a,*rest=op
    if g!='cx':return kron([G[g] if j==a else I for j in reversed(range(n))])
    b=rest[0];u=np.zeros((2**n,2**n),complex)
    for j in range(2**n):u[j^((1<<b) if j&(1<<a) else 0),j]=1
    return u
def main():
    assert sys.version_info[:2]==(3,12)
    rng=random.Random(18613);count=0;replay_count=0;mutations=0
    for n in (2,3,4):
        labels=[''.join(x) for x in itertools.product('IXYZ',repeat=n)]
        paulis=np.array([kron([D[x] for x in l]) for l in labels]);vectors=paulis.reshape(len(labels),-1)
        ops=[(g,a) for g in G for a in range(n)]+[('cx',a,b) for a in range(n) for b in range(n) if a!=b]
        seqs=[()]+[(x,) for x in ops]+[tuple(rng.choice(ops) for _ in range(rng.randrange(2,35))) for _ in range(100)]
        for seq in seqs:
            c=Circuit(n);u=np.eye(2**n,dtype=complex)
            for op in seq:c.append(*op);u=matrix(n,op)@u
            p=c.snapshot();session=VerificationSession()
            choices=range(len(labels)) if n==2 else rng.sample(range(len(labels)),16)
            for idx in choices:
                a=u.conj().T@paulis[idx]@u
                coefficients=(vectors.conj()@a.ravel())/(2**n)
                k=int(np.argmax(abs(coefficients)));sign=int(coefficients[k].real<0)
                assert np.allclose(a,(-1)**sign*paulis[k],rtol=0,atol=1e-10)
                after=Observable.from_label(labels[idx]);before=Observable.from_label(('-' if sign else '')+labels[k]);wrong=Observable(n,before.x,before.z,before.sign^1)
                plan=ContractIR(n,(transition('right',before=before,after=after),transition('wrong',before=wrong,after=after)))
                r=session.evaluate(p,plan,evidence=True)
                assert tuple(x.verdict for x in r.rows)==('PASS','FAIL'),(n,seq,labels[idx])
                assert r.portable_evidence_complete and tuple(x.verdict for x in check_report(p,plan,r.wide_evidence).rows)==('PASS','FAIL')
                count+=2;replay_count+=2
                if idx==0:
                    for raw in (r.wide_evidence+b'\n',b'['*1200+b']'*1200,b'\xff',b'{"schema":0,'+r.wide_evidence[1:]):
                        assert check_report(p,plan,raw).status=='invalid';mutations+=1
    assert (count,replay_count,mutations)==(11776,11776,632)
    print(json.dumps(dict(python=sys.version,numpy=np.__version__,seed=18613,verdict_controls=count,replay_controls=replay_count,malformed_controls=mutations,status="passed",scope="Independent mathematical oracle; author-controlled finite cases; not an external audit"),indent=2))
if __name__=='__main__':main()
