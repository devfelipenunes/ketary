"""Opt-in complete Clifford evidence; independent full replay, not a succinct proof."""
from dataclasses import dataclass
import json
from .models import Observable,canonical,unique_object
from .contracts import Claim
from .portable_report import inputs
from .wide_clifford import step,_batch_images_admitted,_prefer_batch
from .portable_clifford import independent_step,_table_replay_admitted

SCHEMA="qcontract.compact-clifford/v1"
MAX_BYTES=8_000_000

@dataclass(frozen=True,slots=True)
class CompactCheck:
    status:str
    verdicts:tuple[str,...]=()
    checked_steps:int=0

def _admitted(program,plan):
    return all(type(c) is Claim for c in plan.claims) and all(o.gate not in ("t","tdg") for o in program.operations)

def _interval(value):
    if type(value) is not int or not (value==0 or 256<=value<=4096):
        raise ValueError("checkpoint interval: zero or 256..4096")

def _work(program,plan):
    return max(1,len(program.operations))*len(plan.claims)

def _identity(program,plan):
    return {"schema":SCHEMA,"program":program.digest,"contract":plan.digest}

def _verdict(claim,image):
    ok=image==claim.before if claim.domain=="transition" else image.x==0 and image.sign==0
    return "PASS" if ok else "FAIL"

def produce_compact(program,plan,*,max_work=2_000_000,interval=0):
    inputs(program,plan,max_work);_interval(interval)
    if not _admitted(program,plan) or _work(program,plan)>max_work:return None
    # Reserve mandatory rows before any propagation. PASS/FAIL have the same
    # canonical length. Charge each point and its delimiter before retaining it.
    rows=[{"name":c.name,"verdict":"PASS","points":[]} for c in plan.claims]
    obj={**_identity(program,plan),"interval":interval,"rows":rows}
    size=len(canonical(obj))
    if size>MAX_BYTES:return None
    if interval==0 and _prefer_batch(program,len(plan.claims)):
        images=_batch_images_admitted(program,tuple(c.after for c in plan.claims))
        for claim,row,image in zip(plan.claims,rows,images,strict=True):
            row["verdict"]=_verdict(claim,image)
        raw=canonical(obj)
        if len(raw)!=size:raise ArithmeticError("compact evidence accounting")
        return raw
    for claim,row in zip(plan.claims,rows,strict=True):
        current=claim.after.mask_for(program.width);points=row["points"]
        for j,op in enumerate(reversed(program.operations),1):
            current=step(current,op)
            if interval and (j%interval==0 or j==len(program.operations)):
                point=[j,*current];delta=len(canonical(point))+bool(points)
                if size+delta>MAX_BYTES:return None
                points.append(point);size+=delta
        row["verdict"]=_verdict(claim,Observable(program.width,*current))
    raw=canonical(obj)
    if len(raw)!=size:raise ArithmeticError("compact evidence accounting")
    return raw

def _prefer_table_replay(program,count):
    # Independent checker threshold; avoid table packing on small cases.
    return count>=4 and len(program.operations)>=max(64,program.width)

def check_compact(program,plan,raw,*,max_work=2_000_000):
    inputs(program,plan,max_work)
    invalid=CompactCheck("invalid")
    if type(raw) is not bytes or len(raw)>MAX_BYTES:return invalid
    if not _admitted(program,plan):return CompactCheck("unavailable")
    try:
        obj=json.loads(raw,object_pairs_hook=unique_object)
        if type(obj) is not dict or canonical(obj)!=raw:return invalid
        return _check_canonical_compact(program,plan,obj,max_work=max_work)
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):return invalid


def _check_canonical_compact(program,plan,obj,*,max_work):
    """Internal only: caller has checked typed inputs, raw byte cap and canonical bytes.

    No object accepted directly from a public API; preserve admission ordering.
    """
    invalid=CompactCheck("invalid")
    if not _admitted(program,plan):return CompactCheck("unavailable")
    try:
        ident=_identity(program,plan)
        if type(obj) is not dict or set(obj)!=set(ident)|{"interval","rows"}:return invalid
        if canonical({k:obj[k] for k in ident})!=canonical(ident):return invalid
        interval=obj["interval"];_interval(interval);rows=obj["rows"]
        if type(rows) is not list or len(rows)!=len(plan.claims):return invalid
        count=(len(program.operations)+interval-1)//interval if interval else 0
        for claim,row in zip(plan.claims,rows,strict=True):
            if type(row) is not dict or set(row)!={"name","verdict","points"} or row["name"]!=claim.name or row["verdict"] not in ("PASS","FAIL"):return invalid
            if type(row["points"]) is not list or len(row["points"])!=count:return invalid
            for index,point in enumerate(row["points"],1):
                if type(point) is not list or len(point)!=4 or any(type(v) is not int for v in point):return invalid
                j,x,z,sign=point
                if j!=min(index*interval,len(program.operations)) or min(x,z)<0 or max(x,z).bit_length()>program.width or sign not in (0,1):return invalid
        if _work(program,plan)>max_work:return CompactCheck("exhausted")
        if _prefer_table_replay(program,len(plan.claims)):
            index=0
            def checkpoint(j,images):
                nonlocal index
                for row,o in zip(rows,images,strict=True):
                    if row["points"][index]!=[j,o.x,o.z,o.sign]:return False
                index+=1
                return True
            images=_table_replay_admitted(program,tuple(c.after for c in plan.claims),interval,checkpoint=checkpoint)
            if images is None or index!=count:return invalid
            verdicts=tuple("PASS" if (o==c.before if c.domain=="transition" else not o.x and not o.sign) else "FAIL" for c,o in zip(plan.claims,images,strict=True))
            if verdicts!=tuple(row["verdict"] for row in rows):return invalid
            return CompactCheck("valid",verdicts,len(program.operations)*len(plan.claims))
        verdicts=[];steps=0
        for claim,row in zip(plan.claims,rows,strict=True):
            current=claim.after;index=0
            for j,op in enumerate(reversed(program.operations),1):
                current=independent_step(current,op);steps+=1
                if interval and (j%interval==0 or j==len(program.operations)):
                    if canonical(row["points"][index])!=canonical([j,current.x,current.z,current.sign]):return invalid
                    index+=1
            # Independently derive verdict, never use producer's helper.
            verdict="PASS" if (current==claim.before if claim.domain=="transition" else not current.x and not current.sign) else "FAIL"
            if row["verdict"]!=verdict:return invalid
            verdicts.append(verdict)
        return CompactCheck("valid",tuple(verdicts),steps)
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):
        return invalid
