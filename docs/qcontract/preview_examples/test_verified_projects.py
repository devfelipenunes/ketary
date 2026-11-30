"""Executable examples against the installed local preview.

The claims are specified directly from the intended behavior, not generated
from circuit output. These are authored regression fixtures, not user trials.
"""
from qcontract_v0_preview import (
    Circuit, Observable, ContractIR, transition, state_eigen,
    verify, compile_checked, run_checked, resources,
)
from qcontract_v0_preview.portable_report import make_report, check_report
import pytest


def obs(label):
    return Observable.from_label(label)


def test_bell_phase_debugging():
    intended = ContractIR(2, (
        state_eigen("X correlation", observable=obs("XX")),
        state_eigen("Z correlation", observable=obs("ZZ")),
    ))
    correct = Circuit(2).h(0).cx(0,1).snapshot()
    mutant = Circuit(2).h(0).cx(0,1).z(0).snapshot()
    assert [r.status for r in verify(correct,intended)] == ["PASS","PASS"]
    report = check_report(mutant,intended,make_report(mutant,intended))
    assert report.status == "valid"
    assert [r.verdict for r in report.rows] == ["FAIL","PASS"]
    with pytest.raises(ValueError):
        compile_checked(mutant,intended)
    result = run_checked(compile_checked(correct,intended),intended)
    assert set(result.sample(128,seed=7)) == {"00","11"}


def test_wide_ghz_and_rewrite():
    n = 1024
    builder = Circuit(n).h(0)
    for i in range(1,n):
        builder.cx(0,i)
    builder.x(0).x(0)
    p = builder.snapshot()
    intent = ContractIR(n, (
        state_eigen("global X",observable=Observable(n,(1<<n)-1,0)),
        state_eigen("end Z",observable=Observable(n,0,1|(1<<(n-1)))),
    ))
    a = compile_checked(p,intent)
    assert resources(a.program).gates == resources(p).gates-2
    report = check_report(a.program,intent,make_report(a.program,intent))
    assert report.status == "valid"
    assert all(r.verdict == "PASS" for r in report.rows)
    result = run_checked(a,intent)
    assert set(result.sample(128,seed=7)) == {"0"*n,"1"*n}


def test_compute_copy_uncompute():
    # q0=data, q1=workspace, q2=target, label order q2 q1 q0.
    compute = Circuit(3).cx(0,1).snapshot()
    copy = Circuit(3).cx(1,2).snapshot()
    uncompute = compute.adjoint()
    module = compute.then(copy).then(uncompute)
    intent = ContractIR(3, (
        transition("workspace Z preserved",before=obs("IZI"),after=obs("IZI")),
        transition("target XOR",before=obs("ZZZ"),after=obs("ZII")),
    ))
    assert [r.status for r in verify(module,intent)] == ["PASS","PASS"]
    mutant = compute.then(copy)
    assert verify(mutant,intent)[0].status == "FAIL"
    # Separate zero-input execution case: data=1, workspace=0, target=0.
    p = Circuit(3).x(0).snapshot().then(module)
    output = ContractIR(3, tuple(state_eigen(name,observable=obs(label))
        for name,label in (("data one","-IIZ"),("workspace zero","IZI"),("target one","-ZII"))))
    result = run_checked(compile_checked(p,output),output)
    assert result.sample(32,seed=7) == {"101":32}
