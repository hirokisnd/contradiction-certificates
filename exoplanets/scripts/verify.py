#!/usr/bin/env python3
"""Check every exoplanet certificate with exact fractions. usage: verify.py certificates.jsonl [ps.csv]"""
import csv, json, sys
from fractions import Fraction as Q
certs = [json.loads(l) for l in open(sys.argv[1])]
for c in certs:
    side = {1: [Q(1), Q(1)], -1: [Q(1), Q(1)]}
    assert set(c["exponents"]) == set(c["bounds"]) == set(c["reported"])
    for f, e in c["exponents"].items():
        lo, hi = map(Q, c["bounds"][f])
        assert 0 <= lo <= Q(c["reported"][f]) <= hi, c["id"]
        s = 1 if e > 0 else -1
        side[s][0] *= lo ** abs(e); side[s][1] *= hi ** abs(e)
    cl, ch = map(Q, c["constant"])
    ok = side[1][0] > ch * side[-1][1] if c["direction"] == "too_big" else side[1][1] < cl * side[-1][0]
    assert ok, c["id"]
print(len(certs), "certificates are valid")
if len(sys.argv) > 2:
    src = {}
    for r in csv.DictReader(open(sys.argv[2], newline="")): src.setdefault(r["pl_name"], []).append(r)
    for c in certs:
        assert any(all(r[f] and abs(Q(r[f]) - Q(x)) < Q(1, 10**8) for f, x in c["reported"].items())
                   and c["url"] in r["pl_refname"] for r in src[c["planet"]]), c["id"]
    print("all quoted numbers match the source file")
