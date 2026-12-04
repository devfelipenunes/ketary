"""Fresh independent core installation from the exact same-head wheel."""
import hashlib,json,os,pathlib,subprocess,sys,tempfile
def main():
    root=pathlib.Path(sys.argv[1]).resolve()
    wheels=list((root/"preview-wheel").glob("qcontract_p02_core_local-*.whl"))
    assert len(wheels)==1,wheels
    wheel=wheels[0]
    digest=hashlib.sha256(wheel.read_bytes()).hexdigest()
    assert digest=="1295b9465324816e3130cc95ec43dbbc24b893eccad6a34cb8fbdfa157f15dcb",digest
    script=pathlib.Path(__file__).with_name("qualify_final_first_use.py").resolve()
    with tempfile.TemporaryDirectory() as tmp:
        t=pathlib.Path(tmp)
        subprocess.run([sys.executable,"-m","venv",str(t/"venv")],check=True)
        exe=t/"venv"/("Scripts/python.exe" if os.name=="nt" else "bin/python")
        def run(*args):return subprocess.run([str(exe),*map(str,args)],cwd=t,check=True,capture_output=True,text=True).stdout
        run("-m","pip","install","--no-index","--no-deps",wheel)
        pip_check=run("-m","pip","check")
        result=json.loads(run("-I",script))
        assert result["python"].startswith("3.12") and result["checks"]==5064,result
        result["wheel_sha256"]=digest
        result["pip_check"]=pip_check.strip()
        result["cli_help"]=run("-I","-m","qcontract.preview_cli","--help")
    (root/"alpha-final-first-use.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":main()
