# Vendor Scorecard Analysis

Which vendors keep underperforming on quality, lead time and price, and what is it costing us?

Work in progress. So far:

- `src/generate_data.py` makes a simulated purchase-order dataset: 8 vendors, Jan-Dec 2025, about 1 million order lines.
- `data/vendor_orders.csv.gz` is the generated order lines, `data/vendors.csv` is the vendor list with contract lead times.

Data is simulated and the vendor names are made up.

## How to run

```
pip install -r requirements.txt
python src/generate_data.py
```

Next: KPIs per vendor, an Excel ranking table, a Tableau dashboard and a written recommendation.
