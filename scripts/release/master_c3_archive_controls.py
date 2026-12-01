"""Adversarial controls for the actual read-only archive gate."""
import io,stat,warnings,zipfile,json,runpy
from pathlib import Path
inventory=runpy.run_path(str(Path(__file__).with_name("audit_alpha_matrix.py")))["inventory"]

def build(entries):
    buf=io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',UserWarning)
        with zipfile.ZipFile(buf,'w') as z:
            for n,mode in entries:
                i=zipfile.ZipInfo(n);i.create_system=3;i.external_attr=(mode|0o600)<<16
                z.writestr(i,b'' if n.endswith('/') else b'fixture')
    return zipfile.ZipFile(io.BytesIO(buf.getvalue()))

def main():
    with build([('safe/',stat.S_IFDIR),('safe/file.json',stat.S_IFREG)]) as z:inventory(z)
    cases={'duplicate':[('file',stat.S_IFREG),('file',stat.S_IFREG)],'absolute':[('/file',stat.S_IFREG)],'parent':[('safe/../file',stat.S_IFREG)],'backslash':[('safe\\file',stat.S_IFREG)],'drive':[('C:/file',stat.S_IFREG)],'dot':[('safe/./file',stat.S_IFREG)],'empty_segment':[('safe//file',stat.S_IFREG)],'case_collision':[('File',stat.S_IFREG),('file',stat.S_IFREG)],'file_directory_collision':[('safe/',stat.S_IFDIR),('safe',stat.S_IFREG)],'trailing_dot':[('file.',stat.S_IFREG)],'symlink':[('link',stat.S_IFLNK)],'fifo':[('pipe',stat.S_IFIFO)]}
    rejected=[]
    for name,entries in cases.items():
        with build(entries) as z:
            try:inventory(z)
            except ValueError:rejected.append(name)
            else:raise RuntimeError('accepted '+name)
    print(json.dumps({'positive':1,'rejected':rejected,'count':len(rejected)}))
if __name__=='__main__':main()
