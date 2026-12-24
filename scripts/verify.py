#!/usr/bin/env python3
"""Check every certificate without trusting the program that made them.

usage: python3 scripts/verify.py data/certificates.jsonl [SOURCE.csv]
Uses exact fractions only. With SOURCE.csv it also checks that the quoted numbers are the ones in the source.
"""
import csv, json, sys
from fractions import Fraction as Q

certs = [json.loads(l) for l in open(sys.argv[1])]
for c in certs:
    lo = {k: Q(a) for k, (a, _) in c["bounds"].items()}
    hi = {k: Q(b) for k, (_, b) in c["bounds"].items()}
    val = {k: Q(x) for k, x in c["reported"].items()}
    P = val["light"]
    assert P > 0
    for k in lo:
        assert 0 <= lo[k] <= val[k] <= hi[k], (c["id"], k)
        # the range is at least one full unit of the last printed digit on each side
        digits = len(c["reported"][k].partition(".")[2])
        assert hi[k] - val[k] >= Q(1, 10**digits), (c["id"], k)
    small = 100 * lo["voc"] * lo["jsc"] * lo["ff"]
    large = 100 * hi["voc"] * hi["jsc"] * hi["ff"]
    if c["direction"] == "product_too_big":
        assert small > P * hi["pce"], c["id"]
    else:
        assert c["direction"] == "product_too_small" and large < P * lo["pce"], c["id"]
    if c["impossible_for_any_ff"]:
        assert 100 * hi["voc"] * hi["jsc"] < P * lo["pce"], c["id"]
assert len({c["id"] for c in certs}) == len(certs)
print(f"{len(certs)} certificates are valid")

if len(sys.argv) > 2:
    rows = {r["Ref_ID"]: r for r in csv.DictReader(open(sys.argv[2], encoding="utf-8-sig", newline=""))}
    col = {"voc": "Voc", "jsc": "Jsc", "ff": "FF", "pce": "PCE"}
    for c in certs:
        r = rows[c["ref_id"]]
        assert r["Ref_DOI_number"] == c["doi"]
        assert r["JV_average_over_n_number_of_cells"] == "1" and r["Module"] == "False"
        for k, x in c["reported"].items():
            t = r["JV_light_intensity"] if k == "light" else r[f"JV_{c['scan']}_scan_{col[k]}"]
            assert abs(Q(t) - Q(x)) <= abs(Q(x)) / 10**11, (c["id"], k, t, x)
    print("all quoted numbers match the source file")
