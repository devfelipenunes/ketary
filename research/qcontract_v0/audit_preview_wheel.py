"""Wheel integrity and module allowlist audit, not a security certification."""
import email,hashlib,json,pathlib,sys,zipfile
from stage_preview import MODULES,SOURCE

def main():
    directory=pathlib.Path(sys.argv[1])
    wheel,=directory.glob("*.whl")
    with zipfile.ZipFile(wheel) as z:
        assert z.testzip() is None
        names=z.namelist()
        assert len(names)==len(set(names))
        expected={f"qcontract_v0_preview/{m}.py" for m in MODULES}
        expected|={"qcontract_v0_preview/__init__.py","qcontract_v0_preview/py.typed"}
        assert {n for n in names if n.startswith("qcontract_v0_preview/")}==expected
        assert all(n in expected or ".dist-info/" in n for n in names)
        for module in MODULES:
            assert z.read(f"qcontract_v0_preview/{module}.py")== (SOURCE/(module+".py")).read_bytes()
        metadata,=tuple(n for n in names if n.endswith(".dist-info/METADATA"))
        msg=email.message_from_bytes(z.read(metadata))
        requirements=msg.get_all("Requires-Dist",[])
        assert len(requirements)==2,requirements
        for r in requirements:
            assert 'extra == "interop"' in r or "extra == 'interop'" in r,r
        assert set(msg.get_all("Provides-Extra",[]))=={"interop"}
        assert msg["License-Expression"]=="Apache-2.0"
        print(json.dumps({"wheel":wheel.name,"sha256":hashlib.sha256(wheel.read_bytes()).hexdigest(),
            "modules":len(MODULES),"requirements":requirements,
            "scope":"module closure, exact source bytes, own license metadata; RECORD audited separately"},indent=2))
if __name__=="__main__":main()
