"""Detached typed ProgramIR serializer experiment; canonical bytes are the oracle."""
import hashlib,json,random,statistics,time,tracemalloc
from pathlib import Path
from qcontract.models import ProgramIR,Operation,GATES

def candidate(p):
    # Restricted to already validated immutable ProgramIR, never generic JSON.
    # Gate identifiers and wire integers are drawn from the closed typed model.
    if type(p) is not ProgramIR:raise TypeError("ProgramIR required")
    parts=[]
    for o in p.operations:
        parts.append('{"gate":"'+o.gate+'","wires":['+','.join(map(str,o.wires))+']}')
    return ('{"operations":['+','.join(parts)+'],"schema":"qcontract.program/v1","width":'+str(p.width)+',"wire_order":"little-endian"}').encode("ascii")

def main():
    rng=random.Random(42);rows=[]
    for n in (2,64,1024):
        for count in (0,64,4096,100000):
            ops=[]
            for _ in range(count):
                g=rng.choice(tuple(GATES))
                ops.append(Operation(g,tuple(rng.sample(range(n),GATES[g]))))
            p=ProgramIR(n,tuple(ops))
            expected=p.to_json();actual=candidate(p)
            assert actual==expected and ProgramIR.from_json(actual)==p
            assert hashlib.sha256(actual).hexdigest()==p.digest
            tasks=(p.to_json,lambda:candidate(p));raw=[[],[]];peak=[]
            for fn in tasks:fn()
            for _ in range(21):
                order=[0,1];rng.shuffle(order)
                for i in order:
                    t=time.perf_counter_ns();tasks[i]();raw[i].append(time.perf_counter_ns()-t)
            for fn in tasks:
                tracemalloc.start()
                try:fn();peak.append(tracemalloc.get_traced_memory()[1])
                finally:tracemalloc.stop()
            med=[statistics.median(x) for x in raw]
            rows.append({"width":n,"gates":count,"bytes":len(actual),"sha256":p.digest,"raw_ns":raw,"median_ns":med,"reduction":1-med[1]/med[0],"peak_traced_bytes":peak})
    Path("quality-serialization.json").write_text(json.dumps({"rows":rows,"scope":"typed program serialization only; shared CI; no generic JSON replacement, no runtime change"},indent=2))
    print(json.dumps([{k:r[k] for k in ("width","gates","reduction","peak_traced_bytes")} for r in rows]))
if __name__=="__main__":main()
