"""Audit the installed runtime closure directly in a wheel (no imports)."""
import ast,json,pathlib,sys,zipfile
def audit(wheel):
    with zipfile.ZipFile(wheel) as z:
        mods={n.removeprefix("_qcontract_native_api/_core/").removesuffix(".py"):z.read(n) for n in z.namelist()
              if n.startswith("_qcontract_native_api/_core/") and n.endswith(".py") and not n.endswith("/__init__.py")}
        edges={k:sorted({v.module for v in ast.walk(ast.parse(s)) if isinstance(v,ast.ImportFrom) and v.level==1 and v.module in mods}) for k,s in mods.items()}
        roots=sorted({v.module.split(".")[-1] for v in ast.walk(ast.parse(z.read("_qcontract_native_api/__init__.py"))) if isinstance(v,ast.ImportFrom) and v.level==1 and v.module and v.module.startswith("_core.")})
        assert set(roots)<=set(mods)
        seen=set(roots);todo=list(roots)
        while todo:
            for v in edges[todo.pop()]:
                if v not in seen:seen.add(v);todo.append(v)
        forbidden={"ke"+"tary","qcontract_"+"legacy"}
        for k,s in {**mods,"public_api":z.read("_qcontract_native_api/__init__.py")}.items():
            for node in ast.walk(ast.parse(s)):
                if isinstance(node,ast.Import):
                    assert all(v.name.split(".")[0] not in forbidden for v in node.names),(k,node.lineno)
                if isinstance(node,ast.ImportFrom) and node.level==0 and node.module:
                    assert node.module.split(".")[0] not in forbidden,(k,node.lineno)
        return {"modules":len(mods),"lines":sum(len(v.splitlines()) for v in mods.values()),"roots":roots,"edges":edges,
                "edge_count":sum(map(len,edges.values())),"unreachable":sorted(set(mods)-seen),"legacy_imports":[],
                "scope":"conservative syntactic reachability including deferred imports; not runtime usage proof or removal authorization"}
if __name__=="__main__":print(json.dumps(audit(sys.argv[1]),indent=2))
