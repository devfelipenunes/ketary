"""E03: install exact stripped binary + stdlib launcher into isolated directory."""
import hashlib,json,os,pathlib,shutil,subprocess,sys,tempfile
from qcontract.models import Observable,Operation,ProgramIR,canonical
from qcontract.contracts import Claim
from qcontract.portable_clifford import produce

def main():
    source=pathlib.Path(sys.argv[1]).resolve(strict=True)
    launcher=pathlib.Path(__file__).with_name("verify.py")
    p=ProgramIR(1,(Operation("h",(0,)),))
    a=Observable(1,1,0,0);b=Observable(1,0,1,0)
    c=Claim("installed","transition",a,b);raw=produce(p,c)
    with tempfile.TemporaryDirectory() as d:
        root=pathlib.Path(d);dest=root/"bin";dest.mkdir()
        binary=dest/"qcontract-verify";shutil.copy2(source,binary)
        script=root/"lib"/"consolidation";script.mkdir(parents=True)
        shutil.copy2(launcher,script/"verify.py")
        inputs=[]
        for name,content in (("program.json",p.to_json()),("claim.json",canonical(c.to_data())),("certificate.json",raw)):
            path=root/name;path.write_bytes(content);inputs.append(str(path))
        env={"PATH":"/usr/bin:/bin","QCONTRACT_LEAN_BINARY":str(binary),"QCONTRACT_LEAN_FRAMED":"1","HOME":d}
        result=subprocess.run([sys.executable,"-I",str(script/"verify.py"),*inputs],cwd=root,env=env,capture_output=True,timeout=30,check=True)
        assert result.stdout.strip()==b"valid:PASS",result
        pathlib.Path(inputs[-1]).write_bytes(raw+b" ")
        bad=subprocess.run([sys.executable,"-I",str(script/"verify.py"),*inputs],cwd=root,env=env,capture_output=True,timeout=30,check=True)
        assert bad.stdout.strip()==b"invalid",bad
        assert hashlib.sha256(binary.read_bytes()).hexdigest()==hashlib.sha256(source.read_bytes()).hexdigest()
    result={"scope":"Isolated Linux directory, stdlib launcher -I, PATH without Lean; SDK used only in fixture producer, not consumer.","checks":2,"bytes":source.stat().st_size,"sha256":hashlib.sha256(source.read_bytes()).hexdigest()}
    pathlib.Path("installation-results.json").write_text(json.dumps(result,indent=2)+"\n")
    print(result)
if __name__=="__main__":main()
