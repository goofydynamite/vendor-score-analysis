# Vendor Scorecard Analysis

Which vendors keep underperforming on quality, lead time and price, and what is it costing us?

Work in progress. So far:

- `src/generate_data.py` makes a simulated purchase-order dataset: 8 vendors, Jan-Dec 2025, about 1 million order lines.
- `data/vendor_orders.csv.gz` is the generated order lines, `data/vendors.csv` is the vendor list with contract lead times.
- `src/summarise.py` rolls the order lines up to one row per vendor per month (`data/vendor_monthly.csv`, 96 rows) and prints the 4 KPIs per vendor: on-time rate, defect rate, price compliance and average lead time.
- `excel/vendor_scorecard.xlsx` ranks the 8 vendors on a weighted composite score (bottom 2 in red) and puts a rupee number on the problems: defects, paying above the agreed price and late deliveries. Everything is a live formula on the Monthly sheet, and the weights and cost assumptions are inputs on the Notes sheet.
- `tableau/Vendor Scorecard.twbx` has two dashboards: the scorecard (KPI tiles, ranking, cost by vendor, each KPI by vendor) and the 3 problem vendors by quarter. Opens in Tableau Public.

The monthly file only has counts and sums, so the KPIs worked out from it are exact, and it is small enough for Excel.

![Vendor scorecard dashboard](reports/dashboard_scorecard.png)

![Problem vendors by quarter](reports/dashboard_trends.png)

Data is simulated and the vendor names are made up.

## How to run

```
pip install -r requirements.txt
python src/generate_data.py
python src/summarise.py
```

Then open `excel/vendor_scorecard.xlsx`.

Next: the written recommendation.
