"""Roll the 1M order lines up to one row per vendor per month for the Excel workbook.

    py src/summarise.py

Excel can't hold 1M rows with formulas on them (the sheet limit is 1,048,576 rows and the
file would crawl), so the workbook works from this summary instead. Every column is a plain
count or sum, so the KPIs and costs in Excel add up to exactly the same numbers you'd get
from the raw lines.

Output: data/vendor_monthly.csv (8 vendors x 12 months = 96 rows)
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def main():
    d = pd.read_csv(ROOT / "data" / "vendor_orders.csv.gz",
                    parse_dates=["OrderDate", "PromisedDate", "DeliveryDate"],
                    dtype={"VendorID": "category", "VendorName": "category", "Category": "category"})
    days_late = (d.DeliveryDate - d.PromisedDate).dt.days.clip(lower=0)
    line_value = d.OrderQty * d.AgreePrice
    d = d.assign(
        Month=d.OrderDate.dt.strftime("%Y-%m"),
        Quarter="Q" + d.OrderDate.dt.quarter.astype(str),
        OnTime=(d.DeliveryDate <= d.PromisedDate).astype(int),
        PriceOK=(d.UnitPrice <= d.AgreePrice).astype(int),
        Spend=d.OrderQty * d.UnitPrice,
        DefectValue=d.DefectQty * d.AgreePrice,                    # x defect cost multiplier in Excel
        Overpay=(d.UnitPrice - d.AgreePrice).clip(lower=0) * d.OrderQty,
        LateDayValue=days_late * line_value,                       # x late cost % per day in Excel
        LateLines=(days_late > 0).astype(int),
        DaysLate=days_late,
    )
    g = d.groupby(["VendorID", "VendorName", "Category", "Month", "Quarter"], observed=True)
    m = g.agg(
        Lines=("OrderID", "size"), POs=("OrderID", "nunique"), OnTimeLines=("OnTime", "sum"),
        LateLines=("LateLines", "sum"), DaysLateSum=("DaysLate", "sum"),
        OrderQty=("OrderQty", "sum"), DefectQty=("DefectQty", "sum"), PriceOKLines=("PriceOK", "sum"),
        LeadDaysSum=("LeadTimeDays", "sum"), Spend=("Spend", "sum"), DefectValue=("DefectValue", "sum"),
        Overpay=("Overpay", "sum"), LateDayValue=("LateDayValue", "sum"),
    ).reset_index()
    for c in ("Spend", "DefectValue", "Overpay", "LateDayValue"):
        m[c] = m[c].round(2)
    m.to_csv(ROOT / "data" / "vendor_monthly.csv", index=False, lineterminator="\n")

    # quick check, printed
    v = m.groupby(["VendorID", "VendorName"], observed=True).sum(numeric_only=True)
    k = pd.DataFrame({
        "Lines": v.Lines, "Spend_Cr": v.Spend / 1e7,
        "OnTime%": v.OnTimeLines / v.Lines * 100, "Defect%": v.DefectQty / v.OrderQty * 100,
        "PriceOK%": v.PriceOKLines / v.Lines * 100, "AvgLead": v.LeadDaysSum / v.Lines,
        "Cost_L": (v.DefectValue * 1.5 + v.Overpay + v.LateDayValue * 0.01) / 1e5,
    })
    pd.set_option("display.width", 200)
    print(f"{len(d):,} lines -> {len(m)} vendor-month rows -> data/vendor_monthly.csv\n")
    print(k.round(2).to_string())
    print(f"\nTotal spend Rs {v.Spend.sum() / 1e7:,.1f} Cr, cost of non-compliance Rs {k.Cost_L.sum():,.1f} L")


if __name__ == "__main__":
    main()
