#!/usr/bin/env python3
"""Find device records whose reported numbers cannot all be right.

usage: python3 scripts/make_certificates.py SOURCE.csv OUTDIR
Standard library only. All decisions use integers (unit 1e-15); no floats decide anything.
"""
import csv, json, sys, os
from decimal import Decimal

S = 10**15
FIELDS = (("voc", "Voc"), ("jsc", "Jsc"), ("ff", "FF"), ("pce", "PCE"))
# A value is never treated as known more finely than this, however many digits are printed.
FINEST = {"voc": S // 1000, "jsc": S // 100, "ff": S // 1000, "pce": S // 100}


def parse(text, name):
    """-> (value, step). step = one unit in the last printed digit (trailing zeros are
    lost in the source file, so the step can only be too wide, never too narrow)."""
    x = Decimal("%.12g" % float(text))      # removes binary noise such as 0.7829999999999999
    exp = min(x.normalize().as_tuple().exponent, 0) if x else 0
    return int(x * S), max(S // 10**(-exp), FINEST[name])


def verdict(b, p):
    """b[name] = (lo, hi). None if some choice inside the ranges satisfies the relation."""
    if 100 * b["voc"][0] * b["jsc"][0] * b["ff"][0] > p * b["pce"][1] * S:
        return "product_too_big"
    if 100 * b["voc"][1] * b["jsc"][1] * b["ff"][1] < p * b["pce"][0] * S:
        return "product_too_small"
    return None


def box(vals, halves=2):
    """+- one full last-digit step (halves=2) covers rounding and truncation; halves=1 is rounding only."""
    return {k: (max(x - halves * u // 2, 0), x + halves * u // 2) for k, (x, u) in vals.items()}


def consistent(vals, p):
    return verdict(box(vals, 1), p) is None


def s(n):
    return format((Decimal(n) / S).normalize(), "f")


def hypotheses(v, p, other):
    """Single simple mistakes that would make the record consistent (rounding only). Hints, not proof."""
    out = []
    (a, _), (b, _) = v["voc"], v["jsc"]
    if a < S // 10 and b < 2 * S:
        w = dict(v, voc=v["jsc"], jsc=(a * 1000, max(v["voc"][1] * 1000, FINEST["jsc"])))
        if consistent(w, p):
            out.append({"kind": "voc_jsc_columns_swapped", "voc": s(b), "jsc": s(a * 1000)})
    if p != 100 * S and consistent(v, 100 * S):
        out.append({"kind": "consistent_if_light_is_100", "light": "100"})
    if other and v["pce"][0] != other["pce"][0]:
        if consistent(dict(v, pce=other["pce"]), p) and consistent(dict(other, pce=v["pce"]), p):
            out.append({"kind": "pce_of_the_two_scans_swapped", "pce": s(other["pce"][0])})
    if other and v["pce"][0] == other["pce"][0] and consistent(other, p) and \
            any(v[k][0] != other[k][0] for k in ("voc", "jsc", "ff")):
        out.append({"kind": "pce_same_as_other_scan"})
    if v["jsc"][0] == v["pce"][0]:
        out.append({"kind": "jsc_equals_pce"})
    for k in v:
        for e in (-3, -2, -1, 1, 2, 3):
            f = (lambda n: n * 10**e if e > 0 else n // 10**-e)
            if consistent(dict(v, **{k: (f(v[k][0]), max(f(v[k][1]), 1))}), p):
                out.append({"kind": "decimal_shift", "field": k, "value": s(f(v[k][0]))})
    return out


def paper_hypotheses(found):
    """Causes that only show up when the contradictory records of one paper are compared. Hints, not proof.
    found: list of (certificate, values, light)"""
    papers = {}
    for item in found:
        if not any(h["kind"] == "voc_jsc_columns_swapped" for h in item[0]["possible_causes"]):
            papers.setdefault((item[0]["doi"], item[2]), []).append(item)
    for (_, p), items in papers.items():
        # two devices whose PCE values were exchanged
        for i, (c, v, _) in enumerate(items):
            for c2, v2, _ in items[i + 1:]:
                if c["ref_id"] != c2["ref_id"] and consistent(dict(v, pce=v2["pce"]), p) and consistent(dict(v2, pce=v["pce"]), p):
                    c["possible_causes"].append({"kind": "pce_swapped_with_device", "id": c2["id"], "pce": s(v2["pce"][0])})
                    c2["possible_causes"].append({"kind": "pce_swapped_with_device", "id": c["id"], "pce": s(v["pce"][0])})
        # one other light intensity that explains three or more devices at once
        if len({c["ref_id"] for c, _, _ in items}) >= 3:
            lo, hi = 0, 10**30
            for _, v, _ in items:
                b = box(v, 1)
                if b["pce"][0] <= 0: break
                lo = max(lo, -(-100 * b["voc"][0] * b["jsc"][0] * b["ff"][0] // (b["pce"][1] * S)))
                hi = min(hi, 100 * b["voc"][1] * b["jsc"][1] * b["ff"][1] // (b["pce"][0] * S))
            else:
                if lo <= hi:
                    for c, _, _ in items:
                        c["possible_causes"].append({"kind": "one_other_light_fits_all_flagged", "light_range": ["%.4g" % (lo / S), "%.4g" % (hi / S)]})


def main(src, outdir):
    os.makedirs(outdir, exist_ok=True)
    stat = dict(records=0, checked=0, contradictions=0, rounding_only=0, skipped_missing=0,
                skipped_average=0, skipped_module=0, skipped_no_light=0,
                abs02_fail=0, abs02_fail_but_not_contradiction=0, contradiction_but_abs02_pass=0)
    certs, found = [], []
    with open(src, encoding="utf-8-sig", newline="") as fh:
        for line, r in enumerate(csv.DictReader(fh), 1):
            stat["records"] += 1
            scans = {}
            for sc in ("reverse", "forward"):
                t = [r[f"JV_{sc}_scan_{c}"] for _, c in FIELDS]
                scans[sc] = None if "" in t else {k: parse(x, k) for (k, _), x in zip(FIELDS, t)}
            for sc in ("reverse", "forward"):
                v = scans[sc]
                if v is None: stat["skipped_missing"] += 1; continue
                if r["JV_average_over_n_number_of_cells"] != "1": stat["skipped_average"] += 1; continue
                if r["Module"] != "False": stat["skipped_module"] += 1; continue
                if not r["JV_light_intensity"] or float(r["JV_light_intensity"]) <= 0:
                    stat["skipped_no_light"] += 1; continue
                p = int(Decimal("%.12g" % float(r["JV_light_intensity"])) * S)
                stat["checked"] += 1
                calc = 100 * v["voc"][0] * v["jsc"][0] * v["ff"][0] / (p * S * S)
                far = abs(calc - v["pce"][0] / S) > 0.2
                stat["abs02_fail"] += far
                if verdict(box(v, 1), p): stat["rounding_only"] += 1
                b = box(v); d = verdict(b, p)
                if d is None:
                    stat["abs02_fail_but_not_contradiction"] += far; continue
                stat["contradictions"] += 1
                stat["contradiction_but_abs02_pass"] += not far
                # FF <= 1 by definition: is the record still impossible with FF left completely open?
                ff_free = d == "product_too_small" and \
                    100 * b["voc"][1] * b["jsc"][1] * S < p * b["pce"][0] * S
                certs.append({
                    "id": f"{r['Ref_ID']}-{sc}", "ref_id": r["Ref_ID"], "doi": r["Ref_DOI_number"], "scan": sc,
                    "reported": {k: s(v[k][0]) for k in v} | {"light": s(p)},
                    "bounds": {k: [s(b[k][0]), s(b[k][1])] for k in b},
                    "direction": d, "pce_recomputed": "%.4g" % calc,
                    "impossible_for_any_ff": ff_free,
                    "possible_causes": hypotheses(v, p, scans["forward" if sc == "reverse" else "reverse"]),
                })
                found.append((certs[-1], v, p))
    paper_hypotheses(found)
    with open(f"{outdir}/certificates.jsonl", "w") as f:
        for c in certs: f.write(json.dumps(c) + "\n")
    with open(f"{outdir}/certificates.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("id doi scan voc jsc ff pce light pce_recomputed direction impossible_for_any_ff possible_causes".split())
        for c in certs:
            q = c["reported"]
            w.writerow([c["id"], c["doi"], c["scan"], q["voc"], q["jsc"], q["ff"], q["pce"], q["light"], c["pce_recomputed"],
                        c["direction"], c["impossible_for_any_ff"], ";".join(h["kind"] + (":" + h["field"] if "field" in h else "") for h in c["possible_causes"])])
    json.dump(stat, open(f"{outdir}/summary.json", "w"), indent=1)
    print(json.dumps(stat, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:3])
