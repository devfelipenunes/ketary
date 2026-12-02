"""Experimental finite-gate variational authoring, no new IR or verifier.

Rotation errors are numerical estimates of phase-insensitive unitary
distance, NOT portable mathematical certificates. Every returned circuit
contains only existing gates. Search limits and misses are explicit.
"""
from dataclasses import dataclass
from collections import OrderedDict
import itertools
import math
import random
from typing import Callable
from .models import Operation, ProgramIR, width_check, wire_check
from .authoring_pilot import Circuit
from .execution_policy import ExecutionPolicy, execute

def _number(x):
    if type(x) not in (int,float) or not math.isfinite(x):
        raise ValueError("finite real number required")
    return float(x)

def _bound(x, low, high):
    if type(x) is not int or not low <= x <= high:
        raise ValueError("search limit")
    return x

def _mul(a,b):
    w,x,y,z=a;v,i,j,k=b
    return (w*v-x*i-y*j-z*k,w*i+x*v+y*k-z*j,w*j-x*k+y*v+z*i,w*k+x*j-y*i+z*v)

def _canonical(q):
    w,x,y,z=q
    n=math.sqrt(sum((w*w,x*x,y*y,z*z)))
    w,x,y,z=w/n,x/n,y/n,z/n
    q=(w,x,y,z)
    first=w if abs(w)>1e-12 else x if abs(x)>1e-12 else y if abs(y)>1e-12 else z
    return (-w,-x,-y,-z) if first<0 else q

def _distance(a,b):
    # Chordal distance on SU(2) modulo the two choices of global sign.
    # For SU(2) this equals the minimum operator-norm distance over phase.
    w,x,y,z=a;v,i,j,k=b
    # Keep the same square, summation order and sqrt rounding as the
    # exhaustive reference; only remove generator/zip allocation.
    return math.sqrt(min(sum(((w-v)**2,(x-i)**2,(y-j)**2,(z-k)**2)),
                         sum(((w+v)**2,(x+i)**2,(y+j)**2,(z+k)**2))))

# A bounding-box tree over the actual stored quaternions, not an
# approximation to the library or a new gate synthesis algorithm.
def _build_index(entries):
    columns=tuple(zip(*(p for p,_ in entries)))
    bounds=tuple((min(column),max(column)) for column in columns)
    if len(entries)<=32:
        return bounds,tuple(entries),None,None
    axis=max(range(4),key=lambda i:bounds[i][1]-bounds[i][0])
    ordered=sorted(entries,key=lambda row:row[0][axis])
    mid=len(ordered)//2
    return bounds,None,_build_index(ordered[:mid]),_build_index(ordered[mid:])

def _box_distance(bounds,target):
    # Each component is a lower bound on its corresponding distance to
    # any point in the box. Consider both global signs of the quaternion.
    def lower(sign):
        gaps=[]
        for (lo,hi),v in zip(bounds,target):
            v*=sign
            gaps.append(lo-v if v<lo else v-hi if v>hi else 0.)
        return math.sqrt(sum(g*g for g in gaps))
    return min(lower(1),lower(-1))

def _nearest_index(root,target):
    best=(math.inf,0,());examined=0
    def visit(node,bound):
        nonlocal best,examined
        # Conservative slack for roundoff on bounded unit quaternions.
        # Never discard equal-distance candidates: length and word
        # still participate in the original deterministic tie break.
        if bound>best[0]+1e-12:return
        bounds,entries,left,right=node
        if entries is not None:
            for p,w in entries:
                examined+=1
                key=(_distance(p,target),len(w),w)
                if key<best:best=key
            return
        a=_box_distance(left[0],target);b=_box_distance(right[0],target)
        if a<=b:
            visit(left,a);visit(right,b)
        else:
            visit(right,b);visit(left,a)
    visit(root,_box_distance(root[0],target))
    return best,examined

def _shortest_admitted(root, entries, target, tolerance):
    """Shortest stored word inside the numerical radius; deterministic ties."""
    best=None
    def scan(rows):
        nonlocal best
        for p,w in rows:
            if best is not None and len(w)>best[0]:continue
            error=_distance(p,target)
            if error<=tolerance:
                key=(len(w),error,w)
                if best is None or key<best:best=key
    def visit(node):
        bounds,rows,left,right=node
        if _box_distance(bounds,target)>tolerance+1e-12:return
        if rows is not None:scan(rows)
        else:visit(left);visit(right)
    if root is None:scan(entries)
    else:visit(root)
    return best

_h=math.sqrt(.5)
_GENERATORS=(("h",(0.,_h,0.,_h)),("s",(_h,0.,0.,_h)),("sdg",(_h,0.,0.,-_h)),
             ("t",(math.cos(math.pi/8),0.,0.,math.sin(math.pi/8))),
             ("tdg",(math.cos(math.pi/8),0.,0.,-math.sin(math.pi/8))),
             ("x",(0.,1.,0.,0.)),("z",(0.,0.,0.,1.)))

@dataclass(frozen=True,slots=True)
class RotationApproximation:
    axis: str
    angle: float
    tolerance: float
    program: ProgramIR
    estimated_error: float
    states_examined: int
    within_tolerance: bool
    def require(self)->"RotationApproximation":
        if not self.within_tolerance:
            raise ValueError(f"rotation tolerance not reached: {self.estimated_error:.6g}")
        return self

class RotationLibrary:
    """Bounded reusable numerical search library; no global cache.

    Search uses approximate quaternion deduplication. The index preserves
    the numerical exhaustive choice; states_examined denotes the logical
    library population (also for cached queries), not physical leaf visits.
     A miss does not prove
    that no solution exists. The opt-in bounded_shortest strategy searches up to
    128 fixed prefixes of the indexed library and suffix matches, capped at
    48 gates; states_examined still denotes library population, not probes.
    It may miss tighter tolerances and is not a proof. Controlled use of a phase-insensitive result
    is NOT supported by this approximation.
    """
    def __init__(self, *, max_depth:int=18,max_states:int=32768):
        self.max_depth=_bound(max_depth,0,24)
        self.max_states=_bound(max_states,1,100000)
        identity=(1.,0.,0.,0.)
        entries=[(identity,())];seen={identity};front=entries[:]
        for _ in range(self.max_depth):
            nxt=[]
            for q,word in front:
                for name,rotation in _GENERATORS:
                    p=_canonical(_mul(rotation,q));w0,x0,y0,z0=p
                    key=(round(w0,10),round(x0,10),round(y0,10),round(z0,10))
                    if key in seen:continue
                    if len(entries)>=self.max_states:break
                    seen.add(key);item=(p,word+(name,));entries.append(item);nxt.append(item)
                if len(entries)>=self.max_states:break
            if not nxt or len(entries)>=self.max_states:break
            front=nxt
        self._entries=tuple(entries)
        self._index=_build_index(self._entries) if len(self._entries)>=512 else None
        self._nearest_cache=OrderedDict()  # local, bounded to 256 exact targets

    @property
    def size(self)->int:return len(self._entries)

    def synthesize(self,axis:str,angle:float,*,tolerance:float=.05,strategy:str="nearest")->RotationApproximation:
        if type(strategy) is not str or strategy not in ("nearest","shortest","bounded_shortest"):raise ValueError("rotation strategy")
        if type(axis) is not str or axis not in ("x","y","z"):raise ValueError("rotation axis")
        angle=_number(angle);tol=_number(tolerance)
        if not 0<tol<=1:raise ValueError("tolerance must be in (0,1]")
        a=math.remainder(angle,2*math.pi)/2
        q=[math.cos(a),0.,0.,0.];q["xyz".index(axis)+1]=math.sin(a)
        target=tuple(q)
        # Cache the nearest choice, not its tolerance or acceptance. Exact
        # target keys avoid merging nearby angles across a decision boundary.
        cached=self._nearest_cache.get(target)
        if cached is None:
            if self._index is None:
                error,_,word=min((_distance(p,target),len(w),w) for p,w in self._entries)
            else:
                (error,_,word),_examined=_nearest_index(self._index,target)
            program=ProgramIR(1,tuple(Operation(g,(0,)) for g in word))
            self._nearest_cache[target]=(error,program)
            if len(self._nearest_cache)>256:self._nearest_cache.popitem(last=False)
        else:
            error,program=cached
            self._nearest_cache.move_to_end(target)
        if strategy=="shortest" and error<=tol:
            best=_shortest_admitted(self._index,self._entries,target,tol)
            if best is None:raise RuntimeError("admitted nearest missing from radius search")
            _,error,word=best
            program=ProgramIR(1,tuple(Operation(g,(0,)) for g in word))
        if strategy=="bounded_shortest":
            # At most 128 deterministic prefixes, each matched against the
            # existing bounded library. No claim of globally shortest word.
            # Retain the single-library incumbent, even on a tolerance miss.
            base=(len(program.operations),error,tuple(o.gate for o in program.operations))
            admitted=base if error<=tol else None
            nearest=(error,base[0],base[2])
            if self._index is not None:
                if not hasattr(self,"_prefix_rows"):
                    self._prefix_rows=(self._entries[0],*random.Random(411).sample(
                        self._entries[1:],min(127,len(self._entries)-1)))
                    self._quaternions_by_word={w:q for q,w in self._entries}
                for prefix,word in self._prefix_rows:
                    inv=(prefix[0],-prefix[1],-prefix[2],-prefix[3])
                    (_,_,suffix),_=_nearest_index(self._index,_canonical(_mul(target,inv)))
                    candidate=word+suffix
                    if len(candidate)>48:continue
                    distance=_distance(_canonical(_mul(self._quaternions_by_word[suffix],prefix)),target)
                    key=(len(candidate),distance,candidate)
                    if distance<=tol and (admitted is None or key<admitted):admitted=key
                    near=(distance,len(candidate),candidate)
                    if near<nearest:nearest=near
            if admitted is None:error,_,word=nearest
            else:_,error,word=admitted
            program=ProgramIR(1,tuple(Operation(g,(0,)) for g in word))
        return RotationApproximation(axis,angle,tol,program,error,len(self._entries),error<=tol)

@dataclass(frozen=True,slots=True)
class Rotation:
    axis:str
    wire:int
    parameter:int
    def __post_init__(self):
        if type(self.axis) is not str or self.axis not in ("x","y","z"):raise ValueError("axis")
        _bound(self.wire,0,1023);_bound(self.parameter,0,63)

@dataclass(frozen=True,slots=True)
class BoundProgram:
    program:ProgramIR
    approximations:tuple[RotationApproximation,...]
    @property
    def estimated_error_bound(self)->float:
        # Sum of phase-insensitive gate distances by telescoping; numerical
        # estimates, not interval-certified upper bounds.
        return min(2.,sum(r.estimated_error for r in self.approximations))

@dataclass(frozen=True,slots=True)
class ParameterizedCircuit:
    width:int
    parameters:int
    operations:tuple[Operation|Rotation,...]
    def __post_init__(self):
        width_check(self.width);_bound(self.parameters,1,64)
        if type(self.operations) is not tuple or len(self.operations)>4096:raise ValueError("template size")
        for op in self.operations:
            if type(op) is Operation:
                for w in op.wires:wire_check(w,self.width)
            elif type(op) is Rotation:
                wire_check(op.wire,self.width)
                if op.parameter>=self.parameters:raise ValueError("parameter index")
            else:raise TypeError("Operation or Rotation required")
    def bind(self,values,library:RotationLibrary,*,tolerance:float=.05,strategy:str="nearest")->BoundProgram:
        if type(strategy) is not str or strategy not in ("nearest","shortest","bounded_shortest"):raise ValueError("rotation strategy")
        if type(library) is not RotationLibrary:raise TypeError("RotationLibrary required")
        values=tuple(_number(x) for x in values)
        if len(values)!=self.parameters:raise ValueError("parameter count")
        c=Circuit(self.width);reports=[];cache={}
        for op in self.operations:
            if type(op) is Operation:c.append(op.gate,*op.wires)
            else:
                key=(op.axis,op.parameter)
                if key not in cache:cache[key]=library.synthesize(op.axis,values[op.parameter],tolerance=tolerance,strategy=strategy).require()
                r=cache[key];c.extend(r.program,wires=(op.wire,));reports.append(r)
        return BoundProgram(c.snapshot(),tuple(reports))

@dataclass(frozen=True,slots=True)
class GridResult:
    parameters:tuple[int,...]
    loss:float
    evaluations:int
    complete:bool
    trace:tuple[tuple[tuple[int,...],float],...]

def minimize_grid(score:Callable[[tuple[int,...]],float],dimensions:int,*,levels:int=8,max_evaluations:int=4096,seed:int=42)->GridResult:
    """Deterministic joint search on a finite grid; exact enumeration when affordable.

    For truncated searches the result is best observed, not a global optimum.
    Objective exceptions propagate; no hidden fallback or failed-point masking.
    """
    _bound(dimensions,1,64);_bound(levels,2,64);_bound(max_evaluations,1,100000)
    if type(seed) is not int:raise ValueError("integer search seed")
    total=levels**dimensions;trace=[]
    if total<=max_evaluations:
        points=itertools.product(range(levels),repeat=dimensions)
    else:
        # Floyd sampling without replacement over arbitrary-size integer grid;
        # always include zero. Every coordinate can vary, even on a tiny budget.
        rng=random.Random(seed);count=max_evaluations-1;chosen=set()
        for j in range(total-1-count,total-1):
            t=rng.randrange(j+1);chosen.add(j if t in chosen else t)
        def decode(index):
            p=[]
            for _ in range(dimensions):index,k=divmod(index,levels);p.append(k)
            return tuple(reversed(p))
        points=itertools.chain([(0,)*dimensions],(decode(i+1) for i in sorted(chosen)))
    for p in points:
        trace.append((p,_number(float(score(p)))))
    p,loss=min(trace,key=lambda row:(row[1],row[0]))
    return GridResult(p,loss,len(trace),len(trace)==total,tuple(trace))

def numerical_objective(template:ParameterizedCircuit,library:RotationLibrary,score:Callable,*,policy:ExecutionPolicy=ExecutionPolicy(),tolerance:float=.05,strategy:str="nearest"):
    """Return a plain scalar callback for SciPy or other classical optimizers.

    No SciPy dependency, implicit proof or automatic retry. A missing
    approximation or execution budget propagates; optimize a discontinuous
    objective with an appropriate derivative-free algorithm.
    """
    if type(template) is not ParameterizedCircuit or type(policy) is not ExecutionPolicy or type(library) is not RotationLibrary:
        raise TypeError("typed template, library and execution policy required")
    def objective(values):
        # SciPy supplies NumPy scalars; convert real scalar values explicitly.
        bound=template.bind(tuple(float(x) for x in values),library,tolerance=tolerance,strategy=strategy)
        state,usage=execute(bound.program,policy)
        return _number(float(score(state)))
    return objective


def minimize_adaptive_grid(score:Callable[[tuple[int,...]],float],dimensions:int,*,levels:int=8,max_evaluations:int=4096,seed:int=42)->GridResult:
    """Opt-in bounded multivariate search. Not guaranteed better than uniform.

    Half of the budget seeds a uniform search; the rest explores joint
    neighborhoods of up to eight incumbents. Exact enumeration when affordable.
    Restricted to eight dimensions to bound neighborhood generation. No
    duplicate evaluations, implicit retries or suppressed exceptions.
    """
    _bound(dimensions,1,8);_bound(levels,2,64);_bound(max_evaluations,1,100000)
    if type(seed) is not int:raise ValueError("integer search seed")
    total=levels**dimensions
    if total<=max_evaluations:return minimize_grid(score,dimensions,levels=levels,max_evaluations=max_evaluations,seed=seed)
    initial=minimize_grid(score,dimensions,levels=levels,max_evaluations=max(1,max_evaluations//2),seed=seed)
    seen=dict(initial.trace);rng=random.Random(seed+104729)
    fallback=itertools.product(range(levels),repeat=dimensions)
    while len(seen)<max_evaluations:
        elite=sorted(seen.items(),key=lambda row:(row[1],row[0]))[:8]
        neighbors=set()
        for p,_ in elite:
            for i in range(dimensions):
                for delta in (1,-1,2,-2,4,-4):
                    q=list(p);q[i]=(q[i]+delta)%levels;neighbors.add(tuple(q))
            for i,j in itertools.combinations(range(dimensions),2):
                for di,dj in itertools.product((-1,1),repeat=2):
                    q=list(p);q[i]=(q[i]+di)%levels;q[j]=(q[j]+dj)%levels;neighbors.add(tuple(q))
        points=sorted(neighbors-seen.keys());rng.shuffle(points)
        take=min(max(1,max_evaluations//8),max_evaluations-len(seen))
        selected=points[:take]
        if not selected:
            # Never materialize the whole grid. At most len(seen)+1
            # unsuccessful fallback visits before finding a new point.
            for p in fallback:
                if p not in seen:
                    selected=[p];break
        if not selected:raise RuntimeError("search exhausted before budget")
        for p in selected:seen[p]=_number(float(score(p)))
    p,loss=min(seen.items(),key=lambda row:(row[1],row[0]))
    return GridResult(p,loss,len(seen),len(seen)==total,tuple(seen.items()))

@dataclass(frozen=True,slots=True)
class VariationalResult:
    search: GridResult
    values: tuple[float,...]
    bound: BoundProgram

def optimize_variational(template:ParameterizedCircuit,library:RotationLibrary,angles,score:Callable,*,policy:ExecutionPolicy,tolerance:float=.05,synthesis:str="nearest",search:str="uniform",max_evaluations:int=4096,seed:int=42)->VariationalResult:
    """Numerical optimization of a finite angle set with explicit budgets.

    Return the actual selected ProgramIR and approximation records. This is
    not verification: use the existing session API on bound.program with
    the original mathematical intent and explicit evidence policy. The
    execution policy is per objective evaluation, not an aggregate budget.
    """
    if type(template) is not ParameterizedCircuit or type(library) is not RotationLibrary or type(policy) is not ExecutionPolicy:
        raise TypeError("typed template, library and execution policy required")
    if type(search) is not str or search not in ("uniform","adaptive"):raise ValueError("search strategy")
    if type(synthesis) is not str or synthesis not in ("nearest","shortest","bounded_shortest"):raise ValueError("rotation strategy")
    # Bounded input consumption even if the caller passes an infinite iterator.
    values=tuple(_number(x) for x in itertools.islice(iter(angles),65))
    _bound(len(values),2,64)
    if len(set(values))!=len(values):raise ValueError("duplicate angles")
    objective=numerical_objective(template,library,score,policy=policy,tolerance=tolerance,strategy=synthesis)
    run=minimize_grid if search=="uniform" else minimize_adaptive_grid
    grid=run(lambda p:objective(tuple(values[i] for i in p)),template.parameters,levels=len(values),max_evaluations=max_evaluations,seed=seed)
    best=tuple(values[i] for i in grid.parameters)
    bound=template.bind(best,library,tolerance=tolerance,strategy=synthesis)
    return VariationalResult(grid,best,bound)


@dataclass(frozen=True,slots=True)
class BudgetedVariationalResult:
    result: VariationalResult
    work: int
    max_total_work: int
    stop_reason: str

def optimize_variational_budgeted(template:ParameterizedCircuit,library:RotationLibrary,angles,score:Callable,*,policy:ExecutionPolicy,max_total_work:int,tolerance:float=.05,synthesis:str="nearest",search:str="uniform",max_evaluations:int=4096,seed:int=42)->BudgetedVariationalResult:
    """Experimental dense-only aggregate logical execution budget.

    Count reserved amplitude visits exactly before each numerical execution.
    Stop at the first candidate that would exceed the total; preserve only
    evaluated candidates, never mark an incomplete grid complete. Sparse
    policies are explicitly unsupported here because their logical work is
    state-dependent. Per-evaluation errors, tolerance misses and score
    exceptions propagate. The budget excludes synthesis and classical scoring.
    """
    from .sparse_backend import ResourceLimit
    from .reference_backend import MAX_WIDTH
    if type(template) is not ParameterizedCircuit or type(library) is not RotationLibrary or type(policy) is not ExecutionPolicy:
        raise TypeError("typed template, library and execution policy required")
    if policy.backend!="dense":raise ValueError("aggregate budget requires explicit dense execution policy")
    if template.width>MAX_WIDTH or 1<<template.width>policy.max_support:raise ResourceLimit("dense execution support")
    _bound(max_total_work,1,400_000_000_000)
    if type(search) is not str or search not in ("uniform","adaptive"):raise ValueError("search strategy")
    if type(synthesis) is not str or synthesis not in ("nearest","shortest","bounded_shortest"):raise ValueError("rotation strategy")
    values=tuple(_number(x) for x in itertools.islice(iter(angles),65))
    _bound(len(values),2,64)
    if len(set(values))!=len(values):raise ValueError("duplicate angles")
    run=minimize_grid if search=="uniform" else minimize_adaptive_grid
    work=0;trace=[];incumbent=None;best_bound=None
    class _AggregateStop(Exception):pass
    def objective(p):
        nonlocal work,incumbent,best_bound
        bound=template.bind(tuple(values[i] for i in p),library,tolerance=tolerance,strategy=synthesis)
        cost=len(bound.program.operations)*(1<<bound.program.width)
        if cost>policy.max_work:raise ResourceLimit("dense per-evaluation work budget")
        if cost>max_total_work-work:raise _AggregateStop()
        state,usage=execute(bound.program,policy)
        if usage.work!=cost or usage.work_unit!="reserved-amplitude-visits":raise RuntimeError("dense usage identity mismatch")
        work+=usage.work
        loss=_number(float(score(state)))
        trace.append((p,loss))
        key=(loss,p)
        if incumbent is None or key<incumbent:incumbent=key;best_bound=bound
        return loss
    try:
        grid=run(objective,template.parameters,levels=len(values),max_evaluations=max_evaluations,seed=seed)
    except _AggregateStop:
        if incumbent is None:raise ResourceLimit("aggregate work budget admits no candidate") from None
        loss,p=incumbent
        grid=GridResult(p,loss,len(trace),False,tuple(trace))
        stop="aggregate_work"
    else:
        stop="complete_grid" if grid.complete else "evaluation_limit"
    if incumbent!=(grid.loss,grid.parameters) or best_bound is None:raise RuntimeError("incumbent identity mismatch")
    result=VariationalResult(grid,tuple(values[i] for i in grid.parameters),best_bound)
    return BudgetedVariationalResult(result,work,max_total_work,stop)
