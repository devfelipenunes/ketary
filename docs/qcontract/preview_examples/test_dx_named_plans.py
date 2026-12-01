import pytest
from qcontract import Circuit, ContractIR, Observable, state_eigen, transition, verify

def test_named_states_same_canonical_identity():
    old=ContractIR(2,(state_eigen("XX",observable="XX"),state_eigen("ZZ",observable="ZZ")))
    new=ContractIR.states(2,XX="XX",ZZ=Observable.from_label("ZZ"))
    p=Circuit(2).h(0).cx(0,1).snapshot()
    assert new==old and new.to_json()==old.to_json() and new.digest==old.digest
    assert verify(p,new)==verify(p,old)
    assert ContractIR.from_json(new.to_json())==old

def test_named_transitions_same_canonical_identity():
    old=ContractIR(2,(transition("control",before="XX",after="IX"),transition("target",before="ZZ",after="ZI")))
    new=ContractIR.transitions(2,control=("XX","IX"),target=("ZZ","ZI"))
    assert new==old and new.digest==old.digest
    p=Circuit(2).cx(0,1).snapshot()
    assert verify(p,new)==verify(p,old)
    assert ContractIR.transitions(2,width=("XX","IX")).claims[0].name=="width"

@pytest.mark.parametrize("factory",[
    lambda:ContractIR.states(2),
    lambda:ContractIR.states(2,bad="X"),
    lambda:ContractIR.states(2,**{" bad":"XX"}),
    lambda:ContractIR.states(2,**{str(i):"XX" for i in range(65)}),
    lambda:ContractIR.transitions(2,bad="XX"),
    lambda:ContractIR.transitions(2,bad=["XX","IX"]),
    lambda:ContractIR.transitions(2,bad=("XX","X")),
    lambda:ContractIR.transitions(2,bad=("XX",)),
    lambda:ContractIR.states(True,x="X"),
])
def test_reject_invalid_authoring(factory):
    with pytest.raises((ValueError,TypeError)):
        factory()

def test_order_and_names_are_not_discarded():
    a=ContractIR.states(2,XX="XX",ZZ="ZZ")
    b=ContractIR.states(2,ZZ="ZZ",XX="XX")
    assert a.digest!=b.digest
    assert [c.name for c in a.claims]==["XX","ZZ"]
