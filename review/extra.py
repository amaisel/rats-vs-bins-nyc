import json, numpy as np, pandas as pd
R = str(__import__("pathlib").Path(__file__).resolve().parents[1]) + "/"
import sys; sys.path.insert(0, R + "review"); from rv_lib import *
o2 = pd.read_csv(R + "review/rv_o2.csv"); p2 = pd.read_csv(R + "data/derived/o2_quarterly_a6.csv.gz")
mg2 = o2.merge(p2, left_on=["district", "q"], right_on=["district", "period"], how="outer").fillna(0)
print(mg2[((mg2.n_x != mg2.n_y) | (mg2.y_x != mg2.y_y)) & (mg2.q.astype(str) >= "2015")])
# rank 2024 and 2016-19 mean
o1["yr"] = o1.month.str[:4].astype(int)
yr = o1.groupby(["district", "yr"]).dedup.sum().unstack()
print("MN09 2024", yr.loc["MN09", 2024], "2016-19 mean", yr.loc["MN09", [2016, 2017, 2018, 2019]].mean(),
      "rank", yr[2024].rank(ascending=False, method="min")["MN09"])
# fake dates for MN09 (O1)
for s in ["2018-01", "2019-01"]:
    S = pd.Period(s, "M"); pre = M(str(S - 36), str(S - 8)); post = M(str(S), str(S + 11))
    W = W1[W1.index <= str(S + 11)]
    P = pool1(W, pre); m, _ = match(W, "MN09", P, pre)
    print("fake", s, did(L1, "MN09", m, pre, post, "month"))
# noise negative-control: MN09 vs its noise matched set, YoY windows
nc = pd.read_csv(R + "data/raw/sr311_negcontrols.csv"); nc["m"] = nc.month.str[:7]
nz = nc[nc.complaint_type == "Noise - Residential"]
ms = json.load(open(R + "outputs/results.json"))["negative_controls"]["noise_res"]["matched"]
inv = {"MANHATTAN": "MN", "BRONX": "BX", "BROOKLYN": "BK", "QUEENS": "QN", "STATEN ISLAND": "SI"}
nz = nz.assign(d=nz.community_board.str.extract(r"^(\d\d) (.*)$").apply(lambda r: f"{inv.get(r[1],'?')}{r[0]}", axis=1))
for a, b in [("2022-06", "2024-10"), ("2024-11", "2025-05"), ("2025-06", "2026-05")]:
    w = M(a, b)
    mm = nz[nz.d.isin(ms) & nz.m.isin(w)].n.sum() / len(w); mn = nz[(nz.d == "MN09") & nz.m.isin(w)].n.sum() / len(w)
    print(a, b, "MN09/mo", round(mn), "noise matched set/mo", round(mm))
cm = nz.groupby("m").n.sum(); print(cm[M("2024-01", "2025-03")].to_string())
