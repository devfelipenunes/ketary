import pytest
from qcontract import Circuit, ContractIR, state_eigen, Observable, verify

def test_same_width_identity_composition():
    a=Circuit(2).h(0).cx(0,1).snapshot()
    b=Circuit(2).z(1).snapshot()
    old=Circuit(2).extend(a,wires=(0,1)).extend(b,wires=(0,1)).snapshot()
    new=Circuit.from_program(a).extend(b).snapshot()
    assert new==old==a.then(b)
    assert new.digest==old.digest and new.to_json()==old.to_json()

def test_new_builder_does_not_mutate_source():
    a=Circuit(2).h(0).snapshot()
    builder=Circuit.from_program(a)
    before=a.digest
    builder.cx(0,1)
    assert a.digest==before and len(a.operations)==1
    plan=ContractIR(2,(state_eigen("XX",observable=Observable.from_label("XX")),))
    assert verify(builder.snapshot(),plan)[0].status=="PASS"

def test_composition_inverse_and_tail():
    a=Circuit(2).h(0).s(1).cx(0,1).snapshot()
    p=Circuit.from_program(a.then(a.adjoint())).z(0).snapshot()
    old=a.then(a.adjoint()).then(Circuit(2).z(0).snapshot())
    assert p==old and p.digest==old.digest

def test_explicit_mapping_and_atomic_rejection():
    a=Circuit(2).h(0).cx(0,1).snapshot()
    b=Circuit(3).x(0)
    before=b.snapshot()
    for wires in (None,(0,0),(0,3),(0,),[0,1],(True,1)):
        with pytest.raises((ValueError,TypeError)):
            b.extend(a,wires=wires)
        assert b.snapshot()==before
    assert b.extend(a,wires=(1,2)).snapshot()==Circuit(3).x(0).h(1).cx(1,2).snapshot()
    with pytest.raises(TypeError):
        Circuit.from_program("not a program")

def test_gate_cap_atomic():
    p=Circuit(1)
    from qcontract.models import Operation, ProgramIR, MAX_GATES
    a=ProgramIR(1,(Operation("x",(0,)),)*MAX_GATES)
    p.extend(a)
    before=p.snapshot()
    with pytest.raises(ValueError):
        p.extend(Circuit(1).h(0).snapshot())
    assert p.snapshot()==before
