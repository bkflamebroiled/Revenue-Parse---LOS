import os
import sys
from pathlib import Path

import pandas as pd

from energylink_parser import extract_pdf_text, parse_energylink, records_to_rows


def safe_div(a, b):
    try:
        if pd.isna(a) or pd.isna(b) or b == 0:
            return None
        return a / b
    except Exception:
        return None


def add_metrics(df: pd.DataFrame) -> pd.DataFrame:
    # Owner metrics
    df["owner_realized_price"] = df.apply(lambda r: safe_div(r.get("owner_value"), r.get("owner_volume")), axis=1)
    df["owner_deduct_per_unit"] = df.apply(lambda r: safe_div(r.get("owner_deductions_total"), r.get("owner_volume")), axis=1)
    df["owner_tax_per_unit"] = df.apply(lambda r: safe_div(r.get("owner_taxes_total"), r.get("owner_volume")), axis=1)
    df["owner_netback_per_unit"] = df.apply(lambda r: safe_div(r.get("owner_net"), r.get("owner_volume")), axis=1)

    # Property/operator metrics (the “economics in their shoes”)
    df["property_realized_price"] = df.apply(lambda r: safe_div(r.get("property_value"), r.get("property_volume")), axis=1)
    df["property_deduct_per_unit"] = df.apply(lambda r: safe_div(r.get("property_deductions_total"), r.get("property_volume")), axis=1)
    df["property_tax_per_unit"] = df.apply(lambda r: safe_div(r.get("property_taxes_total"), r.get("property_volume")), axis=1)
    df["property_netback_per_unit"] = df.apply(lambda r: safe_div(r.get("property_net"), r.get("property_volume")), axis=1)

    # Differential estimates vs statement "price"
    df["owner_diff_vs_stmt_price"] = df["owner_realized_price"] - df["price"]
    df["property_diff_vs_stmt_price"] = df["property_realized_price"] - df["price"]

    return df


def rollup(df: pd.DataFrame) -> pd.DataFrame:
    # Roll up DOI lines into one per property/product/prod_month
    group_cols = [
        "operator", "owner",
        "property_id", "property_name", "state", "county", "api",
        "product", "prod_month"
    ]

    agg_map = {
        "check_number": "first",
        "check_date": "first",
        "check_amount": "first",
        "check_type": "first",
        "btu": "first",
        "price": "first",

        "property_volume": "sum",
        "property_value": "sum",
        "property_deductions_total": "sum",
        "property_taxes_total": "sum",
        "property_net": "sum",

        "owner_volume": "sum",
        "owner_value": "sum",
        "owner_deductions_total": "sum",
        "owner_taxes_total": "sum",
        "owner_net": "sum",

        "owner_interest": "sum",
        "distribution_interest": "sum",
    }

    # keep some detail strings (trim to avoid huge cells)
    if "deductions_detail" in df.columns:
        agg_map["deductions_detail"] = lambda s: "; ".join([x for x in s.dropna().astype(str) if x.strip()][:80])
    if "taxes_detail" in df.columns:
        agg_map["taxes_detail"] = lambda s: "; ".join([x for x in s.dropna().astype(str) if x.strip()][:80])

    rolled = df.groupby(group_cols, dropna=False, as_index=False).agg(agg_map)
    rolled = add_metrics(rolled)
    return rolled


def main():
    if len(sys.argv) < 2:
        print("Usage: py run_parse.py <path_to_pdf>")
        sys.exit(1)

    pdf_path = sys.argv[1]
    if not os.path.exists(pdf_path):
        print(f"File not found: {pdf_path}")
        sys.exit(1)

    out_dir = Path("output")
    out_dir.mkdir(exist_ok=True)

    text = extract_pdf_text(pdf_path)
    (out_dir / "debug_text.txt").write_text(text, encoding="utf-8", errors="ignore")

    if len(text.strip()) < 200:
        print("Extracted text is very small — this PDF is probably image-based and needs OCR.")
        print("Try the Expand PDF first; OCR will be the next step for EQT/Ascent.")
        sys.exit(2)

    records = parse_energylink(text)
    rows = records_to_rows(records)
    df = pd.DataFrame(rows)

    # Add metrics and write DOI-level
    df = add_metrics(df)
    doi_csv = out_dir / "records_doi_level.csv"
    df.to_csv(doi_csv, index=False)

    # Rollup for trends
    rolled = rollup(df)
    rolled_csv = out_dir / "records_rolled.csv"
    rolled.to_csv(rolled_csv, index=False)

    print(f"Parsed DOI-level records: {len(df)}")
    print(f"Wrote: {doi_csv.resolve()}")
    print(f"Rolled-up records: {len(rolled)}")
    print(f"Wrote: {rolled_csv.resolve()}")
    print("Open output\\records_rolled.csv in Excel for clean operator-economics trend analysis")


if __name__ == "__main__":
    main()
