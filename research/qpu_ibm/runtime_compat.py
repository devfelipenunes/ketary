"""No credentials or QPU: exercise the client-side sampler on a local fake backend."""
import json
from pathlib import Path
from qiskit_ibm_runtime.executor_sampler import Sampler
from qiskit_ibm_runtime.fake_provider import FakeManilaV2
from pilot import matched_portfolio, matched_isa, matched_results, portfolio, require

def main():
    backend=FakeManilaV2()
    records,_=matched_portfolio()
    isa=matched_isa(records,backend)
    result=Sampler(mode=backend,options={"simulator":{"seed_simulator":42}}).run(isa,shots=128).result()
    rows,comparisons=matched_results(records,result,128)
    # No noiseless accuracy assertion on a fake device; check result schema.
    require(len(rows)==4,"Unexpected PUB count")
    ghz=portfolio((3,5))
    from qiskit.transpiler import generate_preset_pass_manager
    pm=generate_preset_pass_manager(backend=backend,optimization_level=1,seed_transpiler=42)
    compiled=pm.run([x[0] for x in ghz])
    require(len(compiled)==4,"Unexpected GHZ count")
    Path("qpu-runtime-compat.json").write_text(json.dumps({"mode":"local_fake_backend","physical_jobs":0,
        "bell_rows":rows,"comparisons":comparisons,"ghz_compiled":[{"depth":c.depth(),"gates":dict(c.count_ops())} for c in compiled]},indent=2))
    print("Client sampler local compatibility passed")
if __name__=="__main__": main()
