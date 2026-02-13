import os
import sys
import shutil
import hashlib
from pathlib import Path
from datetime import datetime

import pandas as pd
from sqlalchemy import create_engine, text

from energylink_parser import extract_pdf_text, parse_energylink, records_to_rows


def py_scalar(x):
    """Convert numpy/pandas scalars to plain Python types for SQLAlchemy / psycopg2."""
    if x is None:
        return None
    try:
        if pd.isna(x):
            return None
    except Exception:
        pass
    try:
        return x.item()
    except Exception:
        return x


def coerce_df_to_python(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for c in out.columns:
        out[c] = out[c].map(py_scalar)
    return out


def file_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_tables(engine):
    with engine.begin() as conn:
        conn.execute(text("""
        CREATE TABLE IF NOT EXISTS statements (
            statement_id BIGSERIAL PRIMARY KEY,
            file_hash TEXT UNIQUE,
            filename TEXT,
            operator TEXT,
            owner TEXT,
            check_number TEXT,
            check_date DATE,
            check_amount NUMERIC,
            imported_at TIMESTAMP DEFAULT NOW()
        );
        """))

        conn.execute(text("""
        CREATE TABLE IF NOT EXISTS lines_rolled (
            line_id BIGSERIAL PRIMARY KEY,
            statement_id BIGINT REFERENCES statements(statement_id),

            operator TEXT,
            owner TEXT,
            property_id TEXT,
            property_name TEXT,
            state TEXT,
            county TEXT,
            api TEXT,

            product TEXT,
            prod_month DATE,
            volume_uom TEXT,

            btu NUMERIC,
            price NUMERIC,

            property_volume NUMERIC,
            property_value NUMERIC,
            property_deductions_total NUMERIC,
            property_taxes_total NUMERIC,
            property_net NUMERIC,

            owner_volume NUMERIC,
            owner_value NUMERIC,
            owner_deductions_total NUMERIC,
            owner_taxes_total NUMERIC,
            owner_net NUMERIC,

            owner_realized_price NUMERIC,
            property_realized_price NUMERIC,
            owner_deduct_per_unit NUMERIC,
            property_deduct_per_unit NUMERIC,
            owner_tax_per_unit NUMERIC,
            property_tax_per_unit NUMERIC,
            owner_netback_per_unit NUMERIC,
            property_netback_per_unit NUMERIC,

            owner_diff_vs_stmt_price NUMERIC,
            property_diff_vs_stmt_price NUMERIC
        );
        """))

        # Helpful index for trend queries
        conn.execute(text("""
        CREATE INDEX IF NOT EXISTS idx_lines_rolled_operator_month
        ON lines_rolled (operator, prod_month, product);
        """))


def safe_div(a, b):
    try:
        if pd.isna(a) or pd.isna(b) or b == 0:
            return None
        return float(a) / float(b)
    except Exception:
        return None


def add_metrics(df: pd.DataFrame) -> pd.DataFrame:
    df["owner_realized_price"] = df.apply(lambda r: safe_div(r.get("owner_value"), r.get("owner_volume")), axis=1)
    df["owner_deduct_per_unit"] = df.apply(lambda r: safe_div(r.get("owner_deductions_total"), r.get("owner_volume")), axis=1)
    df["owner_tax_per_unit"] = df.apply(lambda r: safe_div(r.get("owner_taxes_total"), r.get("owner_volume")), axis=1)
    df["owner_netback_per_unit"] = df.apply(lambda r: safe_div(r.get("owner_net"), r.get("owner_volume")), axis=1)

    df["property_realized_price"] = df.apply(lambda r: safe_div(r.get("property_value"), r.get("property_volume")), axis=1)
    df["property_deduct_per_unit"] = df.apply(lambda r: safe_div(r.get("property_deductions_total"), r.get("property_volume")), axis=1)
    df["property_tax_per_unit"] = df.apply(lambda r: safe_div(r.get("property_taxes_total"), r.get("property_volume")), axis=1)
    df["property_netback_per_unit"] = df.apply(lambda r: safe_div(r.get("property_net"), r.get("property_volume")), axis=1)

    df["owner_diff_vs_stmt_price"] = df["owner_realized_price"] - df["price"]
    df["property_diff_vs_stmt_price"] = df["property_realized_price"] - df["price"]
    return df


def rollup(df: pd.DataFrame) -> pd.DataFrame:
    group_cols = [
        "operator", "owner",
        "property_id", "property_name", "state", "county", "api",
        "product", "prod_month", "volume_uom"
    ]
    agg = {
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
    }
    rolled = df.groupby(group_cols, dropna=False, as_index=False).agg(agg)
    return add_metrics(rolled)


def upsert_statement_and_load(engine, pdf_path: Path) -> dict:
    """Parse one PDF, upsert into statements, refresh lines_rolled. Returns summary dict."""
    fhash = file_sha256(str(pdf_path))
    filename = pdf_path.name

    pdf_text = extract_pdf_text(str(pdf_path))
    if len(pdf_text.strip()) < 200:
        raise RuntimeError("Extracted text too small (likely image PDF; OCR needed).")

    records = parse_energylink(pdf_text)
    rows = records_to_rows(records)
    df = pd.DataFrame(rows)

    if df.empty:
        raise RuntimeError("Parsed 0 rows.")

    df = add_metrics(df)
    rolled = rollup(df)
    if rolled.empty:
        raise RuntimeError("Rolled up to 0 rows.")

    # header fields (best effort)
    operator = py_scalar(rolled["operator"].dropna().iloc[0]) if rolled["operator"].notna().any() else None
    owner = py_scalar(rolled["owner"].dropna().iloc[0]) if rolled["owner"].notna().any() else None
    check_number = py_scalar(df["check_number"].dropna().iloc[0]) if "check_number" in df and df["check_number"].notna().any() else None
    check_date = py_scalar(df["check_date"].dropna().iloc[0]) if "check_date" in df and df["check_date"].notna().any() else None
    check_amount = py_scalar(df["check_amount"].dropna().iloc[0]) if "check_amount" in df and df["check_amount"].notna().any() else None

    rolled = coerce_df_to_python(rolled)

    with engine.begin() as conn:
        res = conn.execute(text("""
            INSERT INTO statements (file_hash, filename, operator, owner, check_number, check_date, check_amount)
            VALUES (:file_hash, :filename, :operator, :owner, :check_number, :check_date, :check_amount)
            ON CONFLICT (file_hash)
            DO UPDATE SET filename = EXCLUDED.filename
            RETURNING statement_id;
        """), {
            "file_hash": fhash,
            "filename": filename,
            "operator": operator,
            "owner": owner,
            "check_number": check_number,
            "check_date": check_date,
            "check_amount": check_amount,
        })

        statement_id = res.scalar_one()

        # Idempotent refresh of rolled lines for this statement
        conn.execute(text("DELETE FROM lines_rolled WHERE statement_id = :sid"), {"sid": statement_id})

        rolled["statement_id"] = statement_id
        rolled.to_sql("lines_rolled", con=conn, if_exists="append", index=False)

    return {
        "pdf": str(pdf_path),
        "statement_id": statement_id,
        "rolled_rows": int(len(rolled)),
        "operator": operator,
        "owner": owner,
        "check_number": check_number,
        "check_date": str(check_date) if check_date else None,
        "check_amount": float(check_amount) if check_amount is not None else None,
        "file_hash": fhash,
    }


def parse_args(argv):
    # Usage:
    # py ingest_folder_to_postgres.py <folder> [--recursive] [--archive <folder>]
    folder = Path(argv[1]) if len(argv) >= 2 else None
    recursive = "--recursive" in argv

    archive = None
    if "--archive" in argv:
        i = argv.index("--archive")
        if i + 1 < len(argv):
            archive = Path(argv[i + 1])

    return folder, recursive, archive


def main():
    folder, recursive, archive = parse_args(sys.argv)

    if folder is None:
        print("Usage: py ingest_folder_to_postgres.py <folder> [--recursive] [--archive <folder>]")
        sys.exit(1)

    if not folder.exists():
        print(f"Folder not found: {folder}")
        sys.exit(1)

    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        print("Set DATABASE_URL environment variable first.")
        print(r'Example: set DATABASE_URL=postgresql+psycopg2://postgres:PASS@localhost:5432/revenue')
        sys.exit(2)

    engine = create_engine(db_url)
    ensure_tables(engine)

    pattern = "**/*.pdf" if recursive else "*.pdf"
    pdfs = sorted(folder.glob(pattern))

    if not pdfs:
        print(f"No PDFs found in: {folder} (recursive={recursive})")
        sys.exit(0)

    out_dir = Path("output")
    out_dir.mkdir(exist_ok=True)
    failures_path = out_dir / "batch_failures.csv"
    successes_path = out_dir / "batch_successes.csv"

    failures = []
    successes = []

    print(f"Found {len(pdfs)} PDF(s). Starting ingest...")

    for pdf in pdfs:
        try:
            info = upsert_statement_and_load(engine, pdf)
            successes.append(info)
            print(f"OK  | {pdf.name} -> statement_id={info['statement_id']} rows={info['rolled_rows']}")

            if archive is not None:
                archive.mkdir(parents=True, exist_ok=True)
                dest = archive / pdf.name
                # Avoid overwriting: timestamp suffix if exists
                if dest.exists():
                    stem = dest.stem
                    suffix = dest.suffix
                    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                    dest = archive / f"{stem}__{ts}{suffix}"
                shutil.move(str(pdf), str(dest))

        except Exception as e:
            failures.append({
                "pdf": str(pdf),
                "error": str(e)
            })
            print(f"FAIL| {pdf.name} -> {e}")

    if successes:
        pd.DataFrame(successes).to_csv(successes_path, index=False)
        print(f"Wrote successes: {successes_path.resolve()}")

    if failures:
        pd.DataFrame(failures).to_csv(failures_path, index=False)
        print(f"Wrote failures: {failures_path.resolve()}")
        print("Common failure: 'OCR needed' (image PDFs). We can add auto-OCR next.")

    print("Done.")


if __name__ == "__main__":
    main()
