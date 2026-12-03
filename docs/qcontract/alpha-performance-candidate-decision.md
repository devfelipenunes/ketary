# Performance candidate decision and binary boundary follow-up

Reference Alpha main 73b6d2f38a6e743619a7c79f41ef3c7d13b97988.
Runtime candidates #808 and #809 qualified, retain their separate reviewed
PRs and merge order; neither is merged or released. #810–#813 are research
and diagnostics, not additions to the installed SDK. #813 exact head
fa1a8a6a5fc516c40d3a18b6b6856d13e4db458f: 18/18 parallel jobs and 7/7
workflows succeeded. New artifacts checked SHA/CRC and wheel identity.

| Front | Decision |
|---|---|
| P01/P02/P05/P07 | Accept #808/#809 as reviewed Alpha candidates; retain all byte/work/semantic gates |
| P03/P04 | Direct binary producer/reader qualified experimentally, not public codec; boundary review still required |
| P06 | Bounded queue research qualified, do not expose executor without lifecycle and active-cancellation policy |
| P08 | Keep O2; no consistent improvement from O3/Os |
| P09 | Report matched signed-image results with setup and vectorization; do not claim general superiority |
| P10 | Existing installed lifecycle qualified; dedicated interleaved timing still outstanding |

New follow-up tightens bridge metadata comparison to exact canonical bytes
(reject bool/int alias), and preserves reference checked_steps on a wrong
verdict. Adds deterministic bit mutations, random malformed input, exact
JSON diagnostic parity for trace mutations and wrong verdict, budget/cap,
unsupported gate and width boundary controls. No installed code changes.
A valid binary result requires replay; exhausted is not a valid result.
No claim of formal proof of codec equivalence or public schema stability.
No merge, release, or default policy change.
