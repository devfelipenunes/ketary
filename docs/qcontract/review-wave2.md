# Review wave 2 — qualification and disposition

Baseline 4788a120a66ae9ddde7722c92cde482b0f47e42d after #848; no core change.

- #848 four workflows green after matrix-evidence rerun. 864 structured-T property cases: 72 PASS, 792 FAIL, zero disagreements with dense Qiskit oracle, four scope/budget checks. [Research run](https://github.com/devfelipenunes/ketary/actions/runs/47845019601).
- #809/#814/#817/#819 closed: exact heads ancestors of main, zero ahead. #823–829 closed: roadmap and six research-script blobs identical to main, former standalone workflows superseded by unified 12-lane workflow with same scripts and evidence upload. [Integrated qualification](https://github.com/devfelipenunes/ketary/actions/runs/47316075418). Branches and original artifacts retained. Remaining #807/#810–813/#815/#818 preserve unique research until file-level disposition; #832 remains active installed Beta candidate.
- #840: application portfolio script evaluates 12 named verification intents with positive and negative cases, independent ideal unitary or Pauli references, and explicit unsupported controls. Includes gate identities and small algorithm circuits; not 12 full independent algorithms. Check actual CI before reporting counts. Exact residual comparison is bounded; arbitrary non-Clifford equivalence remains unsupported.
- #841/#842: architecture and canonical docs smoke job checks installed dependency-free core, AST edges and strongly connected components, public exports, installed bytes, startup/import samples and guide identity. Static cycles are candidates for investigation, not automatically defects. No changes to runtime. Human first-use evaluation still open.
- #844: dedicated-host protocol remains blocked on an authorized machine; shared CI is not dedicated evidence.
- #845: first IBM job usage 2 seconds (run 47844725118), no new job. Remaining quota and explicit physical budget not confirmed; no new physical submission.
- #846: manuscript draft and source references strengthened; external reviewer and full reproducibility package still open.
