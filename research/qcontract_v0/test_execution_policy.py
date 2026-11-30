import unittest
from research.qcontract_v0.models import Observable,ProgramIR
from research.qcontract_v0.contracts import ContractIR
from research.qcontract_v0.preview import Circuit,state_eigen,compile_checked,run_checked
from research.qcontract_v0.execution_policy import ExecutionPolicy,execute
from research.qcontract_v0.sparse_backend import ResourceLimit

class ExecutionPolicyTests(unittest.TestCase):
    def test_separate_execution_budget(self):
        p=Circuit(2).h(0).cx(0,1).snapshot()
        c=ContractIR(2,(state_eigen("correlation",observable=Observable.from_label("XX")),))
        a=compile_checked(p,c)
        for backend,work,support in (("dense",8,4),("sparse",4,2)):
            policy=ExecutionPolicy(backend,work,support)
            result,usage=run_checked(a,c,backend=backend,execution_policy=policy,report_usage=True)
            self.assertEqual((usage.work,usage.peak_support),(work,support))
            self.assertEqual(usage.backend,backend)
            self.assertAlmostEqual(result.expectation(Observable.from_label("XX")),1)
            for bad in (ExecutionPolicy(backend,work-1,support),ExecutionPolicy(backend,work,support-1)):
                with self.assertRaises(ResourceLimit):run_checked(a,c,backend=backend,execution_policy=bad)
        with self.assertRaises(ValueError):run_checked(a,c,execution_policy=ExecutionPolicy("dense"))
        with self.assertRaises(ValueError):run_checked(a,c,report_usage=1)
        with self.assertRaises(ValueError):run_checked(a,c,max_work=1,execution_policy=ExecutionPolicy())
    def test_width_and_types(self):
        with self.assertRaises(ResourceLimit):execute(ProgramIR(1024),ExecutionPolicy("dense"))
        for kwargs in ({"max_work":True},{"max_support":0},{"backend":"auto"},{"max_work":4_000_001}):
            with self.assertRaises(ValueError):ExecutionPolicy(**kwargs)
if __name__=="__main__":unittest.main()
