"""Offline C01 evidence audit. Supply directory containing original artifact ZIPs."""
import hashlib,json,pathlib,re,sys,zipfile
root=pathlib.Path(__file__).resolve().parent
manifest=json.loads((root/"frozen-evidence.json").read_text())
directory=pathlib.Path(sys.argv[1])
reports={}
allowed={"propext","Quot.sound","Classical.choice"}
for a in manifest["artifacts"]:
    p=directory/f"github-actions-artifact-{a['id']}.zip"
    raw=p.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==a["sha256"],p
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist())),p
        sources=[x for x in z.namelist() if pathlib.PurePosixPath(x).name=="lean-source-commit.txt"]
        assert len(sources)==1 and z.read(sources[0]).decode().strip()==manifest["head"],(p,sources)
        for name in z.namelist():
            if not pathlib.PurePosixPath(name).name.endswith("audit.txt"):continue
            for line in z.read(name).decode().splitlines():
                m=re.search(r"'([A-Za-z0-9_.]+)' (does not depend on any axioms|depends on axioms: \[([^\]]*)\])",line)
                if not m:continue
                ax=sorted(a.strip() for a in m[3].split(",")) if m[3] else []
                assert set(ax)<=allowed,(m[1],ax)
                old=reports.setdefault(m[1],{"axioms":ax,"artifacts":[]})
                assert old["axioms"]==ax
                if a["id"] not in old["artifacts"]:old["artifacts"].append(a["id"])
assert len(reports)==149,len(reports)
print(json.dumps({"head":manifest["head"],"count":len(reports),"reports":reports},indent=2,sort_keys=True))
