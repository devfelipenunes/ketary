"""Independent boundary qualification for experimental binary codec.
Mutations are single-bit changes to canonical valid bytes, plus typed JSON
controls. No assertion that exhausted means valid, and no public codec.
"""
import json,pathlib,random,sys,hashlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from direct_binary import MAGIC,HEADER,pack,replay_direct,case
from direct_producer import produce_direct
from qcontract.models import Observable,Operation,ProgramIR,canonical
from qcontract.contracts import Claim
from qcontract.portable_clifford import produce,replay,MAX_BYTES,MAX_TRACE
from qcontract.wide_clifford import image

def mutate(data,pos,bit):
    return data[:pos]+bytes([data[pos]^(1<<bit)])+data[pos+1:]

def main():
    rng=random.Random(8142026);counts={"valid":0,"bit_mutations":0,"structured":0,"budget":0,"random_bytes":0,"producer":0};cells=[]
    for n,d in ((1,0),(1,1),(2,8),(7,31),(8,32),(9,33),(63,64),(64,65),(65,66),(129,97),(256,128),(1023,129),(1024,129)):
        for fail in (False,True):
            if n==1:
                p=ProgramIR(n,tuple(Operation("h",(0,)) for _ in range(d)))
                a=Observable(n,1,1,int(fail));b=image(p,a).image
                c=Claim('a"b\\c',"transition",a,Observable(n,b.x,b.z,b.sign^int(fail)));raw=produce(p,c)
            else:p,c,raw=case(n,d,rng.randrange(2**31),fail)
            blob=produce_direct(p,c);assert blob==pack(p,c,raw)
            expected=replay(p,c,raw);assert replay_direct(p,c,blob)==expected and expected.status=="valid"
            counts["valid"]+=1
            ml,count=HEADER.unpack_from(blob,len(MAGIC));start=len(MAGIC)+HEADER.size;offset=start+ml;size=(n+7)//8;stride=2*size+1
            obj=json.loads(raw);wrong=dict(obj);wrong["verdict"]="FAIL" if obj["verdict"]=="PASS" else "PASS"
            wrongraw=canonical(wrong);wrongblob=pack(p,c,wrongraw)
            assert replay_direct(p,c,wrongblob)==replay(p,c,wrongraw)
            counts["structured"]+=1
            for bad in (blob[:1],blob[:-1],blob+b"\x00",b"BAD!"+blob[4:],blob[:5]+b"\xff"*8+blob[13:]):
                assert replay_direct(p,c,bad).status=="invalid";counts["structured"]+=1
            # JSON equality is type-sensitive; bool/int alias must not enter bridge.
            if n==1:
                wrong=dict(obj);wrong["width"]=True
                try:pack(p,c,canonical(wrong))
                except ValueError:counts["structured"]+=1
                else:raise AssertionError("boolean width accepted")
            other=Claim("other","transition",c.after,c.before)
            assert replay_direct(p,other,blob).status=="invalid";counts["structured"]+=1
            if d>1:
                assert replay_direct(p,c,blob,max_work=d-1)==replay(p,c,raw,max_work=d-1)
                assert produce_direct(p,c,max_work=d-1) is None;counts["budget"]+=2
                # Exhausted is not valid, even when a trace mutation is not inspected.
                bad=mutate(blob,len(blob)-1,0)
                assert replay_direct(p,c,bad,max_work=d-1).status=="exhausted";counts["budget"]+=1
            for _ in range(128):
                pos=rng.randrange(len(blob));bad=mutate(blob,pos,rng.randrange(8))
                assert replay_direct(p,c,bad).status=="invalid",(n,d,pos)
                counts["bit_mutations"]+=1
            if d:
                for row in (0,d//2,d-1):
                    for column in (0,size,2*size):
                        i=offset+row*stride+column
                        bad=mutate(blob,i,0)
                        changed=json.loads(raw)
                        changed["trace"][row][(0 if column==0 else 1 if column==size else 2)]^=1
                        assert replay_direct(p,c,bad)==replay(p,c,canonical(changed))
                        counts["structured"]+=1
            cells.append({"width":n,"gates":d,"verdict":expected.verdict,"bytes":len(blob)})
    p,c,raw=case(8,10,814,False);blob=produce_direct(p,c)
    for _ in range(1024):
        bad=rng.randbytes(rng.randrange(0,1024))
        assert replay_direct(p,c,bad).status=="invalid";counts["random_bytes"]+=1
    assert replay_direct(p,c,b"x"*(MAX_BYTES+1)).status=="invalid";counts["structured"]+=1
    for q in (ProgramIR(8,(Operation("t",(0,)),)),ProgramIR(8,(Operation("h",(0,)),)*(MAX_TRACE+1))):
        assert produce_direct(q,c) is None
        assert replay_direct(q,c,blob).status=="unavailable";counts["producer"]+=2
    for budget in (0,True,2_000_001):
        for f in (lambda:produce_direct(p,c,max_work=budget),lambda:replay_direct(p,c,blob,max_work=budget)):
            try:f()
            except ValueError:counts["budget"]+=1
            else:raise AssertionError("invalid budget")
    pathlib.Path(sys.argv[1]).write_text(json.dumps({"scope":"seeded mutation testing only; not a formal codec equivalence proof; same installed wheel; no public integration","seed":8142026,"counts":counts,"cells":cells,"total":sum(counts.values())},indent=2)+"\n",encoding="utf-8")
    print(counts)
if __name__=="__main__":main()
