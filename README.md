# Supplier Performance Scorecard

Which suppliers are costing service, which are getting worse, and what would moving volume do? An analysis of invented purchase orders with control-chart alerts, a risk ranking and a dual-sourcing what-if.

All data is generated (`src/data.py`, fixed seed): 8 suppliers, 18 months, about 3,500 order lines. A few patterns are planted on purpose (one supplier slowly degrades, one improves, one is erratic, one raises prices) so the tests can check that the analysis finds them and does not invent problems elsewhere. No real company is represented.

## The business problem

Averages hide trends. A supplier at 79% on-time-in-full might be steady or sliding, and the response differs. Buyers also have limited time, so the list needs ranking by what matters: how much is spent, how often the supplier misses, and how unpredictable lead time is.

## Approach

- **Metrics** (`src/metrics.py`): on-time, fill rate, OTIF (on time and at least 95% filled), lead time and its coefficient of variation, spend.
- **Alerts.** A p-chart (3 sigma, limits from the first 6 months) on monthly late rate. A CUSUM on monthly average days late, which finds slow drift that a single bad month would not show.
- **Risk score.** Spend share x miss rate x (1 + lead-time CV). Deliberately simple and untuned, so a buyer can see why a supplier ranks where it does.
- **What-if.** Move a share of one supplier's orders to another in the same category. Estimates late orders avoided and the unit-cost difference. It refuses cross-category moves.
- **Report.** One page with a table and a sparkline per supplier.

## Run it

Python 3.9+, standard library only.

```
python3 run.py                                 # writes output/scorecard.csv and output/report.html
python3 -B -m unittest discover -s tests -q    # 11 tests
```

## What the sample run shows

- The planted degradation (S3, electronics) is flagged by both the p-chart and the CUSUM and tops the risk ranking.
- The stable suppliers raise no alerts; a test checks this, so alerts are not noise.
- The what-if for moving half of S3 to S4 avoids roughly 30 late orders but costs about $320k more in unit price over 18 months. The trade-off is the point; the numbers are invented.

## Limits

- Control charts assume a stable baseline period. A supplier that was already bad in the first 6 months will not alert.
- The what-if assumes the alternate supplier keeps its own late rate at higher volume, which is optimistic.
- Risk weights are not calibrated against real outcomes.
- Price changes (one supplier raises prices in the data) are not yet part of the score.
