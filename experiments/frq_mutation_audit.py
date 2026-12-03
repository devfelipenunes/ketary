"""Targeted mutation probes; never modify installed wheel or production source."""
import json, os, pathlib, shutil, subprocess, sys, tempfile
MUTANTS=[
 ('all-required','sdk_session.py','all(r.verdict=="PASS" for r in self.rows)','any(r.verdict=="PASS" for r in self.rows)'),
 ('execution-gate','sdk_session.py','.require(portable=portable)',''),
 ('failed-replay','sdk_workflow.py','all(v=="PASS" for v in self.verdicts)','any(v=="PASS" for v in self.verdicts)'),
 ('program-identity','compact_evidence.py','if canonical({k:obj[k] for k in ident})!=canonical(ident):return invalid','if False:return invalid'),
 ('replay-budget','compact_evidence.py','if _work(program,plan)>max_work:return CompactCheck("exhausted")','if False:return CompactCheck("exhausted")'),
 ('replay-verdict','compact_evidence.py','if row["verdict"]!=verdict:return invalid','if False:return invalid'),
 ('reference-identity','sdk_admission.py','if snapshot[key].digest!=key:raise ValueError("reference identity")','if False:raise ValueError("reference identity")'),
 ('pauli-sign','wide_clifford.py','s^=int(xa)','s^=0'),
 ('strict-phase','residual_equivalence.py','if strict:return ResidualDecision("UNSUPPORTED","strict-phase",scan)','if False:return ResidualDecision("UNSUPPORTED","strict-phase",scan)'),
 ('structured-nonpauli','structured_t.py','if current[0]&(1<<w) and k%2:return StructuredDecision("FAIL",required,"non-Pauli image")','if False:return StructuredDecision("FAIL",required,"non-Pauli image")'),
 ("duplicate-json","models.py","if key in out:","if False:"),
 ("aliased-wires","models.py","if len(set(self.wires)) != len(self.wires):","if False:"),
 ("wire-width","models.py","if type(wire) is not int or not 0 <= wire < width:","if False:"),
 ("dense-budget","execution_policy.py","if size>policy.max_support or cost>policy.max_work:","if False:"),
 ("sparse-work","sparse_backend.py","if cost>max_work-work:","if False:"),
 ("sparse-support","sparse_backend.py","if 2*len(pairs)>max_support:","if False:"),
 ("checkpoint-content","compact_evidence.py","if canonical(row[\"points\"][index])!=canonical([j,current.x,current.z,current.sign]):return invalid","if False:return invalid"),
 ("specialized-recompute","specialized_evidence.py","or (route,v,work)!=(row[\"route\"],row[\"verdict\"],row[\"work\"])",""),
 ("specialized-budget","specialized_evidence.py","if declared>max_work:return SpecializedCheck(\"exhausted\")","if False:return SpecializedCheck(\"exhausted\")"),
 ("worker-identity","isolated_verify.py","or any(obj.get(k)!=v for k,v in identity.items())",""),
]
def probe(name):
 from qcontract import Circuit, ContractIR, ExecutionPolicy, transition
 from qcontract.models import Operation, canonical
 from qcontract.sdk_workflow import bind, SDKPolicy
 from qcontract.domains import NamedDomain, Equivalent, Reference
 from qcontract.sdk_admission import admit_references
 from qcontract.wide_clifford import step
 from qcontract.residual_equivalence import residual_equivalence
 from qcontract.structured_t import structured_transition
 p=Circuit(2).h(0).cx(0,1).snapshot(); w=bind(ContractIR.states(2,xx='XX',zz='ZZ'))
 bad=p.then(Circuit(2).z(0).snapshot()); raw=w.verify(p).evidence
 assert w.replay(p,raw).established
 if name=='all-required': assert not w.verify(bad).accepted
 elif name=='execution-gate':
  try: w.run(bad,execution_policy=ExecutionPolicy())
  except ValueError: return
  assert False,'refuted execution accepted'
 elif name=='failed-replay': assert not w.replay(bad,w.verify(bad).evidence).established
 elif name=='program-identity': assert w.replay(p.then(Circuit(2).z(0).z(0).snapshot()),raw).status=='invalid'
 elif name=='replay-budget': assert bind(w.intent,policy=SDKPolicy(max_work=1)).replay(p,raw).status=='exhausted'
 elif name=='replay-verdict':
  obj=json.loads(raw);obj['rows'][0]['verdict']='FAIL';assert w.replay(p,canonical(obj)).status=='invalid'
 elif name=='reference-identity':
  ref=Circuit(2).s(0).snapshot(); plan=ContractIR(2,(NamedDomain('eq',Equivalent(Reference(2,ref.digest))),))
  try: admit_references(p,plan,{ref.digest:p})
  except ValueError: return
  assert False,'wrong reference admitted'
 elif name=='pauli-sign': assert step((1,0,0),Operation('z',(0,)))==(1,0,1)
 elif name=='strict-phase': assert residual_equivalence(p,p,strict=True).status=='UNSUPPORTED'
 elif name=='structured-nonpauli':
  q=Circuit(1).t(0).snapshot(); assert structured_transition(q,transition('x',before='X',after='X')).status=='FAIL'
 elif name=='duplicate-json':
  from qcontract.models import unique_object
  try: json.loads('{"a":1,"a":2}',object_pairs_hook=unique_object)
  except ValueError: return
  assert False,'duplicate key accepted'
 elif name=='aliased-wires':
  try: Operation('cx',(0,0))
  except ValueError: return
  assert False,'aliased wires accepted'
 elif name=='wire-width':
  from qcontract.models import ProgramIR
  try: ProgramIR(1,(Operation('x',(1,)),))
  except ValueError: return
  assert False,'out-of-width wire accepted'
 elif name in ('dense-budget','sparse-work','sparse-support'):
  from qcontract.execution_policy import execute
  from qcontract.sparse_backend import ResourceLimit
  pol={'dense-budget':ExecutionPolicy(backend='dense',max_support=1),'sparse-work':ExecutionPolicy(backend='sparse',max_work=1),'sparse-support':ExecutionPolicy(backend='sparse',max_support=1)}[name]
  try: execute(p,pol)
  except ResourceLimit: return
  assert False,'resource limit bypassed'
 elif name=='checkpoint-content':
  from qcontract.models import ProgramIR
  q=ProgramIR(2,(Operation('h',(0,)),)*256)
  b=bind(ContractIR.states(2,z='IZ'),policy=SDKPolicy(interval=256))
  obj=json.loads(b.verify(q).evidence);obj['rows'][0]['points'][0][-1]^=1
  assert b.replay(q,canonical(obj)).status=='invalid'
 elif name in ('specialized-recompute','specialized-budget'):
  q=Circuit(1).t(0).t(0).snapshot()
  b=bind(ContractIR.transitions(1,z=('Z','Z')))
  proof=b.verify(q).evidence
  assert b.replay(q,proof).established
  if name=='specialized-recompute':
   obj=json.loads(proof);obj['rows'][0]['verdict']='FAIL'
   assert b.replay(q,canonical(obj)).status=='invalid'
  else:
   assert bind(b.intent,policy=SDKPolicy(max_work=1)).replay(q,proof).status=='exhausted'
 elif name=='worker-identity':
  from qcontract.isolated_verify import verify_isolated
  from unittest.mock import patch
  from subprocess import CompletedProcess
  obj={'status':'completed','program':'0'*64,'contract':w.intent.digest,'rows':[{'name':c.name,'status':'PASS','route':'wide-clifford','work':2} for c in w.intent.claims]}
  with patch('qcontract.isolated_verify.subprocess.run',return_value=CompletedProcess([],0,canonical(obj),b'')):
   assert verify_isolated(p,w.intent)['status']=='worker-error'
 else: raise RuntimeError(name)
def main():
 import qcontract
 source=pathlib.Path(qcontract.__file__).parent
 rows=[]
 with tempfile.TemporaryDirectory() as tmp:
  root=pathlib.Path(tmp); dest=root/'qcontract'; shutil.copytree(source,dest,ignore=shutil.ignore_patterns('__pycache__'))
  env=dict(os.environ,PYTHONPATH=str(root),PYTHONDONTWRITEBYTECODE='1')
  def run(name): return subprocess.run([sys.executable,str(pathlib.Path(__file__).resolve()),'--probe',name],env=env,capture_output=True,text=True,timeout=30)
  for name,file,old,new in MUTANTS:
   result=run(name);assert result.returncode==0,(name,'baseline failed',result.stderr)
   path=dest/file; original=path.read_text(encoding='utf-8'); assert original.count(old)==1 or name=='strict-phase' or name=='program-identity',(name,'mutation location missing or ambiguous')
   path.write_text(original.replace(old,new,1),encoding='utf-8')
   try: result=run(name)
   finally: path.write_text(original,encoding='utf-8')
   status='survived' if result.returncode==0 else ('killed' if 'AssertionError' in result.stderr else 'error')
   rows.append({'id':name,'module':file,'status':status,'stderr':result.stderr[-1500:]})
 result={'python':sys.version,'rows':rows,'killed':sum(r['status']=='killed' for r in rows),'total':len(rows)}
 pathlib.Path('frq-mutation-results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert all(r['status']=='killed' for r in rows)
if __name__=='__main__':
 if len(sys.argv)==3 and sys.argv[1]=='--probe': probe(sys.argv[2])
 else: main()
