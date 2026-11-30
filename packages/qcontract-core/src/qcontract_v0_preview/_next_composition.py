"""Experimental linear and incremental evidence; trusted process only."""
from dataclasses import dataclass
from collections import OrderedDict
from itertools import chain
from .models import ProgramIR,MAX_GATES,canonical
from .contracts import Claim
from .authoring_pilot import transition
from .portable_clifford import replay

@dataclass(frozen=True,slots=True)
class LinearResult:
    status:str
    program:ProgramIR|None=None
    claim:Claim|None=None
    checked_steps:int=0

def linear(leaves,*,max_work=2_000_000,name="composed"):
    if type(max_work) is not int or not 1<=max_work<=2_000_000:
        raise ValueError("logical work")
    if type(leaves) is not tuple or not 1<=len(leaves)<=256:
        raise ValueError("bounded tuple")
    n=None; previous=None; total=0; size=0
    for leaf in leaves:
        if type(leaf) is not tuple or len(leaf)!=3:return LinearResult("invalid")
        p,c,raw=leaf
        if type(p) is not ProgramIR or type(c) is not Claim or c.domain!="transition" or type(raw) is not bytes:return LinearResult("invalid")
        if n is None:n=p.width
        if p.width!=n:return LinearResult("invalid")
        try:c.legacy_masks(n)
        except (ValueError,TypeError):return LinearResult("invalid")
        if previous is not None and c.before!=previous:return LinearResult("invalid")
        previous=c.after;total+=len(p.operations);size+=len(raw)
        if total>MAX_GATES or size>16_000_000:return LinearResult("unavailable")
    if total>max_work:return LinearResult("exhausted")
    used=0
    for p,c,raw in leaves:
        # Remaining zero is only possible for an empty leaf, which still
        # requires identity and verdict validation.
        r=replay(p,c,raw,max_work=max(1,max_work-used))
        used+=r.checked_steps
        if r.status!="valid":return LinearResult(r.status,checked_steps=used)
        if r.verdict!="PASS":return LinearResult("invalid",checked_steps=used)
    assert used==total
    p=ProgramIR(n,tuple(chain.from_iterable(p.operations for p,_,_ in leaves)))
    c=transition(name,before=leaves[0][1].before,after=leaves[-1][1].after)
    return LinearResult("valid",p,c,used)


@dataclass(frozen=True,slots=True)
class IncrementalResult:
    status:str
    program:ProgramIR|None=None
    claim:Claim|None=None
    logical_steps:int=0
    replayed_steps:int=0
    hits:int=0

class CompositionSession:
    """Only successful exact bytes from the current verifier are retained.
    No import/export, no sharing across sessions or versions.
    Logical budget charges full chain even on cache hit.
    """
    def __init__(self,cap=256,byte_cap=16_000_000):
        if type(cap) is not int or not 1<=cap<=256:raise ValueError("entry cap")
        if type(byte_cap) is not int or not 1<=byte_cap<=16_000_000:raise ValueError("byte cap")
        self._cap=cap;self._byte_cap=byte_cap;self._bytes=0;self._cache=OrderedDict()
    def clear(self):
        self._cache.clear();self._bytes=0
    def check(self,leaves,*,max_work=2_000_000):
        if type(max_work) is not int or not 1<=max_work<=2_000_000:raise ValueError("logical work")
        if type(leaves) is not tuple or not 1<=len(leaves)<=256:raise ValueError("bounded leaves")
        n=None;previous=None;total=0;size=0
        for item in leaves:
            if type(item) is not tuple or len(item)!=3:return IncrementalResult("invalid")
            p,c,raw=item
            if type(p) is not ProgramIR or type(c) is not Claim or c.domain!="transition" or type(raw) is not bytes:return IncrementalResult("invalid")
            if n is None:n=p.width
            if p.width!=n:return IncrementalResult("invalid")
            try:c.legacy_masks(n)
            except (ValueError,TypeError):return IncrementalResult("invalid")
            if previous is not None and previous!=c.before:return IncrementalResult("invalid")
            previous=c.after;total+=len(p.operations);size+=len(raw)
            if total>MAX_GATES or size>16_000_000:return IncrementalResult("unavailable")
        if total>max_work:return IncrementalResult("exhausted")
        logical=actual=hits=0
        for p,c,raw in leaves:
            # Exact canonical bytes, not digest alone; bounded serialized key.
            key=(p.to_json(),c,raw)
            count=len(p.operations)
            if key in self._cache:
                self._cache.move_to_end(key);hits+=1
            else:
                r=replay(p,c,raw,max_work=max(1,max_work-logical))
                actual+=r.checked_steps
                if r.status!="valid":return IncrementalResult(r.status,logical_steps=logical,replayed_steps=actual,hits=hits)
                if r.verdict!="PASS":return IncrementalResult("invalid",logical_steps=logical,replayed_steps=actual,hits=hits)
                assert r.checked_steps==count
                cost=len(key[0])+len(raw)+len(canonical(c.to_data()))+512
                if cost<=self._byte_cap:
                    while self._cache and (len(self._cache)>=self._cap or self._bytes+cost>self._byte_cap):
                        _,v=self._cache.popitem(last=False);self._bytes-=v
                    self._cache[key]=cost;self._bytes+=cost
            logical+=count
        assert logical==total
        program=ProgramIR(n,tuple(chain.from_iterable(p.operations for p,_,_ in leaves)))
        claim=transition("composed",before=leaves[0][1].before,after=leaves[-1][1].after)
        return IncrementalResult("valid",program,claim,logical,actual,hits)

