"""Small standard Python CLI for the local core-only preview."""
import argparse,json
from pathlib import Path
from .models import ProgramIR
from .contracts import ContractIR
from .preview import verify,compile_checked,run_checked
from .authoring_pilot import Circuit,state_eigen
from .models import Observable

def read_bounded(path,cap):
    with Path(path).open("rb") as f:raw=f.read(cap+1)
    if len(raw)>cap:raise ValueError("file exceeds size cap")
    return raw

def main(argv=None):
    parser=argparse.ArgumentParser(prog="qcontract-preview")
    sub=parser.add_subparsers(dest="command",required=True)
    init=sub.add_parser("init");init.add_argument("directory")
    sub.add_parser("describe")
    for cmd in ("check","verify","explain","run","export"):
        a=sub.add_parser(cmd);a.add_argument("program");a.add_argument("contract")
        a.add_argument("--max-work",type=int,default=2_000_000)
        if cmd=="run":
            a.add_argument("--shots",type=int,default=128);a.add_argument("--seed",type=int,required=True)
    args=parser.parse_args(argv)
    try:
        if args.command=="init":
            d=Path(args.directory);d.mkdir(parents=True,exist_ok=False)
            p=Circuit(2).h(0).cx(0,1).snapshot()
            plan=ContractIR(2,tuple(state_eigen(n,observable=Observable.from_label(n)) for n in ("XX","ZZ")))
            (d/"program.json").write_bytes(p.to_json());(d/"contract.json").write_bytes(plan.to_json())
            return 0
        if args.command=="describe":
            print(json.dumps({"schema":"qcontract.preview.capabilities/v1","profile":"core-only-clifford","width_max":1024,"gates":["h","s","sdg","x","z","cx"],"domains":["transition","state-eigen"],"verdicts":["PASS","FAIL","INCONCLUSIVE","UNSUPPORTED"],"exit_codes":{"success":0,"unestablished":1,"invalid_or_error":2},"execution":"bounded numerical sparse or dense; not proof","native":False}))
            return 0
        p=ProgramIR.from_json(read_bounded(args.program,8_000_000))
        plan=ContractIR.from_json(read_bounded(args.contract,12_000_000))
        if p.width!=plan.width:raise ValueError("width mismatch")
        if args.command=="check":
            print(json.dumps({"schema":"qcontract.preview.validation/v1","program":p.digest,"contract":plan.digest,"width":p.width}))
            return 0
        if args.command in ("verify","explain"):
            r=verify(p,plan,max_work=args.max_work)
            print(json.dumps({"schema":"qcontract.preview.report/v1","program":p.digest,"contract":plan.digest,"results":[
                {"name":v.name,"status":v.status,"route":v.route,"quota":v.quota,"work":v.logical_work,"meaning":{"PASS":"property established in ideal admitted scope","FAIL":"property refuted","INCONCLUSIVE":"no verdict within quota","UNSUPPORTED":"outside admitted profile"}[v.status]} for v in r]}))
            return 0 if all(v.status=="PASS" for v in r) else 1
        a=compile_checked(p,plan,max_work=args.max_work)
        if args.command=="export":
            print(a.program.to_json().decode("ascii"))
        else:
            r=run_checked(a,plan,max_work=args.max_work)
            print(json.dumps({"schema":"qcontract.preview.execution/v1","program":a.program.digest,"contract":plan.digest,"counts":r.sample(args.shots,seed=args.seed)}))
        return 0
    except (ValueError,TypeError,OSError,RuntimeError) as exc:
        parser.exit(2,f"error: {exc}\n")
if __name__=="__main__":raise SystemExit(main())
