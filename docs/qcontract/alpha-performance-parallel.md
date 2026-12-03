# Parallel P03–P10 research, no runtime promotion

Parent #810. Core wheel frozen at #809 (cbc8d37d5eb8feb53200d6d3ee8a4253c0830befd033c9ae03f966ccec83f667).
Separate CI jobs for memory/direct codec, persistent worker recovery, matched
Stim/Qiskit and QCEC tasks, complete installed SDK verification lifecycle,
and native Lean C compilation O2 versus O3/Os on the same host. No change
to installed API or wire formats. New binary metadata has an experimental
magic; a verdict remains independently checked, not a signature. Work cap
checked before replay, like JSON; not identical codec semantics on malformed
budget-exhausted messages. RSS diagnostic high water retains both prepared
representations and is not peak live allocation. Local Python 3.13 pilot:
10 cases PASS/FAIL, 80 controls, 5 pairs per case, width1024/4096 PASS
41.995696 ms JSON vs 22.869785 ms direct; tracemalloc 6834754 vs 1297378 B.
64/1000 PASS direct slightly slower (4.680568 vs 4.574919 ms).
No dedicated-host or general speedup claim. The lifecycle comparison uses
separate installed runs and identical program/contract/evidence identities,
not interleaved timing. No wider admission, merge or release. P08 pinned
research source 230b892b4ea757086b27a3769e4bcd1a39d1a466; no Lean in Alpha.
