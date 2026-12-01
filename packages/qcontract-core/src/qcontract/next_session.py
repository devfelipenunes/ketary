"""Next-version candidate, explicit opt-in. Not a stable public interface.

An operational block is not a mathematical verdict. No implicit native
fallback. Portable replay covers only the admitted Clifford subset.
All cache state is local to a trusted process, not a security boundary.
Sessions are single-threaded; do not share across concurrent callers.
"""
from dataclasses import dataclass
from importlib.util import find_spec
from collections import defaultdict
from .models import ProgramIR,Observable,canonical
from .contracts import ContractIR,Claim
from .preview import verify, compile_checked, run_checked, Artifact
from .execution_policy import ExecutionPolicy, ExecutionUsage, execute
from .reference_backend import Result
from .sparse_backend import SparseResult
from .portable_report import _report_from_verdicts,check_report
from ._next_prepared import Prepared,prepared_verify,basis_worthwhile
from ._next_composition import CompositionSession,linear

@dataclass(frozen=True,slots=True)
class Outcome:
    name:str
    route:str
    verdict:str|None
    quota:int
    logical_work:int|None
    reason:str|None=None

@dataclass(frozen=True,slots=True)
class SessionReport:
    program_digest:str
    contract_digest:str
    max_work:int
    rows:tuple[Outcome,...]
    wide_evidence:bytes|None=None
    wide_evidence_status:str="unavailable"
    wide_contract_digest:str|None=None
    @property
    def portable_evidence_complete(self):
        return (self.wide_evidence is not None and self.wide_evidence_status=="valid"
                and self.wide_contract_digest==self.contract_digest
                and bool(self.rows) and all(r.route=="wide-clifford" for r in self.rows))
    @property
    def accepted(self):
        return bool(self.rows) and all(r.verdict=="PASS" for r in self.rows)
    def require(self, *, evidence: bool = False) -> "SessionReport":
        """Require established claims; optionally require complete portable replay.

        A blocked route is not a mathematical verdict. A valid partial
        certificate does not establish the full contract.
        """
        if type(evidence) is not bool:
            raise TypeError("evidence flag")
        if not self.accepted:
            problems = "; ".join(
                f"{row.name!r}={row.verdict or 'BLOCKED'} "
                f"[route={row.route}, quota={row.quota}]"
                + (f": {row.reason}" if row.reason else "")
                for row in self.rows if row.verdict != "PASS"
            )
            raise ValueError("contract not established: " + (problems or "no obligations"))
        if evidence and not self.portable_evidence_complete:
            raise ValueError("contract established, complete portable evidence unavailable")
        return self

    def summary(self):
        return canonical({"schema":"qcontract.next-session-summary/v1","program":self.program_digest,
            "contract":self.contract_digest,"max_work":self.max_work,"accepted":self.accepted,
            "rows":[{"name":r.name,"route":r.route,"verdict":r.verdict,"quota":r.quota,
                     "logical_work":r.logical_work,"reason":r.reason} for r in self.rows],
            "wide_evidence_status":self.wide_evidence_status,
            "wide_contract_digest":self.wide_contract_digest,
            "portable_evidence_complete":self.portable_evidence_complete,
            "scope":"summary only; native decisions have no portable certificate here"})

@dataclass(frozen=True,slots=True)
class VerifiedNumericalExecution:
    """Actual source-program execution following an accepted scoped report.

    No compilation or proof of the numerical result is implied. Native
    decisions do not acquire portable replay through this wrapper.
    """
    report: SessionReport
    result: Result | SparseResult
    usage: ExecutionUsage


class VerificationSession:
    def __init__(self,*,allow_native=False,cache_entries=256,cache_bytes=16_000_000):
        if type(allow_native) is not bool:raise TypeError("explicit native opt-in")
        self._allow_native=allow_native
        self._composition=CompositionSession(cap=cache_entries,byte_cap=cache_bytes)
        self._prepared=None
    def bind(self, plan: ContractIR, *, max_work: int = 2_000_000, evidence: bool = True) -> "ContractWorkflow":
        """Bind a frozen intent to the existing core-Clifford lifecycle."""
        return ContractWorkflow(self, plan, max_work, evidence)

    def execute_verified(self, program: ProgramIR, plan: ContractIR, *,
                         engine: str, require_portable: bool,
                         execution_policy: ExecutionPolicy,
                         max_work: int = 2_000_000) -> VerifiedNumericalExecution:
        """Reverify the same immutable source before numerical execution.

        Explicit engine and evidence policy are mandatory. No artifact
        compilation, fallback or reuse of an externally supplied report.
        Verification and numerical resource budgets remain separate.
        """
        if type(require_portable) is not bool:
            raise TypeError("explicit portable evidence policy")
        if type(execution_policy) is not ExecutionPolicy:
            raise TypeError("typed execution policy")
        report=self.evaluate(program,plan,engine=engine,evidence=require_portable,max_work=max_work)
        report.require(evidence=require_portable)
        if report.program_digest!=program.digest or report.contract_digest!=plan.digest:
            raise RuntimeError("verification identity mismatch")
        result,usage=execute(program,execution_policy)
        if result.program_digest!=report.program_digest:
            raise RuntimeError("execution identity mismatch")
        return VerifiedNumericalExecution(report,result,usage)

    def clear(self):
        self._prepared=None;self._composition.clear()
    def certify_transition(self, program: ProgramIR, claim: Claim, *, max_work: int = 2_000_000) -> tuple[ProgramIR, Claim, bytes]:
        """Produce and independently replay a bounded Clifford transition leaf.

        No admission of state-only claims, unavailable traces, or refutations.
        The composition boundary still checks leaf identities and total budget.
        """
        from .portable_clifford import produce, replay
        raw = produce(program, claim, max_work=max_work)
        if raw is None:
            raise ValueError("transition evidence unavailable within admitted scope or budget")
        checked = replay(program, claim, raw, max_work=max_work)
        if checked.status != "valid" or checked.verdict != "PASS":
            raise ValueError(f"transition not established: {checked.status}/{checked.verdict}")
        return program, claim, raw

    def compose(self,leaves,*,max_work=2_000_000,incremental=True):
        if type(incremental) is not bool:raise TypeError("incremental flag")
        return self._composition.check(leaves,max_work=max_work) if incremental else linear(leaves,max_work=max_work)
    def evaluate(self,program,plan,*,max_work=2_000_000,references=None,evidence=False,engine="auto"):
        if type(program) is not ProgramIR or type(plan) is not ContractIR or program.width!=plan.width:
            raise ValueError("matching program and contract")
        if type(max_work) is not int or not 1<=max_work<=2_000_000:raise ValueError("logical work")
        if type(evidence) is not bool:raise TypeError("evidence flag")
        if type(engine) is not str or engine not in ("auto","wide-clifford","native"):
            raise ValueError("unknown engine")
        q=max_work//len(plan.claims)
        clifford=all(o.gate not in ("t","tdg") for o in program.operations)
        groups=defaultdict(list);rows={}
        for c in plan.claims:
            wide=clifford and type(c) is Claim
            if engine=="wide-clifford":
                route="wide-clifford" if wide else "unsupported"
            elif engine=="native":
                route="native" if program.width<=64 else "unsupported"
            else:
                route="wide-clifford" if wide else ("native" if program.width<=64 else "unsupported")
            groups[route].append(c)
        raw=None;replay_status="unavailable";wide_digest=None
        program_digest=None
        for route,claims in groups.items():
            reason=None;status=None
            if route=="unsupported":status="UNSUPPORTED";reason="outside admitted profile"
            elif route=="native" and not self._allow_native:reason="native not authorized"
            elif route=="native" and find_spec("_qcontract_native_api") is None:reason="native dependency absent"
            elif q==0:status="INCONCLUSIVE";reason="zero quota"
            if reason is not None:
                for c in claims:rows[c.name]=Outcome(c.name,route,status,q,0 if status else None,reason)
                continue
            batch=ContractIR(plan.width,tuple(claims));budget=q*len(claims)
            if route=="wide-clifford":
                if self._prepared is None or self._prepared.program!=program:
                    self._prepared=Prepared(program,prepare_basis=basis_worthwhile(program,batch,q))
                elif self._prepared.basis is None and basis_worthwhile(program,batch,q):
                    self._prepared=Prepared(program,prepare_basis=True)
                result=prepared_verify(self._prepared,batch,max_work=budget)
                program_digest=self._prepared.digest
                if evidence:
                    raw=_report_from_verdicts(program,batch,result,max_work=budget)
                    checked=check_report(program,batch,raw)
                    if checked.status=="invalid":raise RuntimeError("invalid generated evidence")
                    for v,r in zip(result,checked.rows,strict=True):
                        if r.status=="valid" and r.verdict!=v.status:raise RuntimeError("replay mismatch")
                    replay_status=checked.status
                    wide_digest=batch.digest
            else:
                result=verify(program,batch,engine="native",max_work=budget,references=references)
            for c,v in zip(claims,result,strict=True):
                if c.name!=v.name or v.quota!=q:raise RuntimeError("route result mismatch")
                rows[c.name]=Outcome(c.name,route,v.status,q,v.logical_work)
        return SessionReport(program_digest or program.digest,plan.digest,max_work,tuple(rows[c.name] for c in plan.claims),raw,replay_status,wide_digest)


@dataclass(frozen=True, slots=True)
class Diagnostic:
    name: str
    status: str
    route: str
    quota: int
    logical_work: int | None
    domain: str | None
    expected_before: str | None
    observable: str | None
    computed_image: str | None
    replay_status: str
    reason: str

def _signed_label(o: Observable) -> str:
    return ("-" if o.sign else "+") + "".join(
        "IXZY"[((o.x >> i) & 1) + 2 * ((o.z >> i) & 1)]
        for i in reversed(range(o.width)))


@dataclass(frozen=True, slots=True)
class ContractWorkflow:
    """Core-Clifford lifecycle with one immutable intent.

    Each operation rechecks its actual inputs. Session reports are not
    authorization tokens. Evidence policy applies to source and target;
    logical quota applies per verification, not to the entire workflow.
    Numerical execution retains a separate explicit resource policy.
    """
    session: VerificationSession
    intent: ContractIR
    max_work: int = 2_000_000
    evidence: bool = True

    def __post_init__(self):
        if type(self.session) is not VerificationSession or type(self.intent) is not ContractIR:
            raise TypeError("typed session and frozen intent required")
        if type(self.max_work) is not int or not 1 <= self.max_work <= 2_000_000:
            raise ValueError("logical work")
        if type(self.evidence) is not bool:
            raise TypeError("evidence flag")

    def verify(self, program: ProgramIR) -> SessionReport:
        return self.session.evaluate(program, self.intent, max_work=self.max_work,
                                     engine="wide-clifford", evidence=self.evidence)

    def explain(self, program: ProgramIR) -> tuple[Diagnostic, ...]:
        """Explain actual verification; expose images only after valid replay.

        This explicitly requests evidence for diagnosis even in a verdict-only
        workflow. It does not change intent, accept a result, or infer the
        faulty gate. Unavailable evidence never fabricates a computed image.
        """
        import json
        report = self.session.evaluate(program, self.intent, max_work=self.max_work,
                                       engine="wide-clifford", evidence=True)
        images = {}
        replay_states = {}
        if report.wide_evidence is not None:
            wide_names = {r.name for r in report.rows if r.route == "wide-clifford"}
            wide_plan = ContractIR(self.intent.width, tuple(
                c for c in self.intent.claims if c.name in wide_names))
            checked = check_report(program, wide_plan, report.wide_evidence)
            if checked.status == "invalid":
                raise RuntimeError("invalid diagnostic evidence")
            payload = json.loads(report.wide_evidence)
            for row, checked_row in zip(payload["rows"], checked.rows, strict=True):
                replay_states[checked_row.name] = checked_row.status
                if checked_row.status == "valid":
                    images[checked_row.name] = Observable(program.width, *row["image"])
        diagnostics = []
        for claim, row in zip(self.intent.claims, report.rows, strict=True):
            status = row.verdict or "BLOCKED"
            typed = type(claim) is Claim
            image = images.get(row.name)
            reason = row.reason
            if reason is None:
                if status == "PASS":
                    reason = "property established in admitted ideal scope"
                elif status == "FAIL" and image is not None:
                    reason = ("computed conjugated observable differs from required input"
                              if claim.domain == "transition" else
                              "computed observable does not stabilize the zero input with eigenvalue +1")
                elif status == "FAIL":
                    reason = "property refuted; replayed image unavailable"
                elif status == "INCONCLUSIVE":
                    reason = "no verdict within logical quota"
                else:
                    reason = "outside admitted profile or operationally blocked"
            diagnostics.append(Diagnostic(
                row.name, status, row.route, row.quota, row.logical_work,
                claim.domain if typed else None,
                _signed_label(claim.before) if typed and claim.before is not None else None,
                _signed_label(claim.after) if typed else None,
                _signed_label(image) if image is not None else None,
                replay_states.get(row.name, "unavailable"), reason))
        return tuple(diagnostics)

    def compile(self, program: ProgramIR) -> Artifact:
        self.verify(program).require(evidence=self.evidence)
        artifact = compile_checked(program, self.intent, max_work=self.max_work)
        self.verify(artifact.program).require(evidence=self.evidence)
        return artifact

    def run(self, artifact: Artifact, *, execution_policy: ExecutionPolicy | None = None,
            report_usage: bool = False):
        if type(artifact) is not Artifact:
            raise TypeError("checked artifact required")
        if artifact.contract_digest != self.intent.digest:
            raise ValueError("contract identity mismatch")
        if execution_policy is not None and type(execution_policy) is not ExecutionPolicy:
            raise TypeError("typed execution policy required")
        if type(report_usage) is not bool:
            raise ValueError("report_usage flag")
        self.verify(artifact.source).require(evidence=self.evidence)
        self.verify(artifact.program).require(evidence=self.evidence)
        backend = "sparse" if execution_policy is None else execution_policy.backend
        return run_checked(artifact, self.intent, backend=backend,
                           max_work=self.max_work, execution_policy=execution_policy,
                           report_usage=report_usage)
