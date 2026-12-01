"""Install frozen local wheels in isolated environments; not a public release."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import venv

COMMIT = "3c89fb1299fbbf49541a12b6eaed21caf08b8cc3"
HASHES = {"5282c120dfed3e33c8d55c6f9f0bfada60c2d7892f59ce0888926f8bf9400dff",
          "443588561a9354fb445de71781a10957f75cbb839f968db1f783f7d35c08fa84",
          "7768408b76bcc74ccff3ed8012b428ee9ea87a20e249a60a97488fd8e98f143c"}
CORE = "qcontract-p02-core-local"
RUNTIME = "qcontract-p02-native-local"
ENGINE = "qcontract-native-alpha-local"
VERSIONS = {CORE:"0.1.0a0", RUNTIME:"0.1.0a3", ENGINE:"0.1.0"}
PROFILES = {"core": (False,False), "native": (True,False),
            "interop": (False,True), "combined": (True,True)}

INVENTORY = """import hashlib,importlib.metadata as m,json,sys
from pathlib import Path
rows=[]
for d in m.distributions():
    files=[]
    for f in d.files or []:
        if 'licenses' in f.parts or Path(str(f)).name.upper().startswith(('LICENSE','COPYING','NOTICE')):
            p=Path(d.locate_file(f))
            if p.is_file():
                files.append({'path':str(f),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    rows.append({'name':d.metadata['Name'],'version':d.version,
                 'requires':sorted(d.requires or []),'license_expression':d.metadata.get('License-Expression'),
                 'license':d.metadata.get('License'),'license_files':sorted(d.metadata.get_all('License-File') or []),
                 'observed_license_files':sorted(files,key=lambda r:r['path'])})
print(json.dumps(sorted(rows,key=lambda r:r['name'].lower())))"""

SMOKE = """from pathlib import Path
import importlib.util,sys,json
import qcontract as q
assert Path(q.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
c=q.Circuit(1);c.h(0);p=c.snapshot()
plan=q.ContractIR(1,(q.state_eigen('plus',observable=q.Observable.from_label('X')),))
assert [r.status for r in q.verify(p,plan)]==['PASS']
a=q.compile_checked(p,plan);q.run_checked(a,plan)
native,interop=map(int,sys.argv[1:3])
for name,want in [('qcontract_native_alpha',native),('_qcontract_native_api',native),('qiskit',interop),('numpy',native or interop)]:
    assert bool(importlib.util.find_spec(name))==bool(want),(name,want)
if native:
    import qcontract_native_alpha,_qcontract_native_api
    assert [r.status for r in q.verify(p,plan,engine='native')]==['PASS']
if interop:
    import qiskit,qiskit_qasm3_import
print(json.dumps({'contract':'PASS','native':bool(native),'interop':bool(interop)}))"""

def require(condition, message):
    if not condition: raise RuntimeError(message)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def call(args, cwd, expected=True):
    env={k:v for k,v in os.environ.items() if not k.startswith(('PIP_','PYTHON'))}
    env['PIP_CONFIG_FILE']=os.devnull
    p=subprocess.run([str(x) for x in args],cwd=cwd,env=env,capture_output=True,text=True,timeout=180)
    if expected:
        require(p.returncode==0,f"{args}: {p.stderr[-2500:]} {p.stdout[-1000:]}")
    else:
        require(p.returncode!=0 and 'ERROR:' in p.stderr,f"unexpected negative: {args}")
    return p

def main():
    bundle=Path(sys.argv[1]).resolve()
    constraints=Path(sys.argv[2]).resolve()
    output=Path(sys.argv[3]).resolve()
    require(sys.version_info[:2]==(3,12),"Python 3.12 required")
    manifest=json.loads((bundle/'manifest.json').read_text())
    require(manifest['commit']==COMMIT,"commit")
    require(len(manifest['wheels'])==3 and {r['sha256'] for r in manifest['wheels']}==HASHES,"manifest hashes")
    require(all(Path(r['file']).name==r['file'] and sha(bundle/r['file'])==r['sha256'] for r in manifest['wheels']),"wheel integrity")
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); deps=root/'dependencies';deps.mkdir()
        # Only third-party dependencies are staged from the configured package index.
        # No SDK names are sent to an index. All subsequent installs are offline.
        call([sys.executable,'-m','pip','--disable-pip-version-check','download','--only-binary=:all:',
              '-c',constraints,'-d',deps,'numpy>=1.26,<3','qiskit==2.6.2','qiskit-qasm3-import==0.6.0'],root)
        require(all(p.suffix=='.whl' for p in deps.iterdir()),"non-wheel dependency")
        staged=[{'file':p.name,'sha256':sha(p)} for p in sorted(deps.iterdir())]
        def setup(label):
            folder=root/label;folder.mkdir()
            venv.EnvBuilder(with_pip=True,clear=True).create(folder/'venv')
            py=folder/'venv'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
            return folder,py
        def pip(py,*args):
            return [py,'-m','pip','--isolated','--disable-pip-version-check',*args]
        def run(label,native,interop):
            folder,py=setup(label)
            targets=[CORE+('[interop]' if interop else '')+'=='+VERSIONS[CORE]]
            if native: targets.append(RUNTIME+'=='+VERSIONS[RUNTIME])
            call(pip(py,'install','--no-index','--only-binary=:all:','--find-links',bundle,'--find-links',deps,
                     '-c',constraints,*targets),folder)
            call(pip(py,'check'),folder)
            inv=json.loads(call([py,'-I','-c',INVENTORY],folder).stdout)
            names={r['name'].lower().replace('_','-'):r['version'] for r in inv}
            require({k:v for k,v in names.items() if k in VERSIONS}==
                    {k:v for k,v in VERSIONS.items() if k==CORE or native},'local component closure')
            smoke=json.loads(call([py,'-I','-c',SMOKE,str(int(native)),str(int(interop))],folder).stdout)
            cli=folder/'venv'/('Scripts/qcontract.exe' if os.name=='nt' else 'bin/qcontract')
            helptext=call([cli,'--help'],folder).stdout
            return {'profile':label,'components':inv,'smoke':smoke,'cli_help_first_line':helptext.splitlines()[0]}
        # Independent environments; limit concurrency to avoid shared runner pressure.
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(run,label,*flags) for label,flags in PROFILES.items()]
            rows=[f.result() for f in futures]
        # Missing engine negative uses only verified core/runtime wheels and staged third-party deps.
        folder,py=setup('missing-engine')
        incomplete=folder/'wheelhouse';incomplete.mkdir()
        for row in manifest['wheels']:
            if not row['file'].startswith('qcontract_native_alpha_local-'):
                (incomplete/row['file']).write_bytes((bundle/row['file']).read_bytes())
        negative=call(pip(py,'install','--no-index','--only-binary=:all:','--find-links',incomplete,
                          '--find-links',deps,RUNTIME+'=='+VERSIONS[RUNTIME]),folder,expected=False)
        require(ENGINE in negative.stderr.lower().replace('_','-'),'missing engine diagnostic')
        recovered=run('recovered-core',False,False)
        original=rows[0]
        if recovered['components']!=original['components']:
            output.write_text(json.dumps({'schema':'qcontract.r17.recovery-mismatch/v1','profiles':rows,'recovered':recovered},indent=2)+'\n')
            raise RuntimeError('fresh core recovery inventory mismatch; see local-install.json')
        report={'schema':'qcontract.r17.local-install/v1','commit':COMMIT,'platform':sys.platform,
                'python':sys.version.split()[0],'wheel_hashes':sorted(HASHES),'staged_dependencies':staged,
                'profiles':rows,'negative':{'missing_engine':'rejected'},'recovery':'fresh core inventory identical',
                'scope':'real frozen local wheels, Linux only in initial CI; staged third-party downloads, offline installs; inventory not complete SBOM or legal clearance; fresh environment recovery not in-place rollback'}
        output.write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps({'profiles':len(rows),'negative':1,'fresh_recovery':1}))

if __name__=='__main__': main()
