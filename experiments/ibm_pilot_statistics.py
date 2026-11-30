"""Offline preregistration diagnostics for first IBM pilot; no provider access."""
import json,math
def wilson(k,n,z=1.959963984540054):
    assert type(k) is int and type(n) is int and 0<=k<=n and n>0
    p=k/n;den=1+z*z/n;center=(p+z*z/(2*n))/den
    half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return max(0.,center-half),min(1.,center+half)
def main():
    shots=1024;rows=[]
    # ZZ support and global-X parity in distinct circuits, +/- phase controls.
    for family,width in (("bell",2),("ghz",4)):
        for phase in (1,-1):
            for observable in ("ZZ","X"*width):
                sign=1 if observable=="ZZ" else phase
                lo,hi=wilson(shots,shots)
                assert lo>0.99 and hi<=1
                rows.append(dict(family=family,width=width,phase=phase,observable=observable,
                    expected_sign=sign,shots_proposed=shots,ideal_success_interval=[lo,hi]))
    # Deterministic synthetic boundary checks for a directional success probability.
    assert wilson(1024,1024)[0]>0.75
    assert wilson(768,1024)[0]<0.75
    assert wilson(512,1024)[1]<0.75
    print(json.dumps(dict(review_status="draft",physical_jobs=0,proposed_total_shots=sum(r["shots_proposed"] for r in rows),
        threshold_proposed=0.75,confidence="Wilson marginal 95%, no multiplicity adjustment; descriptive only",
        rows=rows,scope="Synthetic ideal counts only; actual backend, calibration, quota and acceptance must be frozen before submission"),indent=2))
if __name__=="__main__":main()
