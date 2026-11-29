import unittest
from dataclasses import FrozenInstanceError
from research.qcontract_v0.models import Operation, ProgramIR, Observable
from research.qcontract_v0.contracts import Claim, ContractIR


class ProgramTests(unittest.TestCase):
    def test_roundtrip(self):
        p = ProgramIR(2, (Operation("h", (0,)), Operation("cx", (0, 1))))
        self.assertEqual(p, ProgramIR.from_json(p.to_json()))
        self.assertEqual(p.digest, ProgramIR.from_json(p.to_json()).digest)
        self.assertNotEqual(p.digest, ProgramIR(3, p.operations).digest)
        self.assertNotEqual(p.digest, ProgramIR(2, p.operations[::-1]).digest)
        with self.assertRaises(FrozenInstanceError):
            p.width = 3

    def test_adjoint(self):
        p = ProgramIR(2, (Operation("s", (0,)), Operation("cx", (0, 1)), Operation("tdg", (1,))))
        self.assertEqual(p.adjoint().operations, (Operation("t", (1,)), Operation("cx", (0, 1)), Operation("sdg", (0,))))
        self.assertEqual(p, p.adjoint().adjoint())
        self.assertEqual(len(p.then(p.adjoint()).operations), 6)

    def test_invalid(self):
        for gate, wires in (("cx", (0, 0)), ("h", (True,)), ("rx", (0,)), ("h", (0, 1)), ("x", (-1,))):
            with self.subTest(gate=gate, wires=wires), self.assertRaises(ValueError):
                Operation(gate, wires)
        with self.assertRaises(ValueError):
            ProgramIR(1, (Operation("x", (1,)),))
        with self.assertRaises(ValueError):
            ProgramIR(2).then(ProgramIR(3))
        with self.assertRaises(ValueError):
            ProgramIR.from_json(b'{"width":2,"width":3}')
        with self.assertRaises(ValueError):
            ProgramIR.from_json(b'{"schema":"qcontract.program/v1","width":true,"wire_order":"little-endian","operations":[]}')


class ContractTests(unittest.TestCase):
    def test_width_and_order(self):
        self.assertEqual(Observable.from_label("ZI").mask_for(2), (0, 2, 0))
        self.assertEqual(Observable.from_label("-IY").mask_for(2), (1, 1, 1))
        self.assertNotEqual(Observable.from_label("IIIZ"), Observable.from_label("Z"))
        with self.assertRaises(ValueError):
            Observable.from_label("IIIZ").mask_for(1)

    def test_roundtrip(self):
        x, z = Observable.from_label("XX"), Observable.from_label("ZZ")
        spec = ContractIR(2, (Claim("transition", "transition", x, z), Claim("state", "state-eigen", z)))
        self.assertEqual(spec, ContractIR.from_json(spec.to_json()))
        self.assertEqual(spec.digest, ContractIR.from_json(spec.to_json()).digest)
        self.assertNotEqual(spec.digest, ContractIR(2, spec.claims[::-1]).digest)

    def test_invalid(self):
        z = Observable.from_label("Z")
        with self.assertRaises(ValueError):
            ContractIR(2, (Claim("state", "state-eigen", z),))
        with self.assertRaises(ValueError):
            Claim("transition", "transition", z)
        with self.assertRaises(ValueError):
            Claim("state", "state-eigen", z, z)
        with self.assertRaises(ValueError):
            ContractIR(1, (Claim("a", "state-eigen", z), Claim("a", "state-eigen", z)))
        with self.assertRaises(ValueError):
            ContractIR.from_json(b'{"schema":"qcontract.contract-plan/v1","width":1,"claims":[]}')
        with self.assertRaises(ValueError):
            Observable(1, True, 0)


if __name__ == "__main__":
    unittest.main()
