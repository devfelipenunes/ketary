import pytest
from qcontract import Circuit,ContractIR
from qcontract.models import ProgramIR,Operation
from qcontract.domains import NamedDomain,Equivalent,Reference
from qcontract.sdk_admission import admit_references

def test_reference_inventory():
    p=Circuit(1).t(0).snapshot()
    r=Circuit(1).t(0).t(0).snapshot()
    plan=ContractIR(1,tuple(NamedDomain(str(i),Equivalent(Reference(1,r.digest))) for i in range(64)))
    refs={r.digest:r}
    a=admit_references(p,plan,refs,max_preparation_operations=3)
    assert a.total_operations==3 and len(a.references)==1
    refs.clear()
    assert dict(a.references)=={r.digest:r}
    with pytest.raises(ValueError):admit_references(p,plan,{r.digest:r},max_preparation_operations=2)
    with pytest.raises(ValueError):admit_references(p,plan,{r.digest:p})
    with pytest.raises(ValueError):admit_references(p,plan,{r.digest:r,p.digest:p})
    with pytest.raises(ValueError):admit_references(p,plan,{r.digest:r},max_preparation_operations=True)

def test_reference_cap():
    p=ProgramIR(1)
    a=ProgramIR(1,(Operation("x",(0,)),)*60000)
    b=ProgramIR(1,(Operation("z",(0,)),)*60000)
    plan=ContractIR(1,(NamedDomain("a",Equivalent(Reference(1,a.digest))),NamedDomain("b",Equivalent(Reference(1,b.digest)))))
    with pytest.raises(ValueError,match="reference operation cap"):admit_references(p,plan,{a.digest:a,b.digest:b})
