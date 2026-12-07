import sys, csv, html
sys.path.insert(0, "src")
from pathlib import Path
from data import generate
from metrics import enrich, scorecard, monthly_series, dual_source

rows = enrich(generate())
card = scorecard(rows)
Path("output").mkdir(exist_ok=True)
with open("output/scorecard.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(card[0])); w.writeheader(); w.writerows(card)


def spark(vals, w=160, h=28):
    lo, hi = min(vals), max(vals); span = (hi - lo) or 1
    pts = " ".join(f"{i * w / (len(vals) - 1):.1f},{h - (v - lo) / span * h:.1f}" for i, v in enumerate(vals))
    return f'<svg width={w} height={h + 4}><polyline fill=none stroke="#2f6f9f" stroke-width=2 points="{pts}"/></svg>'


trs = ""
for c in card:
    _, late, _ = monthly_series(rows, c["supplier"], "late_days")
    trs += (f"<tr><td>{c['supplier']}</td><td>{c['category']}</td><td>${c['spend']:,}</td><td>{c['otif']:.0%}</td>"
            f"<td>{c['lead_cv']:.2f}</td><td>{c['late_alerts']}</td><td>{c['drift_month'] or ''}</td><td>{spark(late)}</td><td><b>{c['risk']}</b></td></tr>")
top = card[0]["supplier"]
wi = dual_source(rows, "S3", "S4", 0.5)
Path("output/report.html").write_text(f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Supplier scorecard (synthetic)</title><style>body{{font:15px system-ui;max-width:980px;margin:24px auto;padding:0 16px;color:#1b1f24}}
table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid #ddd;padding:6px;text-align:left}}.n{{color:#555;font-size:13px}}</style>
<h1>Supplier scorecard</h1><p class=n>Invented purchase orders, 8 suppliers, 18 months. Sorted by risk score (spend share x miss rate x lead-time volatility). Sparkline = monthly average days late.</p>
<table><tr><th>Supplier</th><th>Category</th><th>Spend</th><th>OTIF</th><th>Lead CV</th><th>Late-rate alerts</th><th>Drift flagged</th><th>Days late by month</th><th>Risk</th></tr>{trs}</table>
<h2>What if half of S3's orders went to S4?</h2><p>{wi['orders_moved']} orders moved, about {wi['late_orders_avoided']} fewer late orders, at an extra ${wi['extra_cost']:,} in unit cost over the period. A scenario on invented data, not a recommendation.</p>
<p class=n>Alerts: p-chart (3 sigma, baseline = first 6 months) on monthly late rate; drift: CUSUM on monthly average days late.</p>""")
for c in card: print(c["supplier"], f"{c['otif']:.0%}", c["late_alerts"], c["drift_month"], c["risk"])
print(wi)
