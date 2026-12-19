"""Make the sample purchase-order dataset for the vendor scorecard.

    py src/generate_data.py

8 vendors, Jan-Dec 2025, one row per purchase-order line (about 1.05 million lines on
about 210,000 POs). Fixed seed, so the output is the same every run.

Two vendors are set up with persistent problems:
  V03 Nova Electronics Supply - high defect rate, getting worse each quarter
  V08 Delta Precision Parts   - late on about half its POs, often by a week or more
One more has a smaller pricing problem:
  V04 Kaveri Polymers         - started invoicing above the agreed price from July

Output: data/vendor_orders.csv.gz (gzip with a fixed timestamp, so the file is byte-identical
every run) and data/vendors.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
rng = np.random.default_rng(26)

# id, name, category, contract lead time (days), POs per year, catalogue size,
# price range (Rs), qty per line range,
# on-time probability by quarter, defect rate by quarter,
# price-compliance probability (Jan-Jun, Jul-Dec), late days range
VENDORS = [
    ("V01", "Shree Packaging Works", "Packaging", 7, 30000, 60, (18, 45), (100, 400),
     (0.94,) * 4, (0.008,) * 4, (0.96, 0.96), (1, 3)),
    ("V02", "Apex Steel Components", "Raw Materials", 14, 25000, 80, (180, 420), (10, 60),
     (0.90,) * 4, (0.010,) * 4, (0.94, 0.94), (1, 4)),
    ("V03", "Nova Electronics Supply", "Electronic Components", 21, 27000, 150, (150, 900), (5, 40),
     (0.96,) * 4, (0.040, 0.055, 0.070, 0.085), (0.95, 0.95), (1, 4)),
    ("V04", "Kaveri Polymers", "Raw Materials", 10, 28000, 50, (95, 160), (40, 160),
     (0.93,) * 4, (0.009,) * 4, (0.96, 0.32), (1, 3)),
    ("V05", "Bharat Fasteners", "Hardware", 7, 32000, 200, (2, 12), (500, 2500),
     (0.95,) * 4, (0.005,) * 4, (0.97, 0.97), (1, 2)),
    ("V06", "Meridian Chemicals", "Chemicals", 12, 22000, 70, (140, 380), (10, 60),
     (0.91,) * 4, (0.009,) * 4, (0.94, 0.94), (1, 3)),
    ("V07", "Orion Tooling Co", "Hardware", 14, 18000, 120, (800, 2500), (2, 12),
     (0.93,) * 4, (0.010,) * 4, (0.96, 0.96), (1, 3)),
    ("V08", "Delta Precision Parts", "Machined Parts", 18, 26000, 90, (450, 1400), (4, 25),
     (0.58, 0.52, 0.47, 0.43), (0.014,) * 4, (0.93, 0.93), (3, 20)),
]

START, END = np.datetime64("2025-01-01"), np.datetime64("2025-12-31")
DAYS = np.arange(START, END + 1)
WORKDAYS = DAYS[pd.DatetimeIndex(DAYS).weekday < 6]  # Mon-Sat


def vendor_lines(v):
    (vid, name, cat, lead, n_po, n_items, (plo, phi), (qlo, qhi),
     ontime, defects, pc, (llo, lhi)) = v

    # item catalogue with a contract price per item for the year
    item_ids = np.array([f"{vid}-SKU{i:03d}" for i in range(1, n_items + 1)])
    item_price = np.round(rng.uniform(plo, phi, n_items), 2)

    # purchase orders
    od = np.sort(rng.choice(WORKDAYS, n_po))
    month = pd.DatetimeIndex(od).month.values
    qtr = (month - 1) // 3
    # month-to-month wobble so trends are not perfectly smooth
    m_late = np.exp(rng.normal(0, 0.12, 12))[month - 1]
    m_def = np.exp(rng.normal(0, 0.10, 12))[month - 1]
    p_on = 1 - (1 - np.array(ontime)[qtr]) * m_late
    late = rng.random(n_po) > p_on
    early = rng.choice([0, 0, 0, 1, 1, 2, 3], n_po)
    late_days = rng.integers(llo, lhi + 1, n_po)
    promised = od + np.timedelta64(lead, "D")
    delivery = promised + np.where(late, late_days, -early).astype("timedelta64[D]")

    # lines: 1-9 per PO, about 5 on average
    n_lines = rng.integers(1, 10, n_po)
    po_idx = np.repeat(np.arange(n_po), n_lines)
    line_no = np.concatenate([np.arange(1, k + 1) for k in n_lines])
    n = len(po_idx)
    item = rng.integers(0, n_items, n)
    agreed = item_price[item]
    qty = rng.integers(qlo, qhi + 1, n)

    h2 = month[po_idx] >= 7
    comply = rng.random(n) < np.where(h2, pc[1], pc[0])
    disc = rng.choice([1, 1, 1, 1, 0.99, 0.98], n)
    over = rng.uniform(1.04, 1.10, n)
    unit = np.round(agreed * np.where(comply, disc, over), 2)

    rate = np.array(defects)[qtr[po_idx]] * m_def[po_idx] * rng.lognormal(0, 0.5, n)
    defect = np.minimum(qty, rng.binomial(qty, np.clip(rate, 0, 1)))

    return pd.DataFrame({
        "PO": po_idx, "LineNo": line_no, "VendorID": vid, "VendorName": name, "Category": cat,
        "ItemID": item_ids[item],
        "OrderDate": od[po_idx], "PromisedDate": promised[po_idx], "DeliveryDate": delivery[po_idx],
        "OrderQty": qty, "DefectQty": defect, "UnitPrice": unit, "AgreePrice": agreed,
    }), {"VendorID": vid, "VendorName": name, "Category": cat, "ContractLeadTimeDays": lead,
         "Items": n_items}


def main():
    parts, vendors = zip(*(vendor_lines(v) for v in VENDORS))
    df = pd.concat(parts, ignore_index=True)
    # orders only count if delivered inside the year
    df = df[df.DeliveryDate <= END]
    df["LeadTimeDays"] = (df.DeliveryDate - df.OrderDate).dt.days
    # PO numbers in date order across all vendors
    po_key = df.VendorID + "-" + df.PO.astype(str)
    first = df.groupby(po_key, sort=False).OrderDate.transform("first")
    order = pd.DataFrame({"k": po_key, "d": first}).drop_duplicates("k").sort_values(["d", "k"])
    po_num = pd.Series(np.arange(1, len(order) + 1), index=order.k.values)
    df["OrderID"] = "PO-25-" + po_key.map(po_num).astype(str).str.zfill(6)
    df = df.sort_values(["OrderID", "LineNo"])
    for c in ("OrderDate", "PromisedDate", "DeliveryDate"):
        df[c] = df[c].dt.strftime("%Y-%m-%d")
    cols = ["OrderID", "LineNo", "VendorID", "VendorName", "Category", "ItemID", "OrderDate", "PromisedDate",
            "DeliveryDate", "OrderQty", "DefectQty", "UnitPrice", "AgreePrice", "LeadTimeDays"]
    out = ROOT / "data"
    out.mkdir(exist_ok=True)
    df[cols].to_csv(out / "vendor_orders.csv.gz", index=False, lineterminator="\n",
                    compression={"method": "gzip", "mtime": 0})
    pd.DataFrame(vendors).to_csv(out / "vendors.csv", index=False, lineterminator="\n")
    print(f"{len(df):,} order lines on {df.OrderID.nunique():,} POs, {len(vendors)} vendors -> data/")


if __name__ == "__main__":
    main()
