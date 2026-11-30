"""Matched deterministic Clifford properties versus actual QuCheck 0.0.2.

Separate legacy Qiskit environment; generated properties are authored
controls, not reproduction of the full published mutation study.
"""
import contextlib,importlib.metadata as md,json,pathlib,sys,tempfile
from qucheck.coordinator import Coordinator
from qiskit_aer import AerSimulator
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]))
from research.qcontract_v0.authoring_pilot import Circuit
from research.qcontract_v0.models import Observable
from research.qcontract_v0.wide_clifford import state_eigen

CASES=[(bit,mutant) for bit in (0,1) for mutant in (False,True)]
def main():
    rows=[]
    with tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td)
        code="from qucheck.property import Property\nfrom qucheck.input_generators import Integer\nfrom qiskit import QuantumCircuit\n"
        for bit,mutant in CASES:
            name=f"Input{bit}{'Mutant' if mutant else 'Correct'}"
            code+=f"""
class {name}(Property):
    def get_input_generators(self):
        return [Integer({bit},{bit})]
    def preconditions(self, bit):
        return True
    def operations(self, bit):
        c=QuantumCircuit(1)
        if bit:c.x(0)
        c.h(0)
        if {mutant!r}:c.z(0)
        c.h(0)
        self.statistical_analysis.assert_probability(self,[0],c,[float(1-bit)],basis=["z"])
"""
            c=Circuit(1)
            if bit:c.x(0)
            c.h(0)
            if mutant:c.z(0)
            c.h(0)
            p=c.snapshot()
            status=state_eigen(p,Observable(1,0,1,bit)).status
            rows.append({"property":name,"bit":bit,"mutation":mutant,"expected":"FAIL" if mutant else "PASS","qcontract":status,"digest":p.digest})
        (root/"qcontract_pilot_properties.py").write_text(code,encoding="utf-8")
        coordinator=Coordinator(num_inputs=3,random_seed=1234,alpha=0.01,backend=AerSimulator(seed_simulator=1234))
        with contextlib.redirect_stdout(sys.stderr):
            result=coordinator.test(str(root),measurements=512,run_optimization=True)
        passed={x.__name__ for x in coordinator.test_runner.list_passing_properties()}
        failed={x.__name__ for x in coordinator.test_runner.list_failing_properties()}
        assert not passed&failed
        assert passed|failed=={r["property"] for r in rows}
        for r in rows:r["qucheck"]="PASS" if r["property"] in passed else "FAIL"
    print(json.dumps({"schema":"qcontract.qucheck-pilot/v1","versions":{k:md.version(k) for k in ("qucheck","qiskit","qiskit-aer","numpy","scipy")},
        "scope":"deterministic output properties only, statistical acceptance is not exact proof; not original mutation corpus",
        "seed":1234,"inputs_per_property":3,"shots":512,"alpha":0.01,
        "circuits_executed":result.number_circuits_executed,"rows":rows},indent=2))
    assert all(r["qcontract"]==r["qucheck"]==r["expected"] for r in rows)
if __name__=="__main__":main()
