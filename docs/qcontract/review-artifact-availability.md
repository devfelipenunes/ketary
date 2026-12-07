# Evidence archive availability audit — 2026-12-07

Read-only GitHub Actions artifact metadata inspected after #858 and #859 integration. All selected artifacts returned expired=false at the time of the query. These SHA-256 values are **GitHub archive metadata**, not independently computed hashes of downloaded ZIP contents. Availability is time-limited; authenticated access may be necessary. No external auditor approval is implied.

| Evidence | Run | Artifact | GitHub archive digest (SHA-256) |
|---|---:|---:|---|
| Physical Bell | 47439751648 | 15897930221 | 71d09e2dd9c3dd679074d29bcc12d7d6ddd1cd79bd69816e5b4127bf310cb762 |
| GHZ/BV defects | 47654001109 | 15989477633 | b972eef1bf2ef1682ef3a7a30ab1cceef713838f7e255101cdb46dc3562b4573 |
| Structured T | 47845019601 | 16072100624 | 45f2e3889f93bfe3d5fe47d273908b534479cf6d5094616e2c21f952e72b277d |
| Semantic portfolio | 47850432255 | 16072507711 | 52c448e9ee3dfbac5784dca12a27ab3e0bdcf75ad44297653318a7d9dce003f2 |
| Architecture | 47850432255 | 16073587005 | af6291e60dab5148cd83dd23c24cce52c6a5625ad501705e738c771ccf23cc27 |
| Benchmark smoke | 47854724868 | 16076301061 | 9689989a6d071f3f6ab73d830bede42604fe561d10d730a785986bcd4aeea3ea |
| Beta.2 Linux | 47856070537 | 16074818418 | 52587eded99d675589724ba902999de64fe24beaa1237c19d37f11f2a417a5da |
| Beta.2 Windows | 47856070537 | 16075523173 | c65dd7bb1c08a6647d424217e2d890bf40ac6e3639028663a89567a225e29cd4 |
| Beta.2 macOS | 47856070537 | 16076221774 | f430b490707efbac012751be0af4c5b2e16c52a36d984b0e1847c39101b16d8a |
| Replication preflight | 47861906426 | 16079621737 | 66a1c15bfbe0ae54863877af5379cadae0f585a8459c152a2d052e6ce7572633 |
| Matrix smoke | 47861906426 | 16079306448 | ac94c8f4e22af668065da30fd691b82dec9cce6ac2068a02e00b36855d513472 |
| Recovery Linux | 47874027179 | 16084197875 | 2e81e8204354151926d7473983d3618d52464e0d9120eba7ed2e6ab586aab2a3 |
| Recovery Windows | 47874027179 | 16085330896 | 47578bd986b783b07313d1661281b445acd9e7b497f674ed3f317149ccb9fdf4 |
| Recovery macOS | 47874027179 | 16083502794 | f8ff796d808e07e4c0825ef7b129393c522e96b06cf595724b66c4a2891671fe |

Use the repository Actions run/artifact page or authenticated GitHub artifact API to obtain archives and independently verify bytes. Verify contained payloads against any separate file-level hashes; do not confuse archive and wheel or JSON hashes. A missing or expired archive requires reproduction at the exact source in review-evidence-index.md, not a replacement run silently relabeled as original evidence.

The Alpha source remains frozen; #858 manuscript and #859 local recovery are integrated. Neither establishes public distribution approval or independent human evaluation.
