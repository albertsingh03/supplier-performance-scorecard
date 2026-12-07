"""Supplier metrics, control-chart alerts and a risk ranking."""
import datetime as dt, math, statistics
from collections import defaultdict


def d(s):
    return dt.date.fromisoformat(s)


def enrich(rows):
    out = []
    for r in rows:
        late_days = (d(r["received_date"]) - d(r["promised_date"])).days
        out.append({**r, "month": r["order_date"][:7], "late_days": max(0, late_days),
                    "on_time": int(late_days <= 0), "fill": r["qty_received"] / r["qty_ordered"],
                    "spend": r["qty_received"] * r["unit_price"],
                    "otif": int(late_days <= 0 and r["qty_received"] >= 0.95 * r["qty_ordered"]),
                    "lead_days": (d(r["received_date"]) - d(r["order_date"])).days})
    return out


def by_supplier_month(rows):
    g = defaultdict(list)
    for r in rows:
        g[(r["supplier"], r["month"])].append(r)
    return g


def monthly_series(rows, supplier, key):
    g = by_supplier_month([r for r in rows if r["supplier"] == supplier])
    months = sorted(m for (s, m) in g)
    return months, [statistics.fmean(x[key] for x in g[(supplier, m)]) for m in months], [len(g[(supplier, m)]) for m in months]


def p_chart_limits(p_bar, n, sigmas=3):
    """Shewhart p-chart limits for a proportion with subgroup size n."""
    se = math.sqrt(p_bar * (1 - p_bar) / n)
    return max(0.0, p_bar - sigmas * se), min(1.0, p_bar + sigmas * se)


def late_rate_alerts(rows, supplier, baseline_months=6):
    """Flag months where the late rate is above the upper control limit set from the first `baseline_months`."""
    months, ontime, ns = monthly_series(rows, supplier, "on_time")
    base = ontime[:baseline_months]
    p_bar = 1 - statistics.fmean(base)
    alerts = []
    for m, ot, n in list(zip(months, ontime, ns))[baseline_months:]:
        _, ucl = p_chart_limits(p_bar, n)
        if (1 - ot) > ucl:
            alerts.append(m)
    return alerts


def cusum_shift(values, baseline_n=6, k=0.5, h=4.0):
    """Upper CUSUM on standardised values. Returns the index where cumulative drift first exceeds h, or None.
    k is the slack (in standard deviations) ignored as noise; h is the decision threshold."""
    base = values[:baseline_n]
    mu, sd = statistics.fmean(base), statistics.pstdev(base) or 1e-9
    s = 0.0
    for i, v in enumerate(values):
        if i < baseline_n:
            continue
        s = max(0.0, s + (v - mu) / sd - k)
        if s > h:
            return i
    return None


def scorecard(rows):
    total = sum(r["spend"] for r in rows)
    out = []
    for sid in sorted({r["supplier"] for r in rows}):
        rs = [r for r in rows if r["supplier"] == sid]
        spend = sum(r["spend"] for r in rs)
        lead = [r["lead_days"] for r in rs]
        late_rate = 1 - statistics.fmean(r["on_time"] for r in rs)
        otif = statistics.fmean(r["otif"] for r in rs)
        cv = statistics.pstdev(lead) / statistics.fmean(lead)
        months, lates, _ = monthly_series(rows, sid, "late_days")
        out.append({"supplier": sid, "category": rs[0]["category"], "orders": len(rs), "spend": round(spend),
                    "spend_share": spend / total, "otif": otif, "late_rate": late_rate, "lead_cv": cv,
                    "late_alerts": len(late_rate_alerts(rows, sid)),
                    "drift_month": (lambda i: months[i] if i is not None else None)(cusum_shift(lates)),
                    "risk": risk_score(spend / total, 1 - otif, cv)})
    return sorted(out, key=lambda r: -r["risk"])


def risk_score(spend_share, miss_rate, lead_cv):
    """Exposure x unreliability x volatility, scaled to read 0-100 on this data.
    Simple on purpose: a product of three things a buyer already understands. Weights are not tuned."""
    return round(100 * spend_share * miss_rate * (1 + lead_cv) * 4, 2)


def dual_source(rows, from_sid, to_sid, share, premium=None):
    """What if `share` of from_sid's volume moved to to_sid, a supplier in the same category?
    Expected late orders change = volume moved x (late rate difference). Cost change uses the unit-price gap."""
    a = [r for r in rows if r["supplier"] == from_sid]
    b = [r for r in rows if r["supplier"] == to_sid]
    if a[0]["category"] != b[0]["category"]:
        raise ValueError("suppliers are in different categories")
    moved = len(a) * share
    late_a = 1 - statistics.fmean(r["on_time"] for r in a)
    late_b = 1 - statistics.fmean(r["on_time"] for r in b)
    units = sum(r["qty_received"] for r in a) * share
    price_gap = statistics.fmean(r["unit_price"] for r in b) - statistics.fmean(r["unit_price"] for r in a) if premium is None else premium
    return {"orders_moved": round(moved, 1), "late_orders_avoided": round(moved * (late_a - late_b), 1),
            "extra_cost": round(units * price_gap)}
