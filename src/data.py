"""Invented purchase-order lines for 8 suppliers over 18 months. Fixed seed.
Built-in patterns the analysis should find: S3 gets slower over time, S5 improves, S7 is erratic, S2 raises prices."""
import datetime as dt, random

SUPPLIERS = {  # id: (category, planned lead days, base late rate, price per unit, monthly orders)
    "S1": ("Packaging", 10, 0.05, 2.0, 30), "S2": ("Packaging", 12, 0.08, 2.2, 25),
    "S3": ("Electronics", 28, 0.10, 40.0, 20), "S4": ("Electronics", 21, 0.07, 44.0, 20),
    "S5": ("Apparel", 35, 0.30, 12.0, 15), "S6": ("Apparel", 30, 0.06, 13.5, 15),
    "S7": ("Consumables", 7, 0.15, 1.1, 40), "S8": ("Consumables", 9, 0.05, 1.3, 35)}
START = dt.date(2025, 1, 1)
MONTHS = 18


def generate(seed=21):
    rng = random.Random(seed)
    rows, n = [], 0
    for m in range(MONTHS):
        for sid, (cat, lead, late0, price, vol) in SUPPLIERS.items():
            late_rate = late0
            if sid == "S3":
                late_rate = min(0.6, late0 + 0.03 * max(0, m - 6))     # degrades from month 7
            if sid == "S5":
                late_rate = max(0.05, late0 - 0.015 * m)               # improves
            p = price * (1 + (0.012 * max(0, m - 8) if sid == "S2" else 0))
            for _ in range(rng.randint(int(vol * 0.8), int(vol * 1.2))):
                n += 1
                order = START + dt.timedelta(days=m * 30 + rng.randrange(30))
                promised = order + dt.timedelta(days=lead)
                late = rng.random() < late_rate * (2.0 if sid == "S7" and rng.random() < 0.5 else 1.0)
                delay = round(rng.uniform(1, 0.6 * lead)) if late else 0
                if sid == "S7" and rng.random() < 0.1:
                    delay += rng.randint(5, 12)
                qty = rng.choice([100, 250, 500, 1000])
                short = late and rng.random() < 0.4
                recv_qty = int(qty * rng.uniform(0.7, 0.95)) if short else qty
                rows.append({"po": f"PO{n:05d}", "supplier": sid, "category": cat, "order_date": order.isoformat(),
                             "promised_date": promised.isoformat(),
                             "received_date": (promised + dt.timedelta(days=delay)).isoformat(),
                             "qty_ordered": qty, "qty_received": recv_qty, "unit_price": round(p, 3)})
    return rows
