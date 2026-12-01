import hashlib,json,tempfile,unittest
from pathlib import Path
from research.qcontract_v0.install_bundle import checked_files,PREFIXES,SCHEMA,require_fresh_environment
from types import SimpleNamespace
class BundleTests(unittest.TestCase):
    def test_manifest_and_negative_controls(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            rows=[]
            for prefix in PREFIXES:
                p=root/(prefix+"0.1.0-py3-none-any.whl")
                p.write_bytes(prefix.encode())
                rows.append({"file":p.name,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()})
            original={"schema":SCHEMA,"commit":"a"*40,"wheels":rows}
            def save(obj): (root/"manifest.json").write_text(json.dumps(obj),encoding="utf-8")
            save(original)
            self.assertEqual(len(checked_files(root)[1]),3)
            for changed in ({"schema":"wrong"},{"commit":"wrong"},{"wheels":rows[:2]},
                            {"wheels":[rows[0],rows[0],rows[2]]},
                            {"wheels":[dict(rows[0],file="../escape.whl"),*rows[1:]]},
                            {"wheels":[dict(rows[0],sha256="0"*64),*rows[1:]]}):
                save({**original,**changed})
                with self.assertRaises(ValueError):checked_files(root)
            save(original)
            extra=root/"extra.whl";extra.touch()
            with self.assertRaises(ValueError):checked_files(root)
            extra.unlink()
            (root/rows[0]["file"]).write_bytes(b"tampered")
            with self.assertRaises(ValueError):checked_files(root)
    def test_environment_admission(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            config=root/"pyvenv.cfg"
            config.write_text("include-system-site-packages = false\n",encoding="utf-8")
            def check(names,version=(3,12),base="base"):
                require_fresh_environment(str(root),base,version,
                    [SimpleNamespace(metadata={"Name":name}) for name in names])
            check(["pip","setuptools","wheel"])
            for names in (["pip","qiskit"],["pip","ketary"],["pip","qcontract-p02-native-local"],["pip","pip"],[]):
                with self.assertRaises(ValueError):check(names)
            with self.assertRaises(ValueError):check(["pip"],(3,11))
            with self.assertRaises(ValueError):check(["pip"],base=str(root))
            config.write_text("include-system-site-packages = true\n",encoding="utf-8")
            with self.assertRaises(ValueError):check(["pip"])
if __name__=="__main__":unittest.main()
