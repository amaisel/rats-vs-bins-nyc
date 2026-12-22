import sys, json, numpy as np, pandas as pd, statsmodels.api as sm
R=str(__import__("pathlib").Path(__file__).resolve().parents[1]) + "/"
o2=pd.read_csv(R+"review/rv_o2.csv").rename(columns={"q":"per"})
Q=lambda a,b:[str(p) for p in pd.period_range(a,b,freq="M")[::3]]
pre,post=Q("2022-06","2024-06"),Q("2025-06","2026-03")
m=json.load(open(R+"outputs/matched_set.json"))["O2_matched"]
d=o2[o2.district.isin(["MN09"]+m)&o2.per.isin(pre+post)]
X=sm.add_constant(pd.concat([pd.get_dummies(d.district,drop_first=True,dtype=float),pd.get_dummies(d.per,drop_first=True,dtype=float)],axis=1))
X["T"]=((d.district=="MN09")&d.per.isin(post)).astype(float)
e=np.column_stack([d.y,d.n-d.y])
for sc in [None,"X2"]:
    r=sm.GLM(e,X,family=sm.families.Binomial()).fit(scale=sc); print(sc, r.params["T"], r.bse["T"], r.scale)
# citywide share by period
s=lambda a,b: (lambda x: x.y.sum()/x.n.sum())(o2[o2.per.isin(Q(a,b))])
print("city first-initial share 2018-19", s("2017-12","2019-09"), "2024-25", s("2023-12","2025-09"))
