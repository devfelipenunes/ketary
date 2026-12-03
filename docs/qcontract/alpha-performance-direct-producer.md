# P03/P04 direct producer and P09 matched batch extension

Parent #811 at ded6f5d18850f79acc92b9b058eb362681e7372d. Its 12-job
parallel matrix passed; keep that evidence intact. New candidate generates
the experimental binary directly using producer step, without JSON or a
list of Observable trace rows. Preallocate bounded payload and bind exact
canonical metadata. Test byte equality to existing bridge and use unchanged
full independent reader. Local Python 3.13 pilot (seed 812, 12 cells, five
samples, 46 controls) at width 1024/depth 4096 PASS: JSON end-to-end
70.860356 ms, bridge 77.103125 ms, direct 31.829726 ms; traced peaks
9416673, 9416657, 2372194 B respectively. FAIL 71.787212 vs 31.688564 ms.
No format promotion. Fresh consumer RSS uses only its actual input file.
P09 adds Qiskit PauliList vectorized and separate tableau-setup inclusive
routes; old per-Pauli loop does not establish advantage over vectorized Qiskit.
P08 keep O2: O3/Os passed regression but did not improve largest case.
P06 no public executor until lifecycle and bounded scheduling reviewed.
P10 installed core lifecycle evidence remains identical; macOS small case
regression requires dedicated paired replication. No release/merge.
