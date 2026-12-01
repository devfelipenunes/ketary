"""Read-only verification of frozen local install reports, not a release gate."""
import copy
import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZipFile

COMMIT = '3c89fb1299fbbf49541a12b6eaed21caf08b8cc3'
ZIP_HASHES = {
    'linux': 'ceb0aa0749b63730436b3cd475caecc26a5dace113eb39e3f7b542f11217c174',
    'win32': 'f29dbdc4caf1dff9ef8bab50bae9dec1b32ea58da90242c15d54b85d440a59db',
    'darwin': '0bcccc3f64974c329b514acf01110b85b3f74288f18f43260c118a61aa140ea0',
}
CORE = {'pip':'25.0.1','qcontract-p02-core-local':'0.1.0a0'}
NATIVE = {'numpy':'2.5.5','qcontract-p02-native-local':'0.1.0a3','qcontract-native-alpha-local':'0.1.0'}
THIRD = {'antlr4-python3-runtime':'4.13.2','dill':'0.4.1','numpy':'2.5.5','openqasm3':'1.0.2','qiskit':'2.6.2','qiskit-qasm3-import':'0.6.0','rustworkx':'0.18.1','scipy':'1.18.1','stevedore':'5.10.0','typing-extensions':'4.16.0'}
EXPECTED = {'core':CORE,'native':CORE|NATIVE,'interop':CORE|THIRD,'combined':CORE|NATIVE|THIRD}

def require(ok, msg):
    if not ok: raise ValueError(msg)

def name(s): return s.lower().replace('_','-')

def audit(reports):
    require(len(reports)==3 and {r['platform'] for r in reports}==set(ZIP_HASHES),'platform coverage')
    result={}
    for r in reports:
        require(r['schema']=='qcontract.r17.local-install/v1' and r['commit']==COMMIT and r['python'].startswith('3.12.'),'report identity')
        require(r['negative']=={'missing_engine':'rejected'} and r['recovery']=='fresh core inventory identical','negative/recovery')
        require(len(r['profiles'])==4 and {p['profile'] for p in r['profiles']}==set(EXPECTED),'profile coverage')
        staged=r['staged_dependencies']; entries={}
        for w in staged:
            a=w['file'].split('-');require(len(a)>=5 and w['file'].endswith('.whl'),'wheel filename')
            require(len(w['sha256'])==64 and all(c in '0123456789abcdef' for c in w['sha256']),'wheel digest syntax')
            entries[name(a[0])]=a[1]
        require(len(staged)==len(entries)==10 and entries==THIRD,'staged dependency closure')
        counts={}; gaps=[]
        for p in r['profiles']:
            label=p['profile']; cs=p['components']; actual={name(c['name']):c['version'] for c in cs}
            require(len(cs)==len(actual) and actual==EXPECTED[label],'installed closure: '+label)
            require(p['smoke']=={'contract':'PASS','native':label in ('native','combined'),'interop':label in ('interop','combined')},'smoke: '+label)
            counts[label]=len(actual)
            if label=='combined':
                gaps=sorted(name(c['name']) for c in cs if not c['observed_license_files'])
                licenses=sum(len(c['observed_license_files']) for c in cs)
        result[r['platform']]={'profiles':counts,'license_files_observed':licenses,'license_file_gaps':gaps}
    return result

def load(path):
    raw=path.read_bytes(); digest=hashlib.sha256(raw).hexdigest()
    with ZipFile(path) as z:
        require(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'zip CRC/duplicates')
        r=json.loads(z.read('local-install.json'))
    require(digest==ZIP_HASHES.get(r['platform']),'archive digest')
    return r

def main():
    reports=[load(Path(s)) for s in sys.argv[1:]]
    result=audit(reports)
    def change(fn):
        r=copy.deepcopy(reports);fn(r);return r
    mutants=[('wrong_commit',lambda r:r[0].update(commit='0'*40)),('duplicate_platform',lambda r:r[1].update(platform=r[0]['platform'])),('missing_profile',lambda r:r[0]['profiles'].pop()),('wrong_version',lambda r:r[0]['profiles'][0]['components'][0].update(version='0')),('missing_dependency',lambda r:r[0]['staged_dependencies'].pop()),('failed_smoke',lambda r:r[0]['profiles'][0]['smoke'].update(contract='FAIL')),('failed_recovery',lambda r:r[0].update(recovery='failed')),('accepted_missing_engine',lambda r:r[0]['negative'].update(missing_engine='accepted'))]
    rejected=[]
    for label,fn in mutants:
        try:audit(change(fn))
        except ValueError:rejected.append(label)
        else:raise RuntimeError('accepted mutant: '+label)
    print(json.dumps({'scope':'frozen #689 reports only; no new execution, legal clearance or complete SBOM','platforms':result,'profiles':12,'negative_controls':rejected},indent=2))
if __name__=='__main__':main()
