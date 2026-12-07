# Five quality lanes — first evidence checkpoint

Scope #863–#867. Frozen Alpha wheel SHA-256 1295b9465324816e3130cc95ec43dbbc24b893eccad6a34cb8fbdfa157f15dcb. Runtime untouched. These checks are internal engineering evidence, not an independent assessment or release authorization.

## Independently inspected existing artifacts (2026-12-07)

Downloaded six GitHub archives and tested ZIP CRC. For the five research archives the computed archive SHA-256 matched review-artifact-availability.md; physical JSON SHA-256 80ccc6af5e93e264da3960648cdc9730a7249a71f9777b7c8eff0d85b01f1bbd matched the original evidence audit.

- 15989477633: 646 unique GHZ program identities, 356 PASS / 290 FAIL, 458 changed ideal states, 168 missed by single transition, zero missed by complete specification. Complete state verdict and ideal-state label agree in all rows. BV 60 distinct secrets, 256 detected output mutants.
- 16072100624: 864 structured-T rows, 72 PASS and 792 FAIL; the archived rows retain the expected verdict, not separate producer/replay fields. Original executable script compares all three.
- 16072507711: 24 cases, 12 named intents, 12 PASS / 12 FAIL; recorded verdict/oracle agreement.
- 15897930221: original 512-shot Bell record, raw counts recomputed in existing audit, no new physical execution.
- 16079306448: two-cell shared-runner matrix; portable verify medians 127.49 and 452.31 µs, prepared Stim medians 5.16 and 11.41 µs; different work, no speed superiority.
- 16090524680: canonical installed Linux archive, ZIP CRC passed, archive SHA-256 c1d48d6136986937939fb97a1cc1bb4a962c525bfe96390a97cb4f873a0b6c42 (computed). 230 pytest cases, 229 passed/1 skipped, seven CLI success commands and four negative exits; 0.498 seconds automated CLI sequence excludes install/human effort. Two separate offline environments transferred compact and mixed evidence, 4 controls each.

AST inspection of the installed core wheel: 39 modules, 132 non-function-local import edges, 139 total, no non-function-local cycle, one intentional lazy cycle authoring_pilot/contracts. Optional nonstdlib import roots restricted to bridge/_qcontract_native_api, qiskit_adapter/qiskit, reference_backend/numpy. These are static observations, not proof of all runtime paths.

## Parallel qualification

- #863: phase profiler records raw samples, p50/p95 and exclusive cProfile hotspots over four admitted cells up to 1024 wires / 64 claims; compare nonportable, portable, replay, digest, bind and export; shared CI diagnostic only. No optimization claim yet.
- #864/#867: installed AST boundaries and 12 root exports/7 CLI commands inventory, signature capture, import timing and current lazy-cycle exception; no runtime change. Method-level coverage, structural simplification decisions and independent reader evaluation remain.
- #865: execute original four offline research scripts and independently recompute row totals; preserve fresh versus historical evidence distinctions. Independent reviewer required.
- #866: automated installed ten-task first-use sequence including negative cases; no human participants or actual agent trials.
- Dedicated host and external reviewer/participants remain explicit gates. No new physical job. Results of the new workflow pending exact-head CI.
