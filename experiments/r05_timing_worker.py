"""Persistent wheel-isolated timing worker; same serialized input and output."""
import json,sys,time,gc,hashlib
from qcontract import Circuit,Observable,ContractIR,state_eigen,transition
from qcontract.next_session import VerificationSession
from qcontract.wide_clifford import image
def main():
    p=plan=None
    for line in sys.stdin:
        req=json.loads(line)
        if req["op"]=="load":
            c=Circuit(req["width"])
            for g,*ws in req["ops"]:getattr(c,g)(*ws)
            p=c.snapshot()
            claims=[]
            for i,(x,z,s) in enumerate(req["qs"]):
                o=Observable(p.width,x,z,s)
                claims.append(state_eigen(str(i),observable=o) if i%2 else transition(str(i),before=image(p,o).image,after=o))
            plan=ContractIR(p.width,tuple(claims))
            gc.collect()
            print(json.dumps({"loaded":True,"digest":p.digest,"contract":plan.digest}),flush=True)
        else:
            gc.collect()
            # Each request measures multiple fresh sessions, then a repeated
            # query in each; no import, IPC, GC or fixture construction timed.
            cold=warm=0;chosen=0
            for _ in range(req["loops"]):
                session=VerificationSession()
                t=time.perf_counter_ns();a=session.evaluate(p,plan);cold+=time.perf_counter_ns()-t
                t=time.perf_counter_ns();b=session.evaluate(p,plan);warm+=time.perf_counter_ns()-t
                assert a==b
                chosen+=getattr(session._prepared,"basis",None) is not None
            print(json.dumps({"cold_ns":cold/req["loops"],"warm_ns":warm/req["loops"],"summary":hashlib.sha256(a.summary()).hexdigest(),"basis":chosen}),flush=True)
if __name__=="__main__":main()
