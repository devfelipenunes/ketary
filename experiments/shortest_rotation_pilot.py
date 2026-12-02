"""OPT08 pilot: shorter admitted words, explicit numerical quality trade-offs.

No change to the default synthesis or SDK. Same library, same target angles.
Compare nearest-distance vs shortest-within-tolerance, not a certified
global minimum over all Clifford+T words. Evaluate actual LiH energies at
unchanged parameters; per-rotation tolerance does not establish chemistry accuracy.
"""
import hashlib,json,math,statistics,sys,time,runpy
from pathlib import Path
import numpy as np
from qiskit.circuit.library import RXGate,RYGate,RZGate
from qiskit.quantum_info import Operator
from qcontract import Circuit
from qcontract.models import Operation,ProgramIR
from qcontract.qiskit_adapter import to_qiskit
from qcontract.variational import RotationLibrary,_distance
A=runpy.run_path(str(Path(__file__).with_name("application_suite.py")))

def require(ok,msg):
    if not ok:raise RuntimeError(msg)

def phase_norm(u,v):
    a=u/np.sqrt(np.linalg.det(u));b=v/np.sqrt(np.linalg.det(v))
    return float(min(np.linalg.norm(a-b,2),np.linalg.norm(a+b,2)))

def main():
    source,baseline,out=map(Path,sys.argv[1:])
    molecular=json.loads(source.read_text());previous=json.loads(baseline.read_text())
    lib=RotationLibrary(max_depth=20,max_states=32768)
    rotations=[];programs={};tolerances=(.025,.05,.10)
    for axis,G in zip("xyz",(RXGate,RYGate,RZGate)):
        for k in range(16):
            angle=k*math.pi/8;half=math.remainder(angle,2*math.pi)/2
            q=[math.cos(half),0.,0.,0.];q["xyz".index(axis)+1]=math.sin(half)
            target=tuple(q)
            t=time.perf_counter_ns()
            values=[(_distance(p,target),len(w),w) for p,w in lib._entries]
            elapsed=time.perf_counter_ns()-t
            expected=min(values)
            nearest=lib.synthesize(axis,angle,tolerance=.10)
            require((nearest.estimated_error,len(nearest.program.operations),tuple(o.gate for o in nearest.program.operations))==expected,"reference drift")
            for tol in tolerances:
                admitted=[(n,e,w) for e,n,w in values if e<=tol]
                row=dict(axis=axis,k=k,tolerance=tol,nearest_error=expected[0],nearest_gates=expected[1],admitted=len(admitted),exhaustive_scan_ns=elapsed)
                if not admitted:
                    require(expected[0]>tol,"missing admissible nearest")
                    row.update(shortest_gates=None,shortest_error=None,independent_error=None,gate_savings=None)
                else:
                    n,e,w=min(admitted)
                    p=ProgramIR(1,tuple(Operation(g,(0,)) for g in w))
                    measured=phase_norm(Operator(G(angle)).data,Operator(to_qiskit(p)).data)
                    require(abs(measured-e)<1e-9 and measured<=tol+1e-12,"matrix tolerance disagreement")
                    require(n<=expected[1],"length regression")
                    row.update(shortest_gates=n,shortest_error=e,independent_error=measured,gate_savings=expected[1]-n)
                    programs[axis,k,tol]=p
                rotations.append(row)
    summaries=[]
    for tol in tolerances:
        eligible=[r for r in rotations if r["tolerance"]==tol and r["admitted"]]
        summaries.append(dict(tolerance=tol,admitted=len(eligible),misses=48-len(eligible),shorter=sum(r["gate_savings"]>0 for r in eligible),nearest_total_gates=sum(r["nearest_gates"] for r in eligible),shortest_total_gates=sum(r["shortest_gates"] for r in eligible),max_independent_error=max((r["independent_error"] for r in eligible),default=None)))
    # Replay the previously selected angles on both SDKs. A shorter word
    # is only numerically close to the nominal rotation, not necessarily
    # to the previous optimized molecular state.
    rows=[]
    for r,b in zip(molecular["rows"],previous["rows"],strict=True):
        require(r["distance_angstrom"]==b["distance_angstrom"],"geometry drift")
        mat=np.array(r["matrix_ha"]);params=b["selected_angles_pi_over_8"]
        def build(shortest,tol):
            c=Circuit(2)
            for j,k in enumerate(params):
                if j==2:c.cx(0,1)
                p=programs["y",k,tol] if shortest else lib.synthesize("y",k*math.pi/8,tolerance=tol).require().program
                c.extend(p,wires=(j%2,))
            return [(o.gate,o.wires) for o in c.snapshot().operations]
        def check(ops):
            q=A["qiskit_state"](2,ops);c=A["qc_state"](2,ops);o=A["oracle"](2,ops)
            delta=float(max(np.max(abs(q-o)),np.max(abs(c-o))))
            require(delta<1e-9,"state oracle mismatch")
            energies=[float(np.vdot(s,mat@s).real) for s in (q,c,o)]
            require(max(energies)-min(energies)<1e-9,"energy oracle mismatch")
            error=energies[1]-r["casci_ha"]
            require(error>=-1e-8,"variational bound")
            return dict(gates=len(ops),energy_ha=energies[1],error_ha=error,chemical_accuracy=abs(error)<=.0016,oracle_delta=delta)
        original=check(build(False,.10))
        require(abs(original["error_ha"]-b["new_error_ha"])<1e-9,"previous molecular result drift")
        for tol in tolerances:
            row=dict(distance_angstrom=r["distance_angstrom"],parameters=params,tolerance=tol,original=original)
            if all(("y",k,tol) in programs for k in params):
                row["shortest"]=check(build(True,tol))
                row["gate_savings"]=original["gates"]-row["shortest"]["gates"]
                row["energy_change_ha"]=row["shortest"]["energy_ha"]-original["energy_ha"]
            else:row["shortest"]=None
            rows.append(row)
    result=dict(schema="qcontract.shortest-rotation-pilot/v1",scope="same finite library; shortest admissible word only within this library; numerical error up to global phase; no default change or proof of ideal rotation; fixed LiH parameters, not reoptimization",library_size=lib.size,summary=summaries,rotations=rotations,lih_fixed_parameters=rows)
    Path(out).write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(dict(summary=summaries,lih_fixed_parameters=rows)))
if __name__=="__main__":main()
