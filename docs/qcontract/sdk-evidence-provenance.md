# Evidence provenance and isolated replay — candidate guidance

Scope: QContract ideal, static, admitted profiles. This guidance does not
change the SDK or its v1 report schemas. No external signature infrastructure
has been deployed.

## Trust boundaries

- Obtain ProgramIR, ContractIR, required references, candidate commit and
  wheel hashes from an independently trusted channel. A report supplied by
  an untrusted producer does not establish the intended input.
- SHA-256 binds canonical identities. It does not authenticate the party
  that supplied them. A valid replay establishes only the named obligations
  on the admitted mathematical model.
- A valid report can contain FAIL. Only a valid, complete, all-PASS report
  establishes the supplied obligations. Even that is not a reusable
  authorization token; BoundContract.run verifies the actual program.
- A replay budget is a ceiling, not an entitlement to wall-clock time.
  Checkpoint interval is an evidence encoding choice. A compatible report
  can replay with a different original interval if identity and work checks
  pass. This does not bypass a deployment authorization policy.
- A proof of the intended physical device, implementation correctness of
  the checker, algorithm completeness, source provenance or release signing
  is outside these claims.

## Reproducible handoff

1. Record immutable candidate commit, CI run/artifact IDs, wheel SHA-256,
   Python version, platform and checker source identity. Obtain the expected
   digests independently; a manifest in the same untrusted ZIP is not a
   signature.
2. Verify the wheel RECORD and expected wheel SHA-256. Use Python 3.12 in an
   isolated environment; install the verified core wheel with --no-index
   --no-deps, pip check. Keep model dependencies out of the verification
   environment.
3. Set an input-byte limit at the file/transport boundary before reading,
   bound process CPU/wall time and memory with a supervisor or container,
   and avoid network and ambient credentials during untrusted replay.
   SDK logical work caps do not enforce process memory or wall time.
4. Deserialize typed immutable inputs. Check the expected program, plan
   and references against independently obtained identities, and call
   replay_evidence. Preserve the result and report bytes; do not infer
   PASS from a valid status alone. Treat exceptions, timeout, partial,
   unsupported, invalid or exhausted as not established.
5. For negative controls, replace each identity individually, change a
   verdict, tamper with a checkpoint, and reduce the work budget. Confirm
   these never establish the substituted obligations. Restore original
   inputs and replay again.

## Optional release provenance gate

A future release may use signed, verifiable build attestations tied to
immutable source, wheel digests and a documented trusted identity. Before
choosing a signing method, test trust-root management, verification failure,
revocation/rotation, and reproducible offline installation. Do not embed a
signing secret or call ordinary SHA-256 metadata a signature. No signing
service, attestation or public release is implied by this candidate.
