"""Structural admission tests run without the native extension or Qiskit."""
import unittest
from unittest.mock import patch
from research.qcontract_v0.models import ProgramIR, Operation, Observable
from research.qcontract_v0.contracts import ContractIR, Claim
from research.qcontract_v0.domains import NamedDomain, Reference, Equivalent, RelativeAction
from research.qcontract_v0.bridge import preparation_inventory, verify_program

class PreparationAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.p = ProgramIR(2, (Operation("h", (0,)), Operation("cx", (0,1))))
        self.ref = ProgramIR(2, (Operation("x", (0,)),))
        ref = Reference(2, self.ref.digest)
        self.plan = ContractIR(2, (NamedDomain("eq", Equivalent(ref, True)),
                                    NamedDomain("action", RelativeAction(ref, (1,)))))
        self.refs = {self.ref.digest: self.ref}

    def test_unique_reference_count_and_exact_boundary(self):
        r = preparation_inventory(self.p, self.plan, references=self.refs, max_preparation_operations=3)
        self.assertEqual(r, {"source_operations":2,"reference_operations":1,
                             "distinct_references":1,"combined_operations":3,"operation_cap":3})

    def test_reject_before_native_preparation(self):
        with patch("research.qcontract_v0.bridge.prepare_program") as prepare:
            for opts in ({"max_preparation_operations":2}, {"max_preparation_operations":True},
                         {"max_preparation_operations":200001}, {"max_work":0},
                         {"max_work":True}):
                with self.subTest(opts=opts), self.assertRaises(ValueError):
                    verify_program(self.p, self.plan, references=self.refs, **opts)
            for refs in ({}, {self.ref.digest:self.p}):
                with self.assertRaises(ValueError):
                    verify_program(self.p, self.plan, references=refs)
            prepare.assert_not_called()

    def test_zero_cap_empty_program(self):
        p = ProgramIR(2)
        z = Observable.from_label("IZ")
        plan = ContractIR(2, (Claim("z","state-eigen",z),))
        self.assertEqual(preparation_inventory(p,plan,max_preparation_operations=0)["combined_operations"],0)

if __name__ == "__main__":
    unittest.main()
