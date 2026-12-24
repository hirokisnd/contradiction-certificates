# Contradiction certificates for exoplanet data

185 certificates, from 39 papers, that values listed together in the [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) cannot all be right. Each has been checked by Lean.

日本語: NASA の系外惑星データで、同じ論文の値どうしが両立しえないものを 185 件証明しました。最大の発見は、1論文の恒星密度(838星)が「g/cm³」と書かれながら実際は太陽単位の値だったことです。

## Main finding: 838 stellar densities appear to be in the wrong unit

Fulton & Petigura 2018 heads its density column "g/cc". The numbers are in solar units, so read as g/cm³ they are too low by a factor of 1.41. The archive copied the label.

- **Affected:** 838 stars in the `ps` table. The composite table `pscomppars` uses these densities for 1,046 planets (query of 2026-12-24).
- **Evidence:** listed density divided by mass/radius³ has a median of 0.716 for this paper, close to 1/1.41 = 0.709. Other large sources give about 1.00 (`data/density_ratio_by_paper.csv`).
- **Proved:** for 45 of the stars (79 certificates) the listed values are impossible even at 3 sigma. For the rest the unit error is inferred, not proved.
- **Check by hand:** the paper's first star has mass 0.99, radius 1.04 and density 0.87. 0.99/1.04³ = 0.88 in solar units, or 1.24 g/cm³.

`data/fulton_petigura_2018_density.csv` lists every star with the converted value.

## What is proved

Each certificate uses one relation:

| `relation` | Meaning | Checked | Contradictory |
|---|---|---|---|
| `kepler_third_law` | a³ = M P² | 6,045 | 29 |
| `scaled_axis` | (a/R*) R* = a | 2,070 | 5 |
| `scaled_axis_kepler` | (a/R*)³ R*³ = M P² | 2,884 | 30 |
| `scaled_axis_density` | (a/R*)³ = ρ* P² | 1,831 | 23 |
| `radius_ratio` | Rp = (Rp/R*) R* | 6,914 | 4 |
| `radius_ratio_axis` | Rp (a/R*) = (Rp/R*) a | 1,765 | 4 |
| `star_density` | ρ* = M/R³ | 3,702 | 90 |
| `planet_density` | ρp = Mp/Rp³ | 2,459 | 0 |

Every value may move by 3 reported standard errors plus one unit of its last digit, and every constant by 2%. If nothing in those ranges fits, the values are contradictory. `Contradiction/Monomial.lean` proves that the integer test is sound; `Contradiction/Exoplanets.lean` applies it to all 185.

## What is not proved

- **Which value is wrong**, or whether the paper or the archive is at fault. Of 22 papers looked up, 15 could be settled: 13 print the contradiction themselves, 1 had it only in an earlier version, and 1 looks like a mix-up in the archive. See `data/source_checks.json`.
- **Assumption: "3 sigma holds".** With thousands of checks a few chance failures are possible; most certificates are far beyond that. `ratio` shows how far the values are from the relation (1 means they fit).
- **Assumption: a/R* is geometric.** If a paper fitted a transit as circular although the orbit is eccentric, a/R* and densities from it are not physical values. A certificate then shows that the listed value is not what the column says.

Left out: circumbinary planets, companions above 1% of the star's mass where the mass is listed, the Kepler pipeline tables (their a/R* is a fit parameter), limits, and values without errors. Star and planet values are combined only when they cite the same paper.

## Recheck

    python3 exoplanets/scripts/verify.py exoplanets/data/certificates.jsonl
    lake exe cache get && lake build && lake env lean Audit.lean

The source is the archive's `ps` table, downloaded 2026-12-24 through its [TAP service](https://exoplanetarchive.ipac.caltech.edu/docs/TAP/usingTAP.html); SHA-256 `513b50ae2fd52f44128086af125c16381e66aa194a52c5c384071de0c8ca542a`. The table changes over time. `make_certificates.py` needs the columns named in it, and `verify.py` accepts the table as a second argument.

This research has made use of the NASA Exoplanet Archive, which is operated by the California Institute of Technology, under contract with the National Aeronautics and Space Administration under the Exoplanet Exploration Program.
