"""Canonical pure Python wheel ZIP metadata; never run on native wheels."""
import base64,csv,hashlib,io,sys,zipfile
from pathlib import Path

def canonical_python_zip(w):
    # Pure Python wheel only: normalize the metadata line endings that
    # setuptools writes in platform text mode. Recompute RECORD explicitly.
    # No executable/source/manifest bytes or native wheel are changed.
    tmp=w.with_suffix(".tmp")
    with zipfile.ZipFile(w) as src:
        names=src.namelist()
        assert len(names)==len(set(names)) and not any(n.endswith((".jws",".p7s")) for n in names)
        data={n:src.read(n) for n in names}
    metadata,=tuple(n for n in names if n.endswith(".dist-info/METADATA"))
    record,=tuple(n for n in names if n.endswith(".dist-info/RECORD"))
    data[metadata]=data[metadata].replace(b"\r\n",b"\n")
    rows=io.StringIO(newline="")
    writer=csv.writer(rows,lineterminator="\n")
    for n in sorted(set(names)-{record}):
        value=data[n]
        digest=base64.urlsafe_b64encode(hashlib.sha256(value).digest()).rstrip(b"=").decode("ascii")
        writer.writerow((n,"sha256="+digest,len(value)))
    writer.writerow((record,"",""))
    data[record]=rows.getvalue().encode("utf-8")
    with zipfile.ZipFile(tmp,"w",compression=zipfile.ZIP_STORED) as dst:
        for n in sorted(names,key=lambda n:(".dist-info/" in n,n.endswith("/RECORD"),n)):
            info=zipfile.ZipInfo(n,date_time=(2023,11,14,22,13,20))
            info.create_system=3;info.external_attr=0o100644<<16;info.compress_type=zipfile.ZIP_STORED
            dst.writestr(info,data[n])
    with zipfile.ZipFile(w) as src,zipfile.ZipFile(tmp) as dst:
        assert set(src.namelist())==set(dst.namelist())
        assert all(src.read(n)==dst.read(n) for n in names if n not in (metadata,record))
        assert src.read(metadata).replace(b"\r\n",b"\n")==dst.read(metadata)
    tmp.replace(w)


if __name__=="__main__":
    if len(sys.argv)!=2:raise SystemExit("usage: wheel_normalization.py WHEEL")
    p=Path(sys.argv[1])
    if not p.name.endswith("-py3-none-any.whl"):raise ValueError("pure Python wheel required")
    canonical_python_zip(p)
