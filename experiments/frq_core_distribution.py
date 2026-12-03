"""Read-only release core inventory, integrity and metadata gate."""
import argparse, ast, base64, csv, hashlib, io, json, pathlib, subprocess, zipfile
from email.parser import BytesParser
from pathlib import PurePosixPath
EXPECTED="qcontract-p02-core-local"
def audit(path):
 raw=path.read_bytes()
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  names=z.namelist()
  assert z.testzip() is None and len(names)==len(set(names))==len(set(n.casefold() for n in names))
  assert all(not PurePosixPath(n).is_absolute() and '\\' not in n and '..' not in PurePosixPath(n).parts and not n.endswith('/') for n in names)
  assert all(n.startswith(('qcontract/','qcontract_p02_core_local-0.1.0a0.dist-info/')) for n in names)
  assert all(n.endswith(('.py','.typed','/METADATA','/WHEEL','/entry_points.txt','/top_level.txt','/RECORD','/LICENSE')) for n in names)
  one=lambda suffix:next(n for n in names if n.endswith(suffix))
  record=one('/RECORD')
  rows=list(csv.reader(io.StringIO(z.read(record).decode())))
  assert len(rows)==len(names) and {r[0] for r in rows}==set(names)
  for n,h,size in rows:
   if n==record: assert h==size==''
   else:
    b=z.read(n);assert h=='sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).rstrip(b'=').decode() and int(size)==len(b)
  m=BytesParser().parsebytes(z.read(one('/METADATA')))
  assert m['Name']==EXPECTED and m['Version']=='0.1.0a0' and m['License-Expression']=='Apache-2.0'
  assert set(m['Requires-Python'].split(','))=={'>=3.12','<3.13'}
  dependencies=m.get_all('Requires-Dist',[])
  assert set(dependencies)=={'qiskit==2.6.2; extra == "interop"','qiskit-qasm3-import==0.6.0; extra == "interop"'}
  assert 'Root-Is-Purelib: true' in z.read(one('/WHEEL')).decode()
  assert 'Tag: py3-none-any' in z.read(one('/WHEEL')).decode()
  assert 'qcontract = qcontract.preview_cli:main' in z.read(one('/entry_points.txt')).decode()
  license_bytes=z.read(one('/LICENSE'));assert b'Apache License' in license_bytes and b'Version 2.0' in license_bytes
  # Compare the actual distributed bytes with immutable Git blobs, not
  # platform-specific checkout line endings. No network or credential use.
  prefix='packages/qcontract-core/src/'
  source_paths=subprocess.check_output(['git','ls-tree','-r','--name-only','HEAD','--',prefix+'qcontract/']).decode().splitlines()
  assert {n[len(prefix):] for n in source_paths}=={n for n in names if n.startswith('qcontract/')}
  for n in source_paths:
   assert z.read(n[len(prefix):])==subprocess.check_output(['git','show','HEAD:'+n]),n
  assert license_bytes==subprocess.check_output(['git','show','HEAD:packages/qcontract-core/LICENSE'])==subprocess.check_output(['git','show','HEAD:LICENSE'])
  source_commit=subprocess.check_output(['git','rev-parse','HEAD']).decode().strip()
  modules={n.split('/')[-1][:-3]:ast.parse(z.read(n)) for n in names if n.startswith('qcontract/') and n.endswith('.py')}
  edges=set();external={};sensitive=[];inventory=[]
  for name,t in modules.items():
   for node in ast.walk(t):
    if isinstance(node,ast.ImportFrom) and node.level:
     if node.module and node.module.split('.')[0] in modules: edges.add((name,node.module.split('.')[0]))
     elif not node.module:
      for a in node.names:
       if a.name in modules:edges.add((name,a.name))
    elif isinstance(node,(ast.Import,ast.ImportFrom)):
     for item in ([node.module] if isinstance(node,ast.ImportFrom) else [a.name for a in node.names]):
      if item:external.setdefault(item.split('.')[0],set()).add(name)
    elif isinstance(node,ast.Call):
     fn=ast.unparse(node.func)
     if fn in ('eval','exec','compile','pickle.loads','subprocess.run','subprocess.Popen','os.system','__import__','ctypes.CDLL','importlib.import_module'):sensitive.append({'module':name,'line':node.lineno,'call':fn})
  for n in sorted(names):
   b=z.read(n);inventory.append({'path':n,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)})
  return {'schema':'qcontract.frq-core-distribution/v1','wheel':path.name,'sha256':hashlib.sha256(raw).hexdigest(),'files':len(names),'source_commit':source_commit,'source_files_matched':len(source_paths),'license_matches_repository':True,'record_rows':len(rows),'modules':len(modules),'edges':sorted(edges),'imports':{k:sorted(v) for k,v in sorted(external.items())},'sensitive_calls':sensitive,'license_sha256':hashlib.sha256(license_bytes).hexdigest(),'mandatory_dependencies':[],'optional_dependencies':dependencies,'inventory':inventory,'scope':'Read-only exact wheel inventory and metadata; not a target-linked native SBOM, legal clearance or signed provenance.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('wheel',type=pathlib.Path);a=p.parse_args()
 print(json.dumps(audit(a.wheel),indent=2))
