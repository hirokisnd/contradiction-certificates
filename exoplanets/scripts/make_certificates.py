#!/usr/bin/env python3
"""Find parameter sets in the NASA Exoplanet Archive `ps` table whose values cannot all be right.

usage: python3 exoplanets/scripts/make_certificates.py ps.csv exoplanets/data
Standard library only; exact fractions decide everything.
"""
import csv, json, re, sys
from fractions import Fraction as Q

# product of value^exponent = constant. Each constant is a range 2% wide on both sides: it covers the
# rounding of physical constants and a companion mass up to 1% of the star's.
AU_RSUN, YEAR, RSUN_REARTH = Q(21503, 100), Q(36525, 100), Q(10908, 100)
RHO_SUN, RHO_EARTH = Q(141, 100), Q(5514, 1000)
RELATIONS = {
    "kepler_third_law": (1 / YEAR**2, dict(pl_orbsmax=3, st_mass=-1, pl_orbper=-2)),
    "scaled_axis": (AU_RSUN, dict(pl_ratdor=1, st_rad=1, pl_orbsmax=-1)),
    "scaled_axis_kepler": (AU_RSUN**3 / YEAR**2, dict(pl_ratdor=3, st_rad=3, st_mass=-1, pl_orbper=-2)),
    "scaled_axis_density": (AU_RSUN**3 / YEAR**2 / RHO_SUN, dict(pl_ratdor=3, st_dens=-1, pl_orbper=-2)),
    "radius_ratio": (RSUN_REARTH, dict(pl_rade=1, st_rad=-1, pl_ratror=-1)),
    "radius_ratio_axis": (RSUN_REARTH * AU_RSUN, dict(pl_rade=1, pl_ratdor=1, pl_ratror=-1, pl_orbsmax=-1)),
    "star_density": (RHO_SUN, dict(st_dens=1, st_rad=3, st_mass=-1)),
    "planet_density": (RHO_EARTH, dict(pl_dens=1, pl_rade=3, pl_masse=-1)),
}
SLACK, SIGMAS, UNIT = Q(2, 100), 3, Q(1, 10**9)
FIELDS = sorted({f for _, e in RELATIONS.values() for f in e})


def floor_unit(x): return (x // UNIT) * UNIT
def ceil_unit(x): return -((-x) // UNIT) * UNIT


def bounds(r, f):
    """3 sigma plus one unit of the last printed digit; None if absent, a limit, or without errors."""
    v, up, dn = r[f], r[f + "err1"], r[f + "err2"]
    if not v or not up or not dn or r[f + "lim"] not in ("", "0", "0.0"): return None
    x, up, dn = Q(v), abs(Q(up)), abs(Q(dn))
    if x <= 0 or up + dn == 0: return None
    v = v.rstrip("0") if "." in v else v          # the archive pads with zeros
    step = Q(1, 10 ** len(v.partition(".")[2]))
    lo, hi = floor_unit(x - SIGMAS * dn - step), ceil_unit(x + SIGMAS * up + step)
    return (max(lo, Q(0)), hi, x)


def product(b, exps, which, sign):
    out = Q(1)
    for f, e in exps.items():
        if e * sign > 0: out *= b[f][which] ** abs(e)
    return out


def dec(x): return format(float(x), ".9f").rstrip("0").rstrip(".") if x.denominator != 1 else str(x.numerator)


def text(ref): return re.sub("<[^>]*>", "", ref).replace("&amp;", "&").replace("&eacute;", "é").replace("&aacute;", "á").strip()


def main(src, out):
    certs, checked = [], {k: 0 for k in RELATIONS}
    skipped = dict(circumbinary=0, kepler_pipeline_table=0, companion_above_1_percent=0)
    rows = 0
    for r in csv.DictReader(open(src, newline="")):
        rows += 1
        if r["cb_flag"] == "1": skipped["circumbinary"] += 1; continue
        if "KOI Table" in r["pl_refname"]: skipped["kepler_pipeline_table"] += 1; continue
        if r["pl_bmasse"] and r["st_mass"] and Q(r["pl_bmasse"]) > Q(r["st_mass"]) * 3330: skipped["companion_above_1_percent"] += 1; continue
        b = {f: bounds(r, f) for f in FIELDS}
        for name, (C, exps) in RELATIONS.items():
            if any(b[f] is None for f in exps): continue
            # star and planet values must come from the same paper
            if any(f.startswith("st_") for f in exps) and r["st_refname"] != r["pl_refname"]: continue
            checked[name] += 1
            cl, ch = floor_unit(C * (1 - SLACK)), ceil_unit(C * (1 + SLACK))
            if product(b, exps, 0, 1) > ch * product(b, exps, 1, -1): d = "too_big"
            elif product(b, exps, 1, 1) < cl * product(b, exps, 0, -1): d = "too_small"
            else: continue
            ratio = product(b, exps, 2, 1) / product(b, exps, 2, -1) / C
            url = re.search(r"href=(\S+)", r["pl_refname"])
            certs.append(dict(planet=r["pl_name"], star=r["hostname"], paper=text(r["pl_refname"]), url=url and url[1],
                              default_set=r["default_flag"] == "1", relation=name, exponents=exps,
                              constant=[dec(cl), dec(ch)],
                              reported={f: dec(b[f][2]) for f in exps}, bounds={f: [dec(b[f][0]), dec(b[f][1])] for f in exps},
                              direction=d, ratio="%.4g" % float(ratio)))
    certs.sort(key=lambda c: (c["paper"], c["planet"], c["relation"]))
    seen, uniq = set(), []
    for c in certs:                                # the archive repeats a few parameter sets
        k = json.dumps(c)
        if k not in seen: seen.add(k); uniq.append(c)
    for i, c in enumerate(uniq): c["id"] = f"exo-{i+1:03d}"
    with open(f"{out}/certificates.jsonl", "w") as f:
        for c in uniq: f.write(json.dumps({"id": c.pop("id"), **c}, ensure_ascii=False) + "\n")
    s = dict(rows=rows, skipped=skipped, checked=checked, contradictions={k: sum(c["relation"] == k for c in uniq) for k in RELATIONS},
             certificates=len(uniq), papers=len({c["paper"] for c in uniq}))
    json.dump(s, open(f"{out}/summary.json", "w"), indent=1); print(json.dumps(s, indent=1))


main(*sys.argv[1:3])
