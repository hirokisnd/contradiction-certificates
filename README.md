# Contradiction certificates

Machine-checked proofs that values reported together in scientific databases cannot all be right.

| Data | Certificates | |
|---|---|---|
| Perovskite solar cells | 2,322 | below |
| Exoplanets (NASA Exoplanet Archive) | 185 | [exoplanets/](exoplanets/README.md) |

## Solar cells

2,322 measurements in the [Perovskite Database](https://www.perovskitedatabase.com/) report numbers that cannot all be right. Each one comes with a certificate: a short piece of integer arithmetic that anyone can recheck, and that Lean has checked.

日本語: ペロブスカイト太陽電池のデータベースから、報告値どうしが両立しえない測定 2,322 件を取り出し、1件ごとに検算できる証明を付けたものです。証明できるのは「どれかの値か前提が誤り」までで、どれが誤りかは原典で確かめる必要があります。

## What is proved

By definition, a cell under light of intensity P satisfies

    100 × Voc × Jsc × FF = P × PCE      (V, mA/cm², fraction, %, mW/cm²)

Every reported number is widened by one full unit of its last digit on both sides, which covers both rounding and truncation. If no values inside those ranges satisfy the relation, the record is contradictory.

- `Contradiction/Basic.lean` proves that the integer test implies that no real numbers fit.
- `Contradiction/Data.lean` applies it to all 2,322 records. The proof uses only Lean's standard axioms (no `native_decide`).

## What is not proved

- **Which number is wrong.** `possible_causes` lists simple mistakes that would explain a record. These are hints.
- **Where the mistake was made.** It can be in the database or in the paper itself.
- **Assumptions:** the four numbers belong to one measurement of one cell, and the stated light intensity is exact. Records marked as averages or modules are left out, since the relation need not hold for them. If a record is really an average but not marked so, that is the error the certificate points at.
- That Lean's list matches the source file. `scripts/verify.py` checks that, given the source file.

## Results

| | |
|---|---|
| Measurements checked | 33,447 |
| Contradictory | 2,322 (6.9%), in 1,147 papers |
| Mismatch above 10% | 881 |
| Contradictory for every possible FF, so FF alone cannot be the error | 262 |
| With at least one possible cause listed | 453 |

Compared with the common test "PCE differs from the product by more than 0.2 points":

- It flags 3,204 of these measurements, and rounding could explain 1,211 of them.
- It passes 329 measurements that are contradictory.

**Checked against papers.** Of 17 papers tried, 9 could be settled: in 6 the database is wrong, and in 3 the paper itself prints the contradictory numbers. The papers were not chosen at random, so this says nothing about rates. In one case eight records alone implied a light intensity of 88.13 to 88.59; the paper says 88.35, the database 100. Details: `data/source_checks.json`.

## Files

| File | Content |
|---|---|
| `data/certificates.jsonl` | One certificate per line; the main data |
| `data/certificates.csv` | The same as a table, without the ranges |
| `data/summary.json` | Counts |
| `data/source_checks.json` | Comparison with papers |
| `scripts/make_certificates.py` | Finds the contradictions |
| `scripts/verify.py` | Separate checker, exact fractions, no dependencies |
| `scripts/make_lean.py` | Writes `Contradiction/Data.lean` |

Fields of a certificate:

| Field | Meaning |
|---|---|
| `id`, `ref_id`, `doi`, `scan` | `ref_id` is `Ref_ID` in the database; `scan` is `reverse` or `forward` |
| `reported` | Numbers as in the database |
| `bounds` | Range allowed for each number |
| `direction` | `product_too_big`: even the smallest product exceeds the largest P × PCE. `product_too_small`: the reverse |
| `pce_recomputed` | 100 × Voc × Jsc × FF / P, for reading only |
| `impossible_for_any_ff` | True if no FF up to 1 helps |
| `possible_causes` | Hints; `kind` is one of those below |

| `kind` | Mistake that would explain the record |
|---|---|
| `voc_jsc_columns_swapped` | Voc and Jsc exchanged, Jsc divided by 1000 |
| `decimal_shift` | Decimal point moved in one `field`; several fields often fit equally well |
| `consistent_if_light_is_100` | The numbers fit 100 mW/cm², not the stated light |
| `one_other_light_fits_all_flagged` | One other light intensity fits every flagged record of the paper (three or more devices) |
| `pce_swapped_with_device`, `pce_of_the_two_scans_swapped` | Two PCE values exchanged |
| `pce_same_as_other_scan` | PCE equals the other scan's, which is consistent |
| `jsc_equals_pce` | The same number stands in both places |

## Recheck

    python3 scripts/verify.py data/certificates.jsonl             # certificates only
    python3 scripts/verify.py data/certificates.jsonl SOURCE.csv  # also compares with the source
    lake exe cache get && lake build && lake env lean Audit.lean

`SOURCE.csv` is `Data/Perovskite_database_content_all_data.csv` from [Jesperkemist/perovskitedatabase_Jsc_Jeqe_discrepancy](https://github.com/Jesperkemist/perovskitedatabase_Jsc_Jeqe_discrepancy), commit `e9bae3d`, published by the database's first author. SHA-256 `6bc31a15976990911bcf600f77c8c59492cb6ef3f44b819977734ea20f2448ce`. It is not byte-identical to the archived release (`e722ded6…`), which could not be downloaded for comparison. Later corrections to the database are not reflected.

## Related work

The consistency test itself is not new. The database's maintainers compare PCE with the product (±0.2 points) in their [PERLA notebook](https://fairmat-nfdi.github.io/perla/notebooks/physics_filter), and [arXiv 2610.12766](https://arxiv.org/abs/2610.12766) filters on it. This repository adds rounding-aware ranges, a certificate per record, a machine-checked proof and possible causes. Finding contradictions from uncertainty bounds is also established in combustion modelling ([arXiv 1701.04695](https://arxiv.org/abs/1701.04695)).

## License

Code: Apache 2.0. Data: derived from the Perovskite Database (Jacobsson et al., *Nature Energy* 2021, [10.1038/s41560-021-00941-3](https://doi.org/10.1038/s41560-021-00941-3)), CC BY 4.0; values are quoted, and ranges, verdicts and possible causes were added.

Made with Claude (Anthropic).
