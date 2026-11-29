import unittest
from fractions import Fraction
from research.qcontract_v0.models import Observable, ProgramIR
from research.qcontract_v0.contracts import Claim, ContractIR
from research.qcontract_v0.domains import (
    NamedDomain, Reference, Dyadic, CleanInput, RelativeAction, Equivalent,
    Separable, ZBranch, SumTransition, NoiseAfter, Correctable,
)

class DomainTests(unittest.TestCase):
    def test_all_ten_roundtrip(self):
        x,z,i=map(Observable.from_label,("IX","IZ","II"))
        ref=Reference(2,ProgramIR(2).digest)
        specs=(
            CleanInput((1,)), RelativeAction(ref,(1,)), Equivalent(ref,True),
            Separable(1), ZBranch(0,0,z,Dyadic(1,0,0),Dyadic(1,0,0)),
            SumTransition(((x,Fraction(1,3)),),((x,Fraction(1,3)),)),
            NoiseAfter(z,z,((i,1),),1),
            Correctable((Observable.from_label("ZZ"),),(i,)),
        )
        claims=(Claim("transition","transition",x,x),Claim("state","state-eigen",z))+tuple(
            NamedDomain(str(k),s) for k,s in enumerate(specs))
        p=ContractIR(2,claims)
        self.assertEqual(len(p.claims),10)
        self.assertEqual(p,ContractIR.from_json(p.to_json()))
        self.assertEqual(p.digest,ContractIR.from_json(p.to_json()).digest)

    def test_bad_domains(self):
        x,z,i=map(Observable.from_label,("IX","IZ","II"))
        cases=(
            CleanInput((1,1)), CleanInput((True,)),
            RelativeAction(Reference(1,ProgramIR(1).digest),(1,)),
            Equivalent(Reference(2,ProgramIR(2).digest),1),
            Separable(3), ZBranch(2,0,z,Dyadic(1,0,0),Dyadic(1,0,0)),
            SumTransition(((x,0.5),),((x,Fraction(1,2)),)),
            NoiseAfter(z,z,((i,1),),2),
            Correctable((x,z),(i,)), Correctable((z,z),(i,)),
            Correctable((z,),(Observable.from_label("I"),)),
        )
        for spec in cases:
            with self.subTest(spec=spec), self.assertRaises((TypeError,ValueError)):
                ContractIR(2,(NamedDomain("bad",spec),))
        with self.assertRaises(ValueError): Dyadic(2,0,1)
        with self.assertRaises(ValueError): Reference(2,"x"*64)

    def test_bad_serialized(self):
        data=b'{"schema":"qcontract.contract-plan/v1","width":2,"claims":[{"name":"bad","domain":"equivalent","specification":{"reference":{"width":2,"program_digest":"0000000000000000000000000000000000000000000000000000000000000000"},"strict":false,"extra":1}}]}'
        with self.assertRaises(ValueError): ContractIR.from_json(data)

if __name__=="__main__":
    unittest.main()
