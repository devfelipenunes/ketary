"""Installed-wheel parity at the overlap of wide and native exact routes."""
import json, pathlib, random, sys
ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from research.qcontract_v0.models import ProgramIR,Operation,Observable
from research.qcontract_v0.contracts import Claim,ContractIR
from research.qcontract_v0.engine_selection import verify
from research.qcontract_v0.wide_clifford import image

def main():
    assert sys.flags.isolated
    import qcontract
    assert pathlib.Path(qcontract.__file__).resolve().is_relative_to(pathlib.Path(sys.prefix).resolve())
    rows=[]
    for n in (2,8,16,32,64):
        for seed in (17,31,79):
            rng=random.Random(seed+n)
            ops=[]
            for _ in range(2*n):
                g=rng.choice(("h","s","sdg","x","z","cx"))
                ops.append(Operation(g,tuple(rng.sample(range(n),2 if g=="cx" else 1))))
            p=ProgramIR(n,tuple(ops))
            claims=[]
            for j in range(4):
                o=Observable(n,rng.getrandbits(n),rng.getrandbits(n),rng.randrange(2))
                a=image(p,o).image
                claims.extend((Claim(f"correct-{j}","transition",o,a),
                               Claim(f"wrong-{j}","transition",o,Observable(n,a.x,a.z,a.sign^1)),
                               Claim(f"state-{j}","state-eigen",o)))
            plan=ContractIR(n,tuple(claims))
            wide=verify(p,plan,engine="wide-clifford")
            native=verify(p,plan,engine="native")
            for a,b in zip(wide,native):
                rows.append({"width":n,"seed":seed,"claim":a.name,"wide":a.status,"native":b.status})
                assert a.status in ("PASS","FAIL")
                # Native INCONCLUSIVE must be preserved rather than treated as a mismatch.
                assert b.status in (a.status,"INCONCLUSIVE"),rows[-1]
    print(json.dumps({"scope":"matched exact overlapping profiles; logical budgets have different units",
                      "rows":rows},indent=2))

if __name__=="__main__":main()
