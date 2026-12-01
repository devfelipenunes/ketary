# P02 — unified Python identity rehearsal (not a release)

The qualified #657 wheels and imports remain the recommended local Alpha.
This isolated candidate stages a core-owned qcontract package and a private
_qcontract_native_api package. The compiled extension is unchanged.
Temporary distribution names are for experiments, not public registry names.

## Contract-first example in the proposed API

```python
from qcontract import Circuit, Observable, ContractIR, state_eigen, verify

intent = ContractIR(2, (
    state_eigen("X correlation", observable=Observable.from_label("XX")),
))
program = Circuit(2).h(0).cx(0, 1).snapshot()
assert verify(program, intent)[0].status == "PASS"
mutant = Circuit(2).h(0).cx(0, 1).z(0).snapshot()
assert verify(mutant, intent)[0].status == "FAIL"
assert verify(program, intent, max_work=1)[0].status == "INCONCLUSIVE"
```

Use the core alone by default. Explicit native verification requires the
reviewed matching private facade and compiled extension. Unsupported or
inconclusive results never constitute proof. No public install command yet.

## Qualification / rollback

R04: run the relocated native through the public core API and compare ten
typed-domain reports to the unchanged installed baseline. R05: repeat all
25 application preparations and compare the complete 157-case report, not
just verdict counts. This is preparation parity, not full authoring migration.
R06: validate RECORD hashes and sizes, uninstall/reinstall core and native
independently, recheck core-only behavior and the absent-native error.
R07: see [acceptance crosswalk](product-acceptance-crosswalk.md).
R08: update docs and build artifacts only after all migrated gates pass.
Keep exact previous wheels and manifests; uninstall the experimental
distributions in their disposable venv, not in an unrelated project.
No cross-install of old and proposed owners of qcontract.
No public upload, alias, version promise, or main promotion.

The three-platform initial core rehearsal passed on #659 head 8789d23.
The expanded native execution and lifecycle gate is not yet qualified.
