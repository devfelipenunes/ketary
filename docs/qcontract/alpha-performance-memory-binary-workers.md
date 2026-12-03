# P03/P04/P06 research qualification

Parent #809 at 91da0bb50333eaa9d1a696fa2e04fbcf153032c9. No production
code changes. Local Python 3.13.5 pilot on qualified wheel
cbc8d37d5eb8feb53200d6d3ee8a4253c0830befd033c9ae03f966ccec83f667:
4 cells × 5 samples; 24 malformed binary controls. At 1024/4096:
canonical equality 12.035 ms / 5,106,484 bytes incremental traced peak;
iterencode equality 18.003 ms / 5,739 bytes (preexisting object/raw excluded).
JSON certificate 2,553,177 B, binary bridge 1,054,219 B; JSON replay
45.287 ms versus binary decode + JSON reconstruction + replay 58.790 ms.
32 requests, warmed 4-worker process pool 80.546 ms vs serial 176.721 ms
and 4 threads 187.560 ms. Local measurements not supported version and
not dedicated hardware. Binary bridge never accepted directly; no public
format or runtime executor. New CI tests both verdicts, odd width 129,
70 malformed/identity controls, distinct payloads and persistent
1/2/4/8/16 worker configurations. Record all regressions; no timing gates.
P03 memory tradeoff and P04 direct verification remain research.
P06 process lifecycle, platform behavior and cancellation need review
before exposing an API. No merge/release authorization.
