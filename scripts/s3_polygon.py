"""Build data/s3_polygon.geojson (plan S3): corners = centerline intersections of Broadway and
Amsterdam Avenue with W 142nd and W 153rd Streets; quadrilateral buffered 60 m outward."""
from __future__ import annotations

import json
import pathlib

import numpy as np
from shapely.geometry import MultiLineString, Polygon, mapping, shape
from shapely.ops import unary_union

ROOT = pathlib.Path(__file__).resolve().parents[1]
LAT0 = 40.83
KX, KY = 111_320 * np.cos(np.radians(LAT0)), 110_540  # metres per degree


def main() -> None:
    gj = json.loads((ROOT / "data/raw/centerline_s3.geojson").read_text())
    lines: dict[str, list] = {}
    for f in gj["features"]:
        name = f["properties"]["full_street_name"].upper()
        lines.setdefault(name, []).append(shape(f["geometry"]))
    u = {k: unary_union(v) for k, v in lines.items()}

    def corner(a: str, b: str):
        p = u[a].intersection(u[b])
        pts = [p] if p.geom_type == "Point" else list(getattr(p, "geoms", []))
        assert pts, (a, b)
        return (float(np.mean([q.x for q in pts])), float(np.mean([q.y for q in pts])))

    c = [corner("BROADWAY", "WEST 142 STREET"), corner("AMSTERDAM AVENUE", "WEST 142 STREET"),
         corner("AMSTERDAM AVENUE", "WEST 153 STREET"), corner("BROADWAY", "WEST 153 STREET")]
    m = Polygon([((x - c[0][0]) * KX, (y - c[0][1]) * KY) for x, y in c]).buffer(60, join_style=2)
    poly = Polygon([(x / KX + c[0][0], y / KY + c[0][1]) for x, y in m.exterior.coords])
    out = {"type": "FeatureCollection", "features": [{"type": "Feature", "geometry": mapping(poly),
           "properties": {"corners_lonlat": c, "buffer_m": 60}}]}
    (ROOT / "data/s3_polygon.geojson").write_text(json.dumps(out, indent=2))
    print(json.dumps(c))


if __name__ == "__main__":
    main()
