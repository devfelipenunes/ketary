"""Author-run boundary probes, not an independent or formal Python audit."""
import hashlib,json,sys
from pathlib import Path
from qcontract_v0_preview import Circuit, Observable, transition
from qcontract_v0_preview.models import canonical
from qcontract_v0_preview.portable_clifford import produce,replay

def main():
    wheel=Path(sys.argv[1])
    assert hashlib.sha256(wheel.read_bytes()).hexdigest()=='fa61c323c3edf76599324abb2fb8226c601ac120d10c3145492f8c53ddf30dbe'
    p=Circuit(1).h(0).z(0).snapshot()
    a=Observable.from_label('Z'); b=Observable.from_label('X')
    yes=transition('same',before=b,after=a); no=transition('same',before=Observable.from_label('-X'),after=a)
    raw=produce(p,yes); neg=produce(p,no)
    assert raw is not None and neg is not None
    cases={}
    def check(label,program,claim,blob,want,verdict=None,**kw):
        rr=replay(program,claim,blob,**kw)
        assert (rr.status,rr.verdict)==(want,verdict),(label,rr)
        cases[label]={'status':rr.status,'verdict':rr.verdict}
    check('valid_positive',p,yes,raw,'valid','PASS')
    check('valid_negative',p,no,neg,'valid','FAIL')
    check('different_claim',p,no,raw,'invalid')
    check('budget_exhaustion',p,yes,raw,'exhausted',max_work=1)
    check('noncanonical',p,yes,raw+b'\n','invalid')
    d=json.loads(raw);d['verdict']='FAIL';check('wrong_verdict',p,yes,canonical(d),'invalid')
    d=json.loads(raw);d['width']=True;check('boolean_width',p,yes,canonical(d),'invalid')
    d=json.loads(raw);d['trace'][0][0]=2;check('overflow_mask',p,yes,canonical(d),'invalid')
    check('duplicate_key',p,yes,b'{"width":1,'+raw[1:],'invalid')
    p2=Circuit(1).t(0).snapshot();check('unsupported_gate',p2,yes,raw,'unavailable')
    print(json.dumps(dict(status='passed',python=sys.version,cases=cases,
        scope='Boundary probes, not source-level refinement or independent audit'),indent=2))
if __name__=='__main__':main()
