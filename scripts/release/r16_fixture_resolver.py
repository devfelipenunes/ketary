"""Offline synthetic resolver control; no QContract wheels or registry access."""
import base64
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

PREFIX = 'qc-r16-fixture-'
VERSION = '0.1.0a1'


def wheel(folder, suffix, version, dependencies=(), extras=(), python='>=3.12,<3.13'):
    name = PREFIX + suffix
    normalized = name.replace('-', '_')
    dist = f'{normalized}-{version}.dist-info'
    metadata = ['Metadata-Version: 2.4', f'Name: {name}', f'Version: {version}', f'Requires-Python: {python}']
    metadata += [f'Provides-Extra: {extra}' for extra in extras]
    metadata += [f'Requires-Dist: {dep}' for dep in dependencies]
    files = {f'{dist}/METADATA': ('\n'.join(metadata)+'\n\n').encode(),
             f'{dist}/WHEEL': b'Wheel-Version: 1.0\nGenerator: fixture\nRoot-Is-Purelib: true\nTag: py3-none-any\n'}
    rows = [(p, 'sha256='+base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip('='), len(data)) for p,data in files.items()]
    rows.append((f'{dist}/RECORD', '', ''))
    buffer = io.StringIO(); csv.writer(buffer).writerows(rows)
    files[f'{dist}/RECORD'] = buffer.getvalue().encode()
    with ZipFile(folder / f'{normalized}-{version}-py3-none-any.whl', 'w') as archive:
        for path, data in files.items():
            archive.writestr(path, data)


def main(output):
    results = []
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        def run(label, profile, expected, omit=(), engine_version=VERSION, target='3.12'):
            folder = root / label; folder.mkdir()
            req = lambda suffix: PREFIX+suffix
            pin = lambda suffix: req(suffix)+'=='+VERSION
            specs = [('core', VERSION, [pin('runtime')+'; extra == "native"',req('interop')+'==2.6.2; extra == "interop"'], ['native','interop']),
                     ('runtime', VERSION, [pin('engine'),req('numeric')+'>=1.26,<3'], []),
                     ('engine', engine_version, [], []), ('numeric','2.0.0',[],[]),
                     ('interop','2.6.2',[req('parser')+'==0.6.0'],[]), ('parser','0.6.0',[],[])]
            for suffix, version, deps, extras in specs:
                if suffix not in omit:
                    wheel(folder,suffix,version,deps,extras)
            report = folder/'report.json'
            core = req('core')+profile+'=='+VERSION
            cmd = [sys.executable,'-m','pip','--isolated','--disable-pip-version-check','install','--no-index','--find-links',str(folder),'--only-binary=:all:','--ignore-installed','--dry-run','--python-version',target,'--report',str(report),core]
            process = subprocess.run(cmd,capture_output=True,text=True,timeout=60)
            if expected is None:
                if process.returncode == 0:
                    raise RuntimeError(f'{label}: defective resolution accepted')
                if 'ERROR:' not in process.stderr:
                    raise RuntimeError(f'{label}: unexpected failure: {process.stderr}')
                results.append({'case':label,'status':'rejected','exit':process.returncode,'diagnostic':process.stderr.replace(str(folder),'<wheelhouse>')[-1200:]})
            else:
                if process.returncode:
                    raise RuntimeError(f'{label}: {process.stderr}')
                items=json.loads(report.read_text())['install']
                actual={i['metadata']['name']:i['metadata']['version'] for i in items}
                wanted={req(suffix):version for suffix,version,_,_ in specs if suffix in expected}
                if actual != wanted:
                    raise RuntimeError(f'{label}: {actual} != {wanted}')
                results.append({'case':label,'status':'resolved','distributions':actual})
        core={'core'}; native=core|{'runtime','engine','numeric'}; interop=core|{'interop','parser'}
        run('core','',core); run('native','[native]',native); run('interop','[interop]',interop); run('combined','[native,interop]',native|interop)
        run('core_no_engine','',core,omit=('engine',)); run('native_missing_engine','[native]',None,omit=('engine',)); run('native_wrong_engine','[native]',None,engine_version='0.1.0a2'); run('interop_missing_parser','[interop]',None,omit=('parser',)); run('missing_core','',None,omit=('core',)); run('unsupported_python','',None,target='3.13')
    report={'schema':'qcontract.r16.synthetic-resolver/v1','scope':'synthetic metadata-only wheels; pip dry-run, not actual SDK installation','host_python':sys.version.split()[0],'target_python':'3.12 except negative control','pip':subprocess.check_output([sys.executable,'-m','pip','--version'],text=True).split()[1],'cases':results}
    Path(output).write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'resolved':sum(r['status']=='resolved' for r in results),'rejected':sum(r['status']=='rejected' for r in results)}))


if __name__=='__main__':
    main(sys.argv[1])
