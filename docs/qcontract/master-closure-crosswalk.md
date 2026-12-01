# Master closure crosswalk — cycle 1

Source baseline aa8673cb4bab526e58414dd5c51c5351d46afe49. This is a structural reconciliation, not an acceptance upgrade. Preserve original requirements and all existing dispositions in product-acceptance-crosswalk.md and v0-historical-crosswalk.md. The 121 historical rows were already mapped by #628/#633; this extends their traceability to the 24-front Master plan. No original criterion is removed or automatically approved. Each target is a work package, not necessarily an exhaustive acceptance proof.

Counts: 60/60 W criteria, 121/121 historical IDs, 20/20 audit IDs, 81/120 Master IDs linked directly. Carried W dispositions: {"partial":39,"verified":14,"external":5,"pending":2}. Additional Master controls not directly assigned by W: A02, A05, B03, B04, B05, D01, D02, D03, D05, E02, E04, E05, F01, F02, F03, F04, G03, G04, G05, I01, I02, I03, I04, I05, J03, J04, J05, K01, K03, L03, L04, M02, M03, N02, N03, O05, Q03, Q05, X03 (new operational acceptance refinements, all require evidence).

## W criteria

| W ID | Carried disposition | Master tasks |
|---|---|---|
| W01.01 | partial | A01, A03, A04, G01, G02 |
| W01.02 | verified | X01 |
| W01.03 | partial | C01, C05, X02 |
| W01.04 | partial | C01, H01, M01, X02 |
| W01.05 | partial | T01, V01, P02 |
| W02.01 | verified | C02, C04 |
| W02.02 | partial | C02, C04, U01 |
| W02.03 | partial | C04 |
| W02.04 | partial | B01, J01, L01, L02, M01 |
| W02.05 | partial | C04, Q02, M04 |
| W03.01 | partial | Q01, S05 |
| W03.02 | verified | C03 |
| W03.03 | partial | C03, R01, R02 |
| W03.04 | partial | Q01, R01, R02 |
| W03.05 | partial | C03, K02, S03 |
| W04.01 | verified | Q01, C03 |
| W04.02 | partial | Q02, S01 |
| W04.03 | verified | C03, K02 |
| W04.04 | partial | R04, S01, W01 |
| W04.05 | partial | H03, O01, O04 |
| W05.01 | partial | T01, T02 |
| W05.02 | partial | T02, T05 |
| W05.03 | partial | T03, O03 |
| W05.04 | partial | Q04, T02 |
| W05.05 | verified | Q01, Q04 |
| W06.01 | partial | S01, S03 |
| W06.02 | verified | S02 |
| W06.03 | partial | S04, Q02 |
| W06.04 | partial | O01, O02, O04 |
| W06.05 | partial | K02, K04, S03 |
| W07.01 | verified | R01, R02 |
| W07.02 | partial | R01, R02 |
| W07.03 | partial | R03, R04 |
| W07.04 | verified | R03 |
| W07.05 | partial | R04, R05, U05 |
| W08.01 | verified | U01, U04 |
| W08.02 | partial | U04, O01 |
| W08.03 | partial | U02, U05 |
| W08.04 | verified | U03 |
| W08.05 | partial | U05, R05 |
| W09.01 | verified | H03, O04 |
| W09.02 | verified | H05, W02 |
| W09.03 | partial | H01, H02, H03, H04 |
| W09.04 | partial | H05, C04 |
| W09.05 | external | P01, P03, P04 |
| W10.01 | partial | T01, V01 |
| W10.02 | partial | T04, V03 |
| W10.03 | verified | V02 |
| W10.04 | external | T04, T05 |
| W10.05 | partial | V03, V04, V05 |
| W11.01 | partial | W02 |
| W11.02 | external | W03, P01 |
| W11.03 | external | P03, W04 |
| W11.04 | partial | H04, P02 |
| W11.05 | external | P04, P05, W05 |
| W12.01 | partial | E01, E03, N01, X02 |
| W12.02 | partial | B02, D04, J02, M05, L05 |
| W12.03 | pending | A03, A04, X04, K05 |
| W12.04 | pending | F05, N04, N05, X05 |
| W12.05 | partial | X02, X05 |

## Historical requirement traceability

| Historical ID | Original status | W references (preserved) | Master tasks |
|---|---|---|---|
| A01 | E | W01.01, W12.02 | A01, A03, A04, B02, D04, G01, G02, J02, L05, M05 |
| A02 | E | W12.02, W12.03 | A03, A04, B02, D04, J02, K05, L05, M05, X04 |
| A03 | I | W01.01, W12.03 | A01, A03, A04, G01, G02, K05, X04 |
| A04 | E | W01.01 | A01, A03, A04, G01, G02 |
| A05 | I | W02.01, W02.02 | C02, C04, U01 |
| A06 | P | W02.01, W02.05 | C02, C04, M04, Q02 |
| A07 | P | W02.02, W02.03 | C02, C04, U01 |
| A08 | I | W01.03, W01.04 | C01, C05, H01, M01, X02 |
| A09 | I | W12.01 | E01, E03, N01, X02 |
| A10 | P | W12.01, W12.04 | E01, E03, F05, N01, N04, N05, X02, X05 |
| D01 | I | W04.02, W04.05 | H03, O01, O04, Q02, S01 |
| D02 | I | W04.02, W04.04 | Q02, R04, S01, W01 |
| D03 | I | W04.02, W09.03 | H01, H02, H03, H04, Q02, S01 |
| D04 | I | W03.04, W07.02 | Q01, R01, R02 |
| D05 | I | W04.03, W04.05, W05.03 | C03, H03, K02, O01, O03, O04, T03 |
| D06 | I | W06.04 | O01, O02, O04 |
| D07 | I | W04.05, W09.02 | H03, H05, O01, O04, W02 |
| D08 | I | W04.01, W04.05 | C03, H03, O01, O04, Q01 |
| D09 | I | W04.01 | C03, Q01 |
| D10 | I | W04.02, W04.05 | H03, O01, O04, Q02, S01 |
| D11 | I | W04.02, W08.03 | Q02, S01, U02, U05 |
| D12 | I | W04.02, W09.03 | H01, H02, H03, H04, Q02, S01 |
| D13 | I | W04.02, W12.05 | Q02, S01, X02, X05 |
| D14 | I | W04.05, W06.04 | H03, O01, O02, O04 |
| D15 | I | W06.04 | O01, O02, O04 |
| D16 | P | W07.01, W07.02 | R01, R02 |
| D17 | P | W04.03 | C03, K02 |
| D18 | I | W09.02 | H05, W02 |
| D19 | P | W12.05 | X02, X05 |
| D20 | I | W07.05, W08.05 | R04, R05, U05 |
| D21 | P | W09.05, W12.05 | P01, P03, P04, X02, X05 |
| D22 | I | W02.05, W04.05 | C04, H03, M04, O01, O04, Q02 |
| T01 | I | W12.02, W09.03 | B02, D04, H01, H02, H03, H04, J02, L05, M05 |
| T02 | I | W09.03 | H01, H02, H03, H04 |
| T03 | I | W09.04 | C04, H05 |
| T04 | I | W09.04, W07.02 | C04, H05, R01, R02 |
| T05 | I | W09.03 | H01, H02, H03, H04 |
| T06 | I | W09.03 | H01, H02, H03, H04 |
| T07 | I | W09.03 | H01, H02, H03, H04 |
| T08 | I | W09.02 | H05, W02 |
| T09 | I | W09.03, W04.02 | H01, H02, H03, H04, Q02, S01 |
| T10 | I | W03.01, W09.03 | H01, H02, H03, H04, Q01, S05 |
| T11 | I | W09.03, W09.04 | C04, H01, H02, H03, H04, H05 |
| T12 | I | W09.03 | H01, H02, H03, H04 |
| T13 | I | W09.03, W12.03 | A03, A04, H01, H02, H03, H04, K05, X04 |
| T14 | I | W09.03 | H01, H02, H03, H04 |
| T15 | P | W09.05 | P01, P03, P04 |
| B101 | E | W10.02, W10.05 | T04, V03, V04, V05 |
| B102 | E | W10.02 | T04, V03 |
| B103 | E | W05.04, W10.02 | Q04, T02, T04, V03 |
| B104 | P | W05.03, W10.01 | O03, T01, T03, V01 |
| B201 | E | W05.01, W10.02 | T01, T02, T04, V03 |
| B202 | E | W05.03, W10.05 | O03, T03, V03, V04, V05 |
| B203 | I | W05.02, W06.02 | S02, T02, T05 |
| B204 | I | W06.01, W06.04 | O01, O02, O04, S01, S03 |
| B205 | I | W03.05, W05.03 | C03, K02, O03, S03, T03 |
| B206 | P | W05.01, W02.03 | C04, T01, T02 |
| B207 | I | W05.03, W10.04 | O03, T03, T04, T05 |
| B208 | I | W10.01, W10.04 | T01, T04, T05, V01 |
| B301 | I | W05.01, W05.04 | Q04, T01, T02 |
| B302 | I | W10.02 | T04, V03 |
| B303 | I | W05.04, W10.02 | Q04, T02, T04, V03 |
| B304 | I | W05.04 | Q04, T02 |
| B305 | P | W01.04, W05.04 | C01, H01, M01, Q04, T02, X02 |
| B306 | I | W05.03, W10.04 | O03, T03, T04, T05 |
| B401 | I | W10.03, W09.04 | C04, H05, V02 |
| B402 | I | W10.02 | T04, V03 |
| B403 | P | W10.03 | V02 |
| B404 | P | W07.05, W08.03 | R04, R05, U02, U05 |
| B405 | I | W06.05, W10.02 | K02, K04, S03, T04, V03 |
| B406 | I | W10.05 | V03, V04, V05 |
| B501 | E | W06.03 | Q02, S04 |
| B502 | E | W06.03, W12.05 | Q02, S04, X02, X05 |
| B503 | E | W06.03, W12.05 | Q02, S04, X02, X05 |
| B504 | I | W06.03, W09.04 | C04, H05, Q02, S04 |
| B505 | I | W06.03 | Q02, S04 |
| B601 | I | W10.01 | T01, V01 |
| B602 | P | W10.04 | T04, T05 |
| B603 | P | W05.03, W10.04 | O03, T03, T04, T05 |
| B604 | I | W10.01, W10.05 | T01, V01, V03, V04, V05 |
| B605 | X | W10.04 | T04, T05 |
| B701 | E | W11.02 | P01, W03 |
| B702 | I | W11.03, W09.05 | P01, P03, P04, W04 |
| B703 | X | W11.03, W11.05 | P03, P04, P05, W04, W05 |
| B704 | X | W11.02, W11.03 | P01, P03, W03, W04 |
| B705 | P | W11.05 | P04, P05, W05 |
| B706 | I | W10.05 | V03, V04, V05 |
| C01 | E | W02.01, W12.03 | A03, A04, C02, C04, K05, X04 |
| C02 | E | W02.01, W12.03 | A03, A04, C02, C04, K05, X04 |
| C03 | I | W02.05, W12.03 | A03, A04, C04, K05, M04, Q02, X04 |
| C04 | I | W02.05, W12.03 | A03, A04, C04, K05, M04, Q02, X04 |
| C05 | I | W12.02, W12.03 | A03, A04, B02, D04, J02, K05, L05, M05, X04 |
| C06 | I | W02.04 | B01, J01, L01, L02, M01 |
| C07 | I | W12.03 | A03, A04, K05, X04 |
| C08 | I | W12.03 | A03, A04, K05, X04 |
| C09 | I | W12.03 | A03, A04, K05, X04 |
| C10 | I | W10.04, W12.03 | A03, A04, K05, T04, T05, X04 |
| C11 | I | W12.03 | A03, A04, K05, X04 |
| C12 | P | W12.03 | A03, A04, K05, X04 |
| C13 | P | W12.03 | A03, A04, K05, X04 |
| C14 | I | W12.03 | A03, A04, K05, X04 |
| C15 | I | W12.02, W12.03 | A03, A04, B02, D04, J02, K05, L05, M05, X04 |
| C16 | I | W02.05, W12.03 | A03, A04, C04, K05, M04, Q02, X04 |
| C17 | P | W02.01, W12.03 | A03, A04, C02, C04, K05, X04 |
| C18 | I | W01.01, W12.03 | A01, A03, A04, G01, G02, K05, X04 |
| C19 | I | W12.03 | A03, A04, K05, X04 |
| C20 | P | W12.03 | A03, A04, K05, X04 |
| M01 | I | W03.01, W04.02 | Q01, Q02, S01, S05 |
| M02 | I | W06.02 | S02 |
| M03 | I | W06.05 | K02, K04, S03 |
| M04 | I | W06.01, W06.02 | S01, S02, S03 |
| M05 | I | W03.02, W04.03 | C03, K02 |
| M06 | I | W06.05, W08.03 | K02, K04, S03, U02, U05 |
| M07 | I | W06.05 | K02, K04, S03 |
| M08 | I | W05.03 | O03, T03 |
| M09 | I | W12.01, W12.02 | B02, D04, E01, E03, J02, L05, M05, N01, X02 |
| M10 | I | W02.04, W12.02 | B01, B02, D04, J01, J02, L01, L02, L05, M01, M05 |
| M11 | I | W02.04 | B01, J01, L01, L02, M01 |
| M12 | I | W09.03, W12.02 | B02, D04, H01, H02, H03, H04, J02, L05, M05 |
| M13 | I | W12.01 | E01, E03, N01, X02 |
| M14 | P | W12.04 | F05, N04, N05, X05 |

## Audit IDs

| Audit ID | W references (preserved) | Master tasks |
|---|---|---|
| audit:M01 | W05 | O03, Q01, Q04, T01, T02, T03, T05 |
| audit:M02 | W05 | O03, Q01, Q04, T01, T02, T03, T05 |
| audit:M03 | W05.05/W12.05 | Q01, Q04, X02, X05 |
| audit:M04 | W07 | R01, R02, R03, R04, R05, U05 |
| audit:M05 | W08/W12.05 | O01, R05, U01, U02, U03, U04, U05, X02, X05 |
| audit:L01 | W03/W04 | C03, H03, K02, O01, O04, Q01, Q02, R01, R02, R04, S01, S03, S05, W01 |
| audit:L02 | W03/W04 | C03, H03, K02, O01, O04, Q01, Q02, R01, R02, R04, S01, S03, S05, W01 |
| audit:L03 | W03/W04 | C03, H03, K02, O01, O04, Q01, Q02, R01, R02, R04, S01, S03, S05, W01 |
| audit:L04 | W03/W04 | C03, H03, K02, O01, O04, Q01, Q02, R01, R02, R04, S01, S03, S05, W01 |
| audit:C01 | W06 | K02, K04, O01, O02, O04, Q02, S01, S02, S03, S04 |
| audit:C02 | W06 | K02, K04, O01, O02, O04, Q02, S01, S02, S03, S04 |
| audit:C03 | W06 | K02, K04, O01, O02, O04, Q02, S01, S02, S03, S04 |
| audit:C04 | W06 | K02, K04, O01, O02, O04, Q02, S01, S02, S03, S04 |
| audit:A01 | W02/W12 | A03, A04, B01, B02, C02, C04, D04, E01, E03, F05, J01, J02, K05, L01, L02, L05, M01, M04, M05, N01, N04, N05, Q02, U01, X02, X04, X05 |
| audit:A02 | W02/W12 | A03, A04, B01, B02, C02, C04, D04, E01, E03, F05, J01, J02, K05, L01, L02, L05, M01, M04, M05, N01, N04, N05, Q02, U01, X02, X04, X05 |
| audit:A03 | W02/W12 | A03, A04, B01, B02, C02, C04, D04, E01, E03, F05, J01, J02, K05, L01, L02, L05, M01, M04, M05, N01, N04, N05, Q02, U01, X02, X04, X05 |
| audit:A04 | W10 | T01, T04, T05, V01, V02, V03, V04, V05 |
| audit:I01 | W11 | H04, P01, P02, P03, P04, P05, W02, W03, W04, W05 |
| audit:I02 | W11 | H04, P01, P02, P03, P04, P05, W02, W03, W04, W05 |
| audit:I03 | W11 | H04, P01, P02, P03, P04, P05, W02, W03, W04, W05 |

## Acceptance rule

Every Master task must still receive exact-head evidence, tests, limitations and a decision. A verified W disposition remains scoped to its historical evidence; it is not a release sign-off. Confirm mapping semantics with owner/reviewer before closing X01. Any residual original clause stays open unless explicitly accepted or deferred. External pilots and dedicated host are not simulated.
