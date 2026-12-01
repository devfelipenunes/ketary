"""Independent exact audit of frozen R11 monomial and repetition-code fixtures."""
import hashlib,json,sys,zipfile
from pathlib import Path
DIGEST='5532a894ee66e7987d97425ab27f085c2841a245d9c629d71f9789b06c87ef25'
COMMIT='3c89fb1299fbbf49541a12b6eaed21caf08b8cc3'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def monomial(p,i):
    phase=0
    for op in p['operations']:
        g=op['gate'];w=op['wires']
        if g=='cx':
            if (i>>w[0])&1:i^=1<<w[1]
        elif g=='x':i^=1<<w[0]
        elif g in ('t','tdg'):phase+=(1 if g=='t' else -1)*((i>>w[0])&1)
        else:raise ValueError('outside monomial subset: '+g)
    return i,phase%8
def pauli(o,i):
    # i^(x.z) X^x Z^z, with sign encoded as a bit.
    return i^o['x'],(2*(o['x']&o['z']).bit_count()+4*((o['z']&i).bit_count()+o['sign']))%8
def exact(p,c,ref):
    n=p['width'];need(c['width']==n and n<=8,'width');states=range(1<<n);out=[];checks=0
    for claim in c['claims']:
        d=claim['domain']
        if d=='transition':
            ok=True
            for i in states:
                j,a=monomial(p,i);l,b=pauli(claim['after'],j)
                k,e=pauli(claim['before'],i);m,f=monomial(p,k)
                ok &= (l,(a+b)%8)==(m,(e+f)%8);checks+=1
        elif d in ('clean-input','relative-action'):
            spec=claim['specification'];mask=sum(1<<x for x in spec['ancillas']);ok=True;differences=set()
            for i in states:
                if i&mask:continue
                j,a=monomial(p,i);checks+=1
                if d=='clean-input':ok &= not(j&mask)
                else:
                    k,b=monomial(ref,i);ok &= j==k;differences.add((a-b)%8)
            if d=='relative-action':ok &= len(differences)==1
        elif d=='correctable':
            need(not p['operations'],'only identity-channel code fixtures');spec=claim['specification'];st=spec['stabilizers'];es=spec['errors'];need(all(o['x']==0 for o in st),'diagonal stabilizers only')
            code=[i for i in states if all(pauli(o,i)==(i,0) for o in st)];need(len(code)==2,'two-dimensional code');ok=True
            # KL: <i| E_a^dag E_b |j> scalar times identity for every pair.
            for a in es:
                for b in es:
                    entries=[]
                    for i in code:
                        for j in code:
                            x,u=pauli(a,i);y,v=pauli(b,j);entries.append((v-u)%8 if x==y else None);checks+=1
                    ok &= entries[1] is None and entries[2] is None and entries[0]==entries[3]
        else:raise ValueError('unsupported claim '+d)
        out.append('PASS' if ok else 'FAIL')
    return out,checks

def main(path):
    need(hashlib.sha256(path.read_bytes()).hexdigest()==DIGEST,'archive digest')
    with zipfile.ZipFile(path) as z:
        need(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'archive integrity')
        summary=json.loads(z.read('reference-projects/summary.json'));need(summary['candidate']==COMMIT,'commit')
        rows=[]
        for r in summary['rows']:
            base='reference-projects/'+r['case']+'/'
            p=z.read(base+'program.json');c=z.read(base+'contract.json')
            need(hashlib.sha256(p).hexdigest()==r['program'] and hashlib.sha256(c).hexdigest()==r['contract'],'binding')
            p,c=json.loads(p),json.loads(c);ref=None
            if base+'reference.json' in z.namelist():
                raw=z.read(base+'reference.json');ref=json.loads(raw);need(hashlib.sha256(raw).hexdigest()==c['claims'][1]['specification']['reference']['program_digest'],'reference binding')
            result,checks=exact(p,c,ref);need(result==r['expected']==r['verdicts'],r['case'])
            rows.append({'case':r['case'],'project':r['project'],'verdicts':result,'checks':checks})
    need(len(rows)==25 and len({r['case'] for r in rows})==25 and sum(len(r['verdicts']) for r in rows)==61,'corpus count')
    return {'scope':'R11 frozen monomial/identity-code fixtures only; independent exact calculation, not general proof or certificate replay','cases':25,'verdicts':61,'pass':sum(r['verdicts'].count('PASS') for r in rows),'fail':sum(r['verdicts'].count('FAIL') for r in rows),'checks':sum(r['checks'] for r in rows),'rows':rows}
if __name__=='__main__':print(json.dumps(main(Path(sys.argv[1])),indent=2))
