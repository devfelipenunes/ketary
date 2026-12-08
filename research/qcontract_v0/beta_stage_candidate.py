"""Stage distinct local Beta wheels; never edit frozen Alpha sources."""
from pathlib import Path
import argparse, shutil
root=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser()
p.add_argument("target",type=Path)
p.add_argument("--variant",choices=("baseline","simplified"),default="baseline")
args=p.parse_args()
target=args.target.resolve()
if target.exists():raise ValueError("Scratch target already exists")
shutil.copytree(root/"packages/qcontract-core",target)
src=target/"src/qcontract"
shutil.copy2(Path(__file__).with_name("beta_sdk_candidate.py"),src/"experimental_beta.py")
def once(s,old,new):
    if s.count(old)!=1:raise RuntimeError("Unexpected baseline source")
    return s.replace(old,new,1)
if args.variant=="simplified":
    contracts=src/"contracts.py"; author=src/"authoring_pilot.py"
    c=contracts.read_text(encoding="utf-8");a=author.read_text(encoding="utf-8")
    # Retain public authoring wrappers and signatures; centralize private constructors.
    c=once(c,"        from .authoring_pilot import state_eigen\n        return cls(width, tuple(state_eigen(name, observable=value)","        return cls(width, tuple(_state_eigen_claim(name, observable=value)")
    c=once(c,"        from .authoring_pilot import transition\n        claims = []","        claims = []")
    c=once(c,"claims.append(transition(name, before=pair[0], after=pair[1]))","claims.append(_transition_claim(name, before=pair[0], after=pair[1]))")
    c+='''\n\ndef _observable(value:Observable|str)->Observable:\n    return Observable.from_label(value) if type(value) is str else value\n\ndef _transition_claim(name:str,*,before:Observable|str,after:Observable|str)->Claim:\n    return Claim(name,"transition",_observable(after),_observable(before))\n\ndef _state_eigen_claim(name:str,*,observable:Observable|str)->Claim:\n    return Claim(name,"state-eigen",_observable(observable))\n'''
    a=once(a,"from .contracts import Claim, ContractIR","from .contracts import Claim, ContractIR, _observable, _transition_claim, _state_eigen_claim")
    a=once(a,"def _observable(value:Observable|str)->Observable:\n    return Observable.from_label(value) if type(value) is str else value\n\n","")
    a=once(a,'return Claim(name,"transition",_observable(after),_observable(before))','return _transition_claim(name,before=before,after=after)')
    a=once(a,'return Claim(name,"state-eigen",_observable(observable))','return _state_eigen_claim(name,observable=observable)')
    contracts.write_text(c,encoding="utf-8",newline="\n");author.write_text(a,encoding="utf-8",newline="\n")
p=target/"pyproject.toml"
version="0.1.0a0+beta.2" if args.variant=="simplified" else "0.1.0a0+beta.1"
p.write_text(once(p.read_text(encoding="utf-8"),'version = "0.1.0a0"',f'version = "{version}"'),encoding="utf-8",newline="\n")
