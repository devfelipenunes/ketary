"""Negative controls for the installed core worker response boundary."""
import json
import subprocess
import unittest
from unittest.mock import patch
from research.qcontract_v0.preview import Circuit, Observable, ContractIR, state_eigen
from research.qcontract_v0.isolated_verify import verify_isolated

class WorkerResponseTests(unittest.TestCase):
    def test_reject_inconsistent_response(self):
        p=Circuit(2).h(0).cx(0,1).snapshot()
        plan=ContractIR(2,(state_eigen("X",observable=Observable.from_label("XX")),))
        row={"name":"X","status":"PASS","route":"wide-clifford","work":2}
        report={"program":p.digest,"contract":plan.digest,"status":"completed","rows":[row]}
        def call(raw,quota=2_000_000):
            with patch("research.qcontract_v0.isolated_verify.subprocess.run",
                       return_value=subprocess.CompletedProcess([],0,raw,b"")):
                return verify_isolated(p,plan,max_work=quota)
        self.assertEqual(call(json.dumps(report).encode())["status"],"completed")
        for change in ({"route":"native"},{"work":True},{"work":1},{"work":3},
                       {"status":"UNSUPPORTED"},{"status":"INCONCLUSIVE"},{"name":"Z"},{"extra":1}):
            raw=json.dumps({**report,"rows":[{**row,**change}]}).encode()
            self.assertEqual(call(raw)["status"],"worker-error",change)
        self.assertEqual(call(json.dumps(report).encode(),1)["status"],"worker-error")
        exhausted={**report,"rows":[{**row,"status":"INCONCLUSIVE","work":0}]}
        self.assertEqual(call(json.dumps(exhausted).encode(),1)["status"],"completed")
        for raw in (b'{"status":"resource-limit","rows":[],"rows":[]}',
                    b'{"status":"resource-limit","rows":[],"extra":1}',b"["*2000+b"]"*2000):
            self.assertEqual(call(raw)["status"],"worker-error")
        self.assertEqual(call(b'{"status":"resource-limit","rows":[]}')["status"],"resource-limit")

if __name__=="__main__":unittest.main()
