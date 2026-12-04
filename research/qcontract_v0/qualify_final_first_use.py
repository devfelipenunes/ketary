"""Offline first use and bounded trust-boundary smoke test (no source checkout)."""
import importlib.metadata
import json
import sys
import threading
from qcontract import Circuit, ContractIR, transition
from qcontract.sdk_workflow import bind, SDKPolicy
from qcontract.portable_clifford import produce, replay, MAX_BYTES
from qcontract.experimental_binary import produce_binary, replay_binary
from qcontract.experimental_replay_pool import ReplayPool, ReplayRequest, ReplayCancelled

def main():
    p = Circuit(2).h(0).cx(0, 1).snapshot()
    claim = transition('bell', before='IZ', after='XX')
    bad = transition('negative', before='IZ', after='-XX')
    flow = bind(ContractIR(2, (claim,)), policy=SDKPolicy(portable=True))
    report = flow.verify(p)
    report.require(portable=True)
    assert flow.replay(p, report.evidence).established
    assert not flow.replay(p, report.evidence+b' ').established
    checks = 2
    requests = []
    for c, verdict in ((claim,'PASS'),(bad,'FAIL')):
        raw = produce(p,c); blob = produce_binary(p,c)
        assert replay(p,c,raw) == replay_binary(p,c,blob)
        assert replay_binary(p,c,blob).verdict == verdict
        checks += 2
        for pos in range(len(blob)):
            for bit in range(8):
                mutant = blob[:pos]+bytes([blob[pos]^(1<<bit)])+blob[pos+1:]
                assert replay_binary(p,c,mutant).status == 'invalid'
                checks += 1
        for mutant in (blob[:-1],blob+b'\x00',raw,b'x'*(MAX_BYTES+1)):
            assert replay_binary(p,c,mutant).status == 'invalid'; checks += 1
        assert replay_binary(p,c,blob,max_work=1).status == 'exhausted'; checks += 1
        assert replay_binary(p,transition('other',before=c.before,after=c.after),blob).status == 'invalid'; checks += 1
        requests.extend((ReplayRequest(p,c,raw),ReplayRequest(p,c,blob,'binary')))
    requests=tuple(requests)
    with ReplayPool() as pool:
        expected=pool.verify_many(requests); assert expected.route=='serial'; checks += 1
        for invalid in ((),requests*251):
            try: pool.verify_many(invalid)
            except ValueError: checks += 1
            else: raise AssertionError('cap')
    with ReplayPool(mode='process',max_workers=2) as pool:
        got=pool.verify_many(requests)
        assert got.results==expected.results and got.peak_pending<=4; checks+=1
        event=threading.Event(); event.set()
        try:pool.verify_many(requests,cancel=event)
        except ReplayCancelled:checks+=1
        else:raise AssertionError('cancel')
    try:pool.verify_many(requests)
    except RuntimeError:checks+=1
    else:raise AssertionError('closed pool')
    print(json.dumps({'python':sys.version,'distribution':importlib.metadata.version('qcontract-p02-core-local'),'checks':checks,'verdicts':[r.verdict for r in expected.results],'offline':True,'scope':'trusted typed inputs; not independent human security review'}))
if __name__=='__main__':main()
