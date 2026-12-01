"""Build and test the isolated local Alpha candidate on one CI platform.

Uses a fresh venv with no legacy distribution and no editable installs.
Artifacts include the native and Python wheels, exact commit, wheel
hashes, installed dependency inventory and smoke results. No publication.
"""
import base64,csv,hashlib,io,json,os,pathlib,platform,subprocess,sys,venv,zipfile

ROOT=pathlib.Path(__file__).resolve().parents[3]
LAB=ROOT/"research"/"native_contract_engine"
PROJECT=ROOT/"packages"/"qcontract-native-api"
OUT=ROOT/"qcontract-qualification"
def run(args,**kw):
    return subprocess.run([str(a) for a in args],check=True,**kw)
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def source_sha(p):
    return hashlib.sha256(p.read_text(encoding="utf-8").encode("utf-8")).hexdigest()
from wheel_normalization import canonical_python_zip

def audit_python(w):
    with zipfile.ZipFile(w) as z:
        names=z.namelist()
        assert z.testzip() is None and len(names)==len(set(names))
        assert not any(n.startswith("/") or ".." in pathlib.PurePosixPath(n).parts for n in names)
        assert all(n.startswith("_qcontract_native_api/") or ".dist-info/" in n for n in names)
        assert not any("/benchmark" in n or "/front_" in n or "/test_" in n for n in names)
        assert any(n.endswith("/licenses/LICENSE") for n in names)
        manifest=json.loads(z.read("_qcontract_native_api/runtime-manifest.json"))
        # Compare the wheel's manifest against the independent stage record,
        # not merely against the hashes declared inside the wheel itself.
        expected = json.loads((OUT/"stage.json").read_text(encoding="utf-8"))["manifest"]
        assert manifest == expected
        assert len(manifest)==33 and "public_api" in manifest
        expected_files={"_qcontract_native_api/__init__.py","_qcontract_native_api/__init__.pyi","_qcontract_native_api/py.typed",
                        "_qcontract_native_api/runtime-manifest.json","_qcontract_native_api/_core/__init__.py"}
        expected_files.update("_qcontract_native_api/_core/"+name+".py" for name in expected if name!="public_api")
        assert {n for n in names if n.startswith("_qcontract_native_api/")}==expected_files
        for name,row in manifest.items():
            path="_qcontract_native_api/__init__.py" if name=="public_api" else "_qcontract_native_api/_core/"+name+".py"
            source=PROJECT/"src"/"_qcontract_native_api"/("__init__.py" if name=="public_api" else "_core/"+name+".py")
            assert source_sha(source)==row["source_sha256"]
            want=row.get("runtime_sha256",row["source_sha256"])
            assert hashlib.sha256(z.read(path)).hexdigest()==want
        assert "_qcontract_native_api/py.typed" in names
        assert hashlib.sha256(z.read("_qcontract_native_api/__init__.pyi")).hexdigest()==manifest["public_api"]["stub_sha256"]==source_sha(PROJECT/"src/_qcontract_native_api/__init__.pyi")
        return {"entries":len(names),"runtime_modules":len(manifest)-1,"sha256":sha(w)}
def main():
    OUT.mkdir(exist_ok=False)
    env=dict(os.environ,SOURCE_DATE_EPOCH="1700000000",CARGO_INCREMENTAL="0",OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1")
    if os.name=="nt":env["RUSTFLAGS"]="-C link-arg=/Brepro"
    native=OUT/"native";native.mkdir()
    crate=OUT/"native-stage"
    with (OUT/"native-stage.json").open("w",encoding="utf-8") as f:
        run([sys.executable,LAB/"alpha"/"stage_native.py",crate],stdout=f)
    # Collect declared upstream license/notice texts from the locked registry graph.
    with (OUT/"cargo-notices.json").open("w",encoding="utf-8") as f:
        run([sys.executable,ROOT/"research/qcontract_v0/third_party_notices.py",crate],stdout=f,env=env)
    # Linux must pass Maturin's manylinux policy audit; never just rename
    # a native wheel. Use the audited tag and independently check ELF.
    compatibility="manylinux_2_34" if sys.platform=="linux" else "off"
    run([sys.executable,"-m","maturin","build","--release","--locked","--interpreter",sys.executable,"--compatibility",compatibility,"--out",native],cwd=crate,env=env)
    nw,=native.glob("*.whl")
    with zipfile.ZipFile(nw) as z:
        notice,=tuple(n for n in z.namelist() if n.endswith(".dist-info/licenses/THIRD_PARTY_NOTICES.txt"))
        expected=json.loads((OUT/"cargo-notices.json").read_text(encoding="utf-8"))
        assert hashlib.sha256(z.read(notice)).hexdigest()==expected["notices_sha256"]
    if sys.platform=="linux":
        assert "manylinux_2_34_x86_64" in nw.name
        with (OUT/"linux-abi.json").open("w",encoding="utf-8") as f:
            run([sys.executable,LAB/"alpha"/"linux_abi.py",nw],stdout=f)
    with (OUT/"native-audit.json").open("w",encoding="utf-8") as f:
        run([sys.executable,LAB/"wheel_audit10.py",native],stdout=f)
    with (OUT/"stage.json").open("w",encoding="utf-8") as f:
        run([sys.executable,LAB/"stage_alpha.py","--prepare-project"],stdout=f)
    pywheel=OUT/"python";pywheel.mkdir()
    run([sys.executable,"-m","pip","wheel","--no-deps","--no-build-isolation","--wheel-dir",pywheel,PROJECT],env=env)
    pw,=pywheel.glob("*.whl")
    with (OUT/"python-original-record-audit.json").open("w",encoding="utf-8") as f:
        run([sys.executable,LAB/"wheel_audit10.py",pywheel],stdout=f)
    canonical_python_zip(pw)
    audit=audit_python(pw)
    with (OUT/"runtime-closure.json").open("w",encoding="utf-8") as f:
        run([sys.executable,LAB/"alpha"/"runtime_audit.py",pw],stdout=f)
    with (OUT/"python-record-audit.json").open("w",encoding="utf-8") as f:
        run([sys.executable,LAB/"wheel_audit10.py",pywheel],stdout=f)
    # Build all three local wheels first; install the complete native profile
    # in one pip invocation. Dependencies resolve under the existing constraints.
    preview_stage=OUT/"preview-stage";preview_wheel=OUT/"preview-wheel";preview_wheel.mkdir()
    run([sys.executable,"-m","pip","wheel","--no-deps","--wheel-dir",preview_wheel,ROOT/"packages/qcontract-core"],env=env)
    preview,=preview_wheel.glob("*.whl")
    with (OUT/"preview-original-record-audit.json").open("w",encoding="utf-8") as f:
        run([sys.executable,LAB/"wheel_audit10.py",preview_wheel],stdout=f)
    canonical_python_zip(preview)
    with (OUT/"preview-record-audit.json").open("w",encoding="utf-8") as f:
        run([sys.executable,LAB/"wheel_audit10.py",preview_wheel],stdout=f)
    bundle=OUT/"bundle";bundle.mkdir()
    import shutil
    for w in (nw,pw,preview):shutil.copyfile(w,bundle/w.name)
    manifest={"schema":"qcontract.local-wheel-bundle/v1","commit":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
              "platform":platform.platform(),"machine":platform.machine(),"python":sys.version,
              "wheels":[{"file":w.name,"sha256":sha(w)} for w in (nw,pw,preview)],
              "scope":"local bundle, hashes are integrity not authenticity; dependency resolution still uses index"}
    (bundle/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    # Exercise the actual bundled core in a separate, dependency-free venv.
    # Do not use the native profile or rebuild a different wheel for this gate.
    core_venv=OUT/"core-first-use-venv"
    venv.EnvBuilder(with_pip=True,system_site_packages=False).create(core_venv)
    core_python=core_venv/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    run([core_python,"-m","pip","--disable-pip-version-check","--no-input","install","--no-index","--no-deps",bundle/preview.name],env=env)
    run([core_python,"-m","pip","check"],env=env)
    with (OUT/"v0-core-first-use.json").open("w",encoding="utf-8") as f:
        run([core_python,"-I",ROOT/"research/qcontract_v0/qualify_first_use.py"],cwd=OUT,stdout=f,env=env)
    run([core_python,"-I",ROOT/"research/qcontract_v0/check_installed_docs.py"],cwd=OUT,env=env)
    venv_dir=OUT/"venv";venv.EnvBuilder(with_pip=True,system_site_packages=False).create(venv_dir)
    python=venv_dir/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    # CPython ensurepip bootstraps pip 25.0.1 in the tested runners.
    # Upgrade the installer before any SDK/dependency installation; this
    # is a separate bootstrap step, not part of the one bundle invocation.
    run([python,"-m","pip","--disable-pip-version-check","--no-input","install","--only-binary=:all:","--no-deps","pip==26.3"],env=env)
    version=subprocess.check_output([str(python),"-I","-c","from importlib.metadata import version; print(version('pip'))"],text=True).strip()
    assert version=="26.3"
    installer=ROOT/"research/qcontract_v0/install_bundle.py"
    with (OUT/"v0-install-bundle.json").open("w",encoding="utf-8") as f:
        run([python,"-I",installer,bundle,"--constraints",ROOT/"constraints/linux-py312.txt"],stdout=f,env=env)
    with (OUT/"v0-native-no-qiskit.json").open("w",encoding="utf-8") as f:
        run([python,"-I",ROOT/"research/qcontract_v0/qualify_native_preview.py"],cwd=OUT,stdout=f,env=env)
    if sys.platform=="linux":
        with (OUT/"v0-native-bounded-process.json").open("w",encoding="utf-8") as f:
            run([python,"-I",ROOT/"research/qcontract_v0/qualify_native_process.py"],cwd=OUT,stdout=f,env=env)
    # Record installed Python component metadata before adding legacy extras.
    with (OUT/"v0-core-components.json").open("w",encoding="utf-8") as f:
        run([python,"-I",ROOT/"research/qcontract_v0/inventory_bundle.py"],stdout=f,env=env)
    # Then qualify the optional legacy adapter and existing regression suite.
    run([python,"-m","pip","install","-c",ROOT/"constraints/linux-py312.txt",str(pw)+"[qiskit]"],env=env)
    run([python,"-m","pip","check"],env=env)
    with (OUT/"environment.json").open("w",encoding="utf-8") as f:run([python,"-m","pip","list","--format=json"],stdout=f,env=env)
    with (OUT/"smoke.json").open("w",encoding="utf-8") as f:
        run([python,"-I",LAB/"alpha"/"smoke.py"],cwd=OUT,stdout=f,env=env)
    with (OUT/"benchmark-api.json").open("w",encoding="utf-8") as f:
        run([python,"-I",LAB/"alpha"/"benchmark_api.py"],cwd=OUT,stdout=f,env=env)
    with (OUT/"dispatch-parity.json").open("w",encoding="utf-8") as f:
        run([python,"-I",LAB/"alpha"/"dispatch_parity.py"],cwd=OUT,stdout=f,env=env)
    with (OUT/"contract-first.json").open("w",encoding="utf-8") as f:
        run([python,"-I",LAB/"alpha"/"contract_first_tests.py"],cwd=OUT,stdout=f,env=env)
    # Static checking in same isolated environment after runtime measurements.
    run([python,"-m","pip","install","mypy==1.15.0"],env=env)
    positive=OUT/"typing_positive.py"
    negative=OUT/"typing_negative.py"
    positive.write_text("from qiskit import QuantumCircuit\nfrom _qcontract_native_api import Contract, Pauli, prepare, Status\np=prepare(QuantumCircuit(2))\nr=p.check(Contract(requires=Pauli('IZ'), ensures=Pauli('IZ')))\nstatus: Status=r.status\np.verify(p.equivalent_to(p), p.action_matches(p,ancillas=(1,)))\nfrom _qcontract_native_api import Plan, transition, pauli_on\nplan=Plan((transition('H property', before=pauli_on(2, ((0, 'Z'),)), after='IZ'),))\nplan.verify(p).require()\np.statuses(Contract(requires=pauli_on(2, ((0, 'Z'),)), ensures=Pauli('IZ')))\n",encoding="utf-8")
    negative.write_text("from qiskit import QuantumCircuit\nfrom _qcontract_native_api import prepare\np=prepare(QuantumCircuit(2))\np.check('not a contract')\n",encoding="utf-8")
    args=[python,"-m","mypy","--strict","--follow-imports=silent","--disable-error-code=import-untyped","--no-incremental"]
    good=run([*args,positive],cwd=OUT,env=env,capture_output=True,text=True)
    bad=subprocess.run([str(x) for x in [*args,negative]],cwd=OUT,env=env,capture_output=True,text=True)
    assert bad.returncode==1 and "[arg-type]" in bad.stdout
    (OUT/"typing.json").write_text(json.dumps({"positive":good.stdout,"negative":bad.stdout,"mypy":"1.15.0"},indent=2),encoding="utf-8")
    commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    result={"commit":commit,"platform":platform.platform(),"machine":platform.machine(),"python":sys.version,
            "native":{"file":nw.name,"sha256":sha(nw)},"alpha":{"file":pw.name,**audit},
            "smoke":json.loads((OUT/"smoke.json").read_text(encoding="utf-8")),
            "scope":"local wheels, isolated install, no public registry or production compatibility claim"}
    (OUT/"qualification.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
if __name__=="__main__":main()
