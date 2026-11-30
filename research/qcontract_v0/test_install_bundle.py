import hashlib,json,tempfile,unittest
from pathlib import Path
from research.qcontract_v0.install_bundle import checked_files,PREFIXES,SCHEMA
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
if __name__=="__main__":unittest.main()
