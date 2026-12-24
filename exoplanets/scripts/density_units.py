#!/usr/bin/env python3
"""Compare stellar density with mass/radius^3 for each paper in the archive table.
usage: density_units.py ps.csv OUTDIR   (medians only; this is evidence, not a proof)"""
import csv, re, sys, statistics as st
by, ful = {}, {}
for r in csv.DictReader(open(sys.argv[1], newline="")):
    if not (r["st_dens"] and r["st_mass"] and r["st_rad"]) or float(r["st_rad"]) <= 0 or float(r["st_mass"]) <= 0: continue
    p = re.sub("<[^>]*>", "", r["st_refname"]).replace("&amp;", "&").strip()
    e = 1.41 * float(r["st_mass"]) / float(r["st_rad"]) ** 3
    by.setdefault(p, {})[r["hostname"]] = float(r["st_dens"]) / e
    if p == "Fulton & Petigura 2018": ful[r["hostname"]] = (r["st_mass"], r["st_rad"], r["st_dens"], e)
w = csv.writer(open(sys.argv[2] + "/density_ratio_by_paper.csv", "w", newline=""))
w.writerow(["paper", "stars", "median_listed_over_expected"])
for p, v in sorted(by.items(), key=lambda x: -len(x[1])):
    if len(v) >= 10: w.writerow([p, len(v), "%.3f" % st.median(v.values())])
w = csv.writer(open(sys.argv[2] + "/fulton_petigura_2018_density.csv", "w", newline=""))
w.writerow(["star", "mass_msun", "radius_rsun", "listed_density_g_cm3", "density_from_mass_and_radius_g_cm3", "listed_density_if_solar_units_g_cm3"])
for h, (m, r, d, e) in sorted(ful.items()): w.writerow([h, m, r, d, "%.3f" % e, "%.3f" % (float(d) * 1.41)])
print(len(ful), "stars, median", st.median(by["Fulton & Petigura 2018"].values()))
