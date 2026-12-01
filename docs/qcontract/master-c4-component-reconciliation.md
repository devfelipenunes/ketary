# Master C4 — component reconciliation and native binary import audit

Read-only local inspection (Python 3.13 for metadata audit only; packaging, readelf, llvm-objdump, objdump; no SDK or native binary execution). The installed reports describe CPython 3.12 and frozen #674 wheels; the Alpha artifacts describe #693. Do not conflate these candidates.

## Evidence sources

| Platform | Alpha #693 artifact (run 46639830789) | Frozen install report (run 46639830736) |
|---|---|---|
| Linux | 15484182807 / d1880e2abb3da5c157140a5bbb0b3f851e5e05cc26f7425404637972e3e01956 | 15484651045 / ee0bb80691e2c882a4d79fb70706e2b667bd5a18a9e285a8a61d744d03395611 |
| macOS | 15484402550 / e2d0517b9fbfe6704b2884f4b675c039ea64b39a2fbf0761a16e4cb0ef418c21 | 15485930743 / 84cb7c3e9fde68e8b1f0fa1f9321a8abc8159f49a07fc00e2656f98174a8c5d3 |
| Windows | 15484646322 / 08f872dead71a0faf58b1a881ad8b0c9dfef3a0adee22ee4074a91dc17be8e25 | 15485466031 / e0f6195000218ebb0a1278700a8e38d0aa565d41c4319bc2e63dc703eed841e6 |

All six downloaded archive SHA256 values matched the reported digests; ZIP CRC and duplicate-member checks passed. All nine Alpha wheel hashes matched their manifest. Each Alpha Cargo inventory is bound to that manifest. All three native notice digests matched the embedded notices. Comparing exact frozen #674 originals (15456855031, 15455229682, 15456450570) with #693, six wheels are byte-identical, three pure core wheels changed; member sets identical, only qcontract/preview_cli.py (ArgumentParser prog changed from qcontract-preview to qcontract) and .dist-info/RECORD differ on all platforms. Old core hash 5282c120dfed3e33c8d55c6f9f0bfada60c2d7892f59ce0888926f8bf9400dff, new 8b1d4668971afa45a16a23fbab4c7f3de662bc69d029c813a5cebe4fd1d6f0e7. Same private distribution version is not identity. #694 separately qualifies the newer Alpha wheels. Never transfer exact installation evidence to a different core hash.

## Installed Python graph

Evaluated active PEP 508 requirements recursively from actual local profile roots, including activated extras (interop and OpenQASM parser); tested installed versions against specifiers and rejected unreachable components except bootstrap pip. Marker environment uses reported 3.12 versions and platform; observed markers involve extra, python_version and sys_platform. All 12 historical profile graphs closed. Same results per OS:

| Profile | Installed components including pip | Active unique directed edges |
|---|---:|---:|
| Core | 2 | 0 |
| Native | 5 | 2 |
| Interop | 12 | 13 |
| Combined | 14 | 15 |

90 edge occurrences across twelve graphs, not 90 unique dependencies. 15 resolved Cargo components and 14 registry crate notices per OS; all graph node IDs resolved, registry crate name/version sets equal notice sets. Do not claim all Cargo resolution nodes are statically linked.

## Direct dynamic native imports

Inspected the exact binary member from each #693 native wheel without loading it, using readelf -d (ELF), llvm-objdump --macho --dylibs-used (Mach-O, excluding own install name) and objdump -p (PE).

- Linux (3): ld-linux-x86-64.so.2, libc.so.6, libgcc_s.so.1.
- macOS (2): /usr/lib/libSystem.B.dylib, /usr/lib/libiconv.2.dylib.
- Windows (9): KERNEL32.dll, VCRUNTIME140.dll, api-ms-win-core-synch-l1-2-0.dll, api-ms-win-crt-heap-l1-1-0.dll, api-ms-win-crt-runtime-l1-1-0.dll, api-ms-win-crt-string-l1-1-0.dll, bcryptprimitives.dll, ntdll.dll, python312.dll.

These are import names, not runtime-resolved versioned binaries. Remaining D02/D03/D04: actual target-linked crate attribution, third-party wheels' embedded native libraries, build tooling, versioned OS runtime closure and schema-validated SBOM. E: actual legal obligations and ANTLR notice evidence. L: same-source rebuild under independently frozen toolchains not established. This is scoped reconciliation, not complete SBOM, fresh vulnerability scan, legal clearance, RC or release authorization.
