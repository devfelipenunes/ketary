# Independent review handoff — draft, no external review performed

Frozen candidate: 74c20302eeffe50aafb1b7c08872507cca4fe4ad; normalized wheel SHA256 fa61c323c3edf76599324abb2fb8226c601ac120d10c3145492f8c53ddf30dbe.
Last green research head before V01–V06: 219baebc7ff3c8f46cf95a814e999ee806409762; Lean run 46523079054; artifact 15428068044; verified ZIP SHA256 e56d366bc9aa3cae52091bc875eea93cefe85692817af0a786f956a3889743b0. Original 17 members; previous qualification-manifest.json refers to an earlier exact run and must not be reused for this ZIP.
New V01–V05 modules require their own green CI and artifact before acceptance.

## Review questions and acceptance gates
- Rebuild exact research commit in a clean environment, record Lean version, CI artifact hashes and command transcript. Inspect each axiom report; reject sorryAx and any undeclared extra assumption.
- V01: inspect generator multiplication and signed decoding separately from embedding; check unary spectator-zero assumption, CX distinct wire condition, arbitrary-width lift, replay ordering, negative trace cases. This is not the global generator-loop Python implementation.
- V02: check exact bracket/comma/natural-token grammar, empty and multirow lists; reject trailing tokens. Lexical decimal/ASCII parsing and full JSON objects remain outside proof.
- V03: reproduce the finite byte checks against the exact candidate wheel; distinguish canonical token proof from finite ASCII comparisons. No SHA-256 or authentication proof.
- V04: check acceptance hypotheses, identity, bounds, trace length and goal correspondence; independently challenge omitted parser and resource semantics.
- V05: verify exact local conjugation and factored spectator arguments, H scale; do not infer general entangled-operator or arbitrary tensor reindexing proof.
- V06: provide review identity, conflict-of-interest statement, independently chosen adversarial cases, findings by severity, reproducible evidence, explicit disposition. Reviewer must not be the author or author-operated agent. No approval until an external reviewer signs the report.

## Out of scope
Whole Python refinement, native execution, T/TDG, arbitrary matrix semantics, full JSON parser, cryptographic identity, hardware, external LLM study, dedicated performance. This is a draft research handoff, not a freeze decision. Keep candidate PR #652 untouched; benchmark and independent adversarial review remain architecture gates.
