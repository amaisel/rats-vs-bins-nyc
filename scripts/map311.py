"""Neighbourhood maps of 311 rat reports since 2018 (exploratory; replaces the draft 311 maps).

What is mapped: different addresses that reported a rat sighting in a 12-month year, per 1,000 homes.
Counting addresses, not calls, keeps one frequent caller from colouring a whole neighbourhood.
Years run September to August and are named for the year they end in. The map stops at August 2025,
because rat reports filed through the 311 app are missing from September 16, 2025 to July 28, 2026
(scripts/app_gap.py). The line chart shows phone and web reports alone for that last year.

Inputs: data/raw/sr311_rodent_to_2026-09.csv.gz, data/raw/nta2020.geojson, and homes per
neighbourhood (PLUTO `unitsres`) from outputs/maps/nta_change_2018_19_vs_2024_25.csv
Outputs: outputs/maps/rat_reports_change.png, rat_reports_by_neighbourhood.csv, rat_reports_notes.json,
         rat_reports_map.html (interactive, self-contained)
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import pandas as pd
import shapely
from scipy.stats import norm

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_panels as B  # noqa: E402
import maps as M  # noqa: E402
import ratlib as R  # noqa: E402

OUT = M.OUT
YEARS = list(range(2018, 2026))
EARLY, PEAK, LATE = (2018, 2019), (2022, 2023), (2025,)
MIN_HOMES = 1000
MIN_REPORTS = 20  # addresses a year, summed over the two periods being compared
BLUE, GREY, RED = "#2a78d6", "#f0efec", "#e34948"


def counts(sr: pd.DataFrame, names: list[str], geoms: list, years: list[int] = YEARS) -> tuple[pd.DataFrame, pd.Series]:
    """Different reporting addresses by neighbourhood and September-August year, and their citywide sum."""
    sr = sr.drop_duplicates("unique_key")
    sr = sr[sr["descriptor"].fillna("").str.strip().str.lower() == "rat sighting"].copy()
    d = pd.to_datetime(sr["created_date"], errors="coerce")
    sr["year"] = d.dt.year + (d.dt.month >= 9)
    sr = sr[sr["year"].isin(years)].copy()
    sr["loc"] = [R.location_key(a, x, y) for a, x, y in zip(sr["incident_address"], sr["latitude"], sr["longitude"])]
    sr["nta"] = B.assign(sr["latitude"], sr["longitude"], names, geoms)
    sr = sr[(sr["loc"] != "") & sr["nta"].notna()].drop_duplicates(["nta", "year", "loc"])
    c = sr.groupby(["nta", "year"]).size().unstack(fill_value=0).reindex(index=names, columns=years, fill_value=0)
    return c, c.sum()


def dispersion(c: pd.DataFrame) -> float:
    """Extra year-to-year noise beyond Poisson, from pairs of neighbouring years."""
    chi, df = 0.0, 0
    for a, b in (EARLY, PEAK, (2024, 2025)):
        x = c[[a, b]].values.astype(float)
        e = np.outer(x.sum(axis=1), x.sum(axis=0) / x.sum())
        ok = e.min(axis=1) >= 5
        chi += (((x - e) ** 2 / np.where(e > 0, e, 1))[ok]).sum()
        df += ok.sum() - 1
    return max(chi / df, 1.0)


def change(c: pd.DataFrame, homes: pd.Series, a: tuple, b: tuple, phi: float) -> pd.DataFrame:
    x, y = c[list(a)].mean(axis=1), c[list(b)].mean(axis=1)
    ok = (homes >= MIN_HOMES) & (x + y >= MIN_REPORTS)
    lr = np.log((y + 0.5) / (x + 0.5)).where(ok)
    se = np.sqrt(phi * (1 / (len(a) * (x + 0.5)) + 1 / (len(b) * (y + 0.5))))
    p = pd.Series(2 * norm.sf(np.abs(lr / se)), index=c.index).where(ok)
    return pd.DataFrame({"pct": np.exp(lr) - 1, "lr": lr, "p": p, "clear": M.bh(p.values)}, index=c.index)


def figure(geoms, city, phone_web, up, down, path) -> None:
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
    cm = LinearSegmentedColormap.from_list("rb", [BLUE, GREY, RED])
    cm.set_bad("#d9d8d4")
    lim = np.log(2.5)
    nrm = TwoSlopeNorm(0, -lim, lim)
    ink, ink2 = "#0b0b0b", "#52514e"
    fig = plt.figure(figsize=(13, 9.6), facecolor="#fcfcfb")
    fig.text(.04, .955, "Rat reports rose across most of New York by 2022–23. By 2025 they had started to ease.",
             fontsize=16.5, color=ink, weight="bold")
    fig.text(.04, .925, "Change in the number of addresses reporting a rat sighting to 311. Outlined neighborhoods changed by more than normal year-to-year noise.",
             fontsize=11, color=ink2)
    ax = fig.add_axes([.06, .745, .88, .135], facecolor="#fcfcfb")
    ax.plot(YEARS, city.values / 1000, color=BLUE, lw=2, marker="o", ms=6)
    ax.plot(phone_web.index, phone_web.values / 1000, color="#1baf7a", lw=2, marker="o", ms=6)
    ax.axvspan(2025.5, 2026.5, color=GREY, lw=0)
    ax.text(2026, city.max() / 1000 * 1.12, "311 app rat reports\nmissing", ha="center", va="center", fontsize=9, color=ink2)
    ax.annotate(f"{phone_web[2026] / 1000:.1f}k", (2026, phone_web[2026] / 1000), xytext=(0, 9), textcoords="offset points", ha="center", color=ink, fontsize=10)
    ax.text(2019, city[2019] / 1000 + 1.6, "All reports", ha="center", color=ink2, fontsize=9.5)
    ax.text(2019, phone_web[2019] / 1000 - 4.2, "Phone and web only", ha="center", color=ink2, fontsize=9.5)
    ax.set_xlim(2017.7, 2026.5)
    for yr in (2018, 2022, 2025):
        ax.annotate(f"{city[yr] / 1000:.1f}k", (yr, city[yr] / 1000), xytext=(0, 9), textcoords="offset points", ha="center", color=ink, fontsize=10, bbox={"fc": fig.get_facecolor(), "ec": "none", "pad": 1})
    ax.set_ylim(0, city.max() / 1000 * 1.3)
    ax.set_xticks([*YEARS, 2026])
    ax.tick_params(length=0, colors=ink2)
    ax.grid(axis="y", color="#e1e0d9", lw=.8)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title("Addresses reporting rats citywide (thousands), years ending in August", loc="left", fontsize=10.5, color=ink2)
    pc = None
    for x0, ch, t in ((.02, up, "The rise: 2018–19 to 2022–23"), (.51, down, "Since then: 2022–23 to 2025")):
        a2 = fig.add_axes([x0, .13, .47, .56])
        pc = M.draw(a2, geoms, np.clip(ch["lr"].values, -lim, lim), cm, nrm, highlight=ch["clear"].values)
        a2.set_title("")
        n_up, n_dn = int((ch["clear"] & (ch["lr"] > 0)).sum()), int((ch["clear"] & (ch["lr"] < 0)).sum())
        a2.text(0, .97, t, transform=a2.transAxes, fontsize=13, color=ink, weight="bold")
        a2.text(0, .925, f"{n_up} clearly up, {n_dn} clearly down, of {int(ch['lr'].notna().sum())}", transform=a2.transAxes, fontsize=10.5, color=ink2)
    cax = fig.add_axes([.35, .098, .3, .014])
    cb = fig.colorbar(pc, cax=cax, orientation="horizontal")
    tk = [.4, .6, 1, 1.5, 2.5]
    cb.set_ticks([np.log(t) for t in tk])
    cb.set_ticklabels(["−60%", "−40%", "no change", "+50%", "+150%"])
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=0, colors=ink2)
    fig.text(.04, .022, "These are reports, not rats: they also move with how readily people call 311. Gray: under 1,000 homes or too few reports. White: parks and airports.\n"
             "Up to about 1 in 10 outlined neighborhoods could be a false alarm. Source: NYC Open Data, 311 requests, September 2017 to August 2026.", fontsize=9, color=ink2)
    fig.savefig(path, dpi=170, facecolor=fig.get_facecolor())
    plt.close(fig)


def svg_paths(geoms) -> tuple[list[str], int, int]:
    x0, x1, y0, y1, w = -74.26, -73.69, 40.49, 40.92, 900
    kx = w / (x1 - x0)
    ky = kx / np.cos(np.radians(40.7))
    paths = []
    for g in geoms:
        g = shapely.simplify(g, 0.0003)
        d = ""
        for poly in ([g] if g.geom_type == "Polygon" else g.geoms):
            for ring in [poly.exterior, *poly.interiors]:
                pts = [f"{(x - x0) * kx:.1f} {(y1 - y) * ky:.1f}" for x, y in ring.coords]
                d += "M" + "L".join(pts) + "Z"
        paths.append(d)
    return paths, w, int((y1 - y0) * ky)


def main() -> None:
    names, geoms, meta = M.load_ntas()
    homes = pd.read_csv(OUT / "nta_change_2018_19_vs_2024_25.csv", index_col=0)["units"].reindex(names)
    sr = pd.read_csv(B.RAW / "sr311_rodent_to_2026-09.csv.gz", dtype=str)
    c, city = counts(sr, names, geoms)
    _, phone_web = counts(sr[sr["open_data_channel_type"] != "MOBILE"], names, geoms, [*YEARS, 2026])
    phi = dispersion(c)
    up, down = change(c, homes, EARLY, PEAK, phi), change(c, homes, PEAK, LATE, phi)
    net = change(c, homes, EARLY, LATE, phi)
    rate = c.div(homes.where(homes >= MIN_HOMES), axis=0) * 1000
    t = pd.concat([meta.loc[names, ["name", "boro"]], homes.rename("homes"), c.add_prefix("addresses_"),
                   rate.round(2).add_prefix("per_1000_homes_")], axis=1)
    for k, ch in (("rise", up), ("since_peak", down), ("net", net)):
        t[f"{k}_pct"], t[f"{k}_p"], t[f"{k}_clear"] = ch["pct"].round(3), ch["p"].round(4), ch["clear"]
    t.to_csv(OUT / "rat_reports_by_neighbourhood.csv")
    notes = {"city_addresses_by_year": city.to_dict(), "phone_web_addresses_by_year": phone_web.to_dict(), "dispersion": round(phi, 2)}
    for k, ch in (("rise", up), ("since_peak", down), ("net", net)):
        notes[k] = {"tested": int(ch["lr"].notna().sum()), "up": int((ch["lr"] > 0).sum()), "down": int((ch["lr"] < 0).sum()),
                    "clearly_up": int((ch["clear"] & (ch["lr"] > 0)).sum()), "clearly_down": int((ch["clear"] & (ch["lr"] < 0)).sum())}
    (OUT / "rat_reports_notes.json").write_text(json.dumps(notes, indent=1))
    print(json.dumps(notes, indent=1))
    figure(geoms, city, phone_web, up, down, OUT / "rat_reports_change.png")
    paths, w, h = svg_paths(geoms)
    num = lambda s, r: [None if pd.isna(v) else round(float(v), r) for v in s]
    data = {"years": YEARS, "city": [int(v) for v in city], "cityRate": num(c.sum() / homes.sum() * 1000, 2), "w": w, "h": h, "n": [
        {"name": meta.loc[k, "name"], "boro": meta.loc[k, "boro"], "d": p, "c": [int(v) for v in c.loc[k]], "r": num(rate.loc[k], 2),
         "up": num([up["pct"][k]], 3)[0], "dn": num([down["pct"][k]], 3)[0], "uc": bool(up["clear"][k]), "dc": bool(down["clear"][k])}
        for k, p in zip(names, paths)]}
    tpl = (pathlib.Path(__file__).parent / "map311_template.html").read_text()
    (OUT / "rat_reports_map.html").write_text(tpl.replace("/*DATA*/null", json.dumps(data, separators=(",", ":"), ensure_ascii=False)))


if __name__ == "__main__":
    main()
