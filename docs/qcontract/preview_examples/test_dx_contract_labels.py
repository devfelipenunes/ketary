import pytest
from qcontract import Circuit, ContractIR, Observable, state_eigen, transition, verify

@pytest.mark.parametrize("label",["XX","-IZ","ZI","YI","I","-Y","XYZ"])
def test_state_label_normalizes_exactly(label):
    explicit=Observable.from_label(label)
    old=ContractIR(explicit.width,(state_eigen("property",observable=explicit),))
    new=ContractIR(explicit.width,(state_eigen("property",observable=label),))
    assert new==old and new.to_json()==old.to_json() and new.digest==old.digest
    p=Circuit(explicit.width).x(0).snapshot()
    assert verify(p,new)==verify(p,old)

@pytest.mark.parametrize("before,after",[("XX","IX"),("-IZ","-ZI"),("ZI","ZZ"),("YI","YI")])
def test_transition_label_mixed_and_explicit_parity(before,after):
    a,b=map(Observable.from_label,(before,after))
    old=ContractIR(2,(transition("property",before=a,after=b),))
    for x,y in ((before,after),(a,after),(before,b)):
        new=ContractIR(2,(transition("property",before=x,after=y),))
        assert new==old and new.to_json()==old.to_json() and new.digest==old.digest
        p=Circuit(2).cx(0,1).snapshot()
        assert verify(p,new)==verify(p,old)

@pytest.mark.parametrize("label",["","-","+X","X ","x","XQ",42,None,True])
def test_invalid_label_rejected(label):
    with pytest.raises((ValueError,TypeError)):
        state_eigen("bad",observable=label)

def test_width_not_inferred_or_padded():
    with pytest.raises(ValueError):
        transition("bad",before="X",after="XX")
    with pytest.raises(ValueError):
        ContractIR(2,(state_eigen("bad",observable="X"),))

def test_bell_mutant_quota_preserved():
    plan=ContractIR(2,(state_eigen("XX",observable="XX"),state_eigen("ZZ",observable="ZZ")))
    p=Circuit(2).h(0).cx(0,1).snapshot()
    m=Circuit(2).h(0).cx(0,1).z(0).snapshot()
    assert [r.status for r in verify(p,plan)]==["PASS","PASS"]
    assert [r.status for r in verify(m,plan)]==["FAIL","PASS"]
    assert [r.status for r in verify(p,plan,max_work=1)]==["INCONCLUSIVE"]*2
