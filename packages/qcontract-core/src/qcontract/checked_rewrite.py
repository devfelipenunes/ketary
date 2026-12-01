"""Scoped exact inverse cancellation with deterministic replay.

The trace checker uses only admitted gate inverse identities. It is not
a formal proof of concrete gate semantics, nor a general compiler.
"""
from dataclasses import dataclass
from .models import ProgramIR, Operation

INVERSE={"h":"h","x":"x","z":"z","cx":"cx","s":"sdg","sdg":"s","t":"tdg","tdg":"t"}

@dataclass(frozen=True,slots=True)
class RewriteEvidence:
    source_digest:str
    target_digest:str
    removed:tuple[tuple[int,int],...]

def inverse_pair(a,b):
    return a.wires==b.wires and INVERSE[a.gate]==b.gate

def compile_cancel(program):
    if type(program) is not ProgramIR:raise TypeError("ProgramIR")
    stack=[]; removed=[]
    for i,op in enumerate(program.operations):
        if stack and inverse_pair(program.operations[stack[-1]],op):
            removed.append((stack.pop(),i))
        else:stack.append(i)
    out=ProgramIR(program.width,tuple(program.operations[i] for i in stack))
    return out,RewriteEvidence(program.digest,out.digest,tuple(removed))

def replay(source,target,evidence,*,max_work=200_000):
    """valid / invalid / exhausted, no partial acceptance."""
    if type(source) is not ProgramIR or type(target) is not ProgramIR or type(evidence) is not RewriteEvidence:
        raise TypeError("typed inputs")
    if type(max_work) is not int or not 1<=max_work<=200_000:
        raise ValueError("work")
    if source.width!=target.width or evidence.source_digest!=source.digest or evidence.target_digest!=target.digest:
        return "invalid"
    n=len(source.operations)
    if type(evidence.removed) is not tuple or len(evidence.removed)>n//2:
        return "invalid"
    if n+len(evidence.removed)>max_work:return "exhausted"
    # Independent adjacency check using linked source indices.
    prev=list(range(-1,n-1)); nxt=list(range(1,n+1)); alive=[True]*n
    for pair in evidence.removed:
        if type(pair) is not tuple or len(pair)!=2:return "invalid"
        a,b=pair
        if any(type(i) is not int or not 0<=i<n for i in pair):return "invalid"
        if not alive[a] or not alive[b] or nxt[a]!=b:return "invalid"
        # Spell out inverse identities separately from the producer mapping.
        x,y=source.operations[a],source.operations[b]
        if x.wires!=y.wires:return "invalid"
        if not ((x.gate==y.gate and x.gate in ("h","x","z","cx"))
                or (x.gate,y.gate) in (("s","sdg"),("sdg","s"),("t","tdg"),("tdg","t"))):
            return "invalid"
        left,right=prev[a],nxt[b]
        if left>=0:nxt[left]=right
        if right<n:prev[right]=left
        alive[a]=alive[b]=False
    actual=tuple(op for i,op in enumerate(source.operations) if alive[i])
    return "valid" if actual==target.operations else "invalid"
