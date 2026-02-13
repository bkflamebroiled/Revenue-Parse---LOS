import os
import sys
from pathlib import Path
import hashlib
import re

import pandas as pd
from sqlalchemy import create_engine, text

from energylink_parser import extract_pdf_text, parse_energylink, records_to_rows


# -----------------------------
# Helpers
# -----------------------------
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
        return x.item()  # numpy scalar -> python
    except Exception:
        return x


def file_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_div(a, b):
    try:
        if pd.isna(a) or pd.isna(b) or b == 0:
            return None
        return float(a) / float(b)
    except Exception:
        return None


def infer_operator_from_filename(filename: str) -> str:
    name = (filename or "").lower()
    if "expand" in name:
        return "EXPAND"
    if "eqt" in name:
        return "EQT"
    if "ascent" in name:
        return "ASCENT"
    if "antero" in name:
        return "ANTERO"
    if "arsenal" in name:
        return "ARSENAL"
    return "UNKNOWN"


def union_codes(series: pd.Series) -> str | None:
    codes = set()
    for v in series.dropna():
        for part in str(v).split("|"):
            p = part.strip()
            if p:
                codes.add(p)
    return "|".join(sorted(codes)) if codes else None


_CODE_PARENS_RE = re.compile(r"\(([^)]+)\)")


def extract_codes_from_detail(detail: str | None) -> str | None:
    """Extract codes in parentheses from deductions_detail / taxes_detail."""
    if detail is None:
        return None
    s = str(detail)
    codes = {m.group(1).strip() for m in _CODE_PARENS_RE.finditer(s) if m.group(1).strip()}
    return "|".join(sorted(codes)) if codes else None


def ensure_code_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Create/populate deduction_codes and tax_codes from *_detail columns."""
    if "deduction_codes" not in df.columns:
        df["deduction_codes"] = None
    if "tax_codes" not in df.columns:
        df["tax_codes"] = None

    if "deductions_detail" in df.columns:
        df["deduction_codes"] = df["deductions_detail"].map(extract_codes_from_detail)
    if "taxes_detail" in df.columns:
        df["tax_codes"] = df["taxes_detail"].map(extract_codes_from_detail)

    return df


def coerce_df_to_python(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for c in out.columns:
        out[c] = out[c].map(py_scalar)
    return out


def iter_pdfs(path: str):
    """Yield PDF file paths for a single file or a directory."""
    if os.path.isfile(path):
        yield path
        return
    if os.path.isdir(path):
        for name in sorted(os.listdir(path)):
            if name.lower().endswith(".pdf"):
                yield os.path.join(path, name)
        return
    raise FileNotFoundError(f"Path not found: {path}")


# -----------------------------
# Schema
# -----------------------------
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
            property_diff_vs_stmt_price NUMERIC,

            deduction_codes TEXT,
            tax_codes TEXT
        );
        """))

        conn.execute(text("""
        CREATE INDEX IF NOT EXISTS idx_lines_rolled_operator_month
        ON lines_rolled (operator, prod_month, product);
        """))


# -----------------------------
# Metrics + rollup
# -----------------------------
def add_metrics(df: pd.DataFrame) -> pd.DataFrame:
    df["owner_realized_price"] = df.apply(lambda r: safe_div(r.get("owner_value"), r.get("owner_volume")), axis=1)
    df["owner_deduct_per_unit"] = df.apply(lambda r: safe_div(r.get("owner_deductions_total"), r.get("owner_volume")), axis=1)
    df["owner_tax_per_unit"] = df.apply(lambda r: safe_div(r.get("owner_taxes_total"), r.get("owner_volume")), axis=1)
    df["owner_netback_per_unit"] = df.apply(lambda r: safe_div(r.get("owner_net"), r.get("owner_volume")), axis=1)

    df["property_realized_price"] = df.apply(lambda r: safe_div(r.get("property_value"), r.get("property_volume")), axis=1)
    df["property_deduct_per_unit"] = df.apply(lambda r: safe_div(r.get("property_deductions_total"), r.get("property_volume")), axis=1)
    df["property_tax_per_unit"] = df.apply(lambda r: safe_div(r.get("property_taxes_total"), r.get("property_volume")), axis=1)
    df["property_netback_per_unit"] = df.apply(lambda r: safe_div(r.get("property_net"), r.get("property_volume")), axis=1)

    price_col = "stmt_price" if "stmt_price" in df.columns else "price"
    df["owner_diff_vs_stmt_price"] = df["owner_realized_price"] - df[price_col]
    df["property_diff_vs_stmt_price"] = df["property_realized_price"] - df[price_col]
    return df


def rollup(df: pd.DataFrame) -> pd.DataFrame:
    group_cols = [
        "operator", "owner",
        "property_id", "property_name", "state", "county", "api",
        "product", "prod_month", "volume_uom"
    ]

    agg = {
        "btu": "first",

        # revenue statement price (reported by operator on the statement)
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

        "deduction_codes": union_codes,
        "tax_codes": union_codes,
    }

    rolled = df.groupby(group_cols, dropna=False, as_index=False).agg(agg)

    # Explicitly expose statement price
    rolled = rolled.rename(columns={"price": "stmt_price"})

    rolled = add_metrics(rolled)
    return rolled



# -----------------------------
# Main ingest
# -----------------------------
def main():
    if len(sys.argv) < 2:
        print("Usage: py ingest_to_postgres.py <path_to_pdf_or_folder>")
        sys.exit(1)

    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        print("Set DATABASE_URL environment variable first.")
        print(r'Example: set DATABASE_URL=postgresql+psycopg2://postgres:PASS@127.0.0.1:5432/revenue')
        sys.exit(2)

    input_path = sys.argv[1]
    try:
        pdf_paths = list(iter_pdfs(input_path))
    except FileNotFoundError as e:
        print(str(e))
        sys.exit(1)

    if not pdf_paths:
        print(f"No PDFs found in: {input_path}")
        sys.exit(1)

    engine = create_engine(db_url)
    ensure_tables(engine)

    total_loaded = 0
    total_skipped = 0

    for pdf_path in pdf_paths:
        print(f"\n--- Processing {pdf_path} ---")
        filename = Path(pdf_path).name

        try:
            fhash = file_sha256(pdf_path)

            pdf_text = extract_pdf_text(pdf_path)
            records = parse_energylink(pdf_text)
            rows = records_to_rows(records)
            df = pd.DataFrame(rows)

            if df.empty:
                print(f"⚠️ No rows parsed from {filename}, skipping.")
                total_skipped += 1
                continue

            # Statement check fields (best effort)
            check_number = py_scalar(df["check_number"].dropna().iloc[0]) if "check_number" in df and df["check_number"].notna().any() else None
            check_date = py_scalar(df["check_date"].dropna().iloc[0]) if "check_date" in df and df["check_date"].notna().any() else None
            check_amount = py_scalar(df["check_amount"].dropna().iloc[0]) if "check_amount" in df and df["check_amount"].notna().any() else None

            # --- statement-level operator + owner (owner fallback uses check_number) ---
            operator_stmt = infer_operator_from_filename(filename)

            owner_stmt = None
            if "owner" in df.columns and df["owner"].notna().any():
                owner_stmt = py_scalar(df["owner"].dropna().iloc[0])

            # Normalize parsed owner (remove trailing commas / whitespace)
            if owner_stmt:
                owner_stmt = str(owner_stmt).strip().strip(",")

            # If owner missing/UNKNOWN, make a stable surrogate so owners don't collapse into "UNKNOWN"
            if (not owner_stmt) or str(owner_stmt).strip().upper() in {"", "UNKNOWN"}:
                if check_number:
                    owner_stmt = f"OWNER_UNKNOWN|{check_number}"
                else:
                    owner_stmt = f"OWNER_UNKNOWN|{fhash[:10]}"


            # Codes + force operator/owner onto all rows BEFORE rollup
            df = ensure_code_columns(df)
            df["operator"] = operator_stmt

            if "owner" not in df.columns:
                df["owner"] = owner_stmt
            else:
                df["owner"] = df["owner"].replace("", pd.NA).fillna(owner_stmt)
                df.loc[df["owner"].astype(str).str.strip().str.upper().eq("UNKNOWN"), "owner"] = owner_stmt

            # Compute metrics and roll up
            df = add_metrics(df)
            rolled = rollup(df)

            # Belt + suspenders: ensure rolled carries the stamped owner/operator too
            rolled["operator"] = operator_stmt
            rolled["owner"] = rolled["owner"].replace("", pd.NA).fillna(owner_stmt)
            rolled.loc[rolled["owner"].astype(str).str.strip().str.upper().eq("UNKNOWN"), "owner"] = owner_stmt

            rolled = coerce_df_to_python(rolled)

            with engine.begin() as conn:
                res = conn.execute(text("""
                    INSERT INTO statements (file_hash, filename, operator, owner, check_number, check_date, check_amount)
                    VALUES (:file_hash, :filename, :operator, :owner, :check_number, :check_date, :check_amount)
                    ON CONFLICT (file_hash)
                    DO UPDATE SET
                        filename = EXCLUDED.filename,
                        operator = EXCLUDED.operator,
                        owner = EXCLUDED.owner,
                        check_number = EXCLUDED.check_number,
                        check_date = EXCLUDED.check_date,
                        check_amount = EXCLUDED.check_amount
                    RETURNING statement_id;
                """), {
                    "file_hash": fhash,
                    "filename": filename,
                    "operator": operator_stmt,
                    "owner": owner_stmt,
                    "check_number": check_number,
                    "check_date": check_date,
                    "check_amount": check_amount,
                })

                statement_id = res.scalar_one()

                conn.execute(text("DELETE FROM lines_rolled WHERE statement_id = :sid"), {"sid": statement_id})

                rolled["statement_id"] = statement_id
                rolled.to_sql("lines_rolled", con=conn, if_exists="append", index=False)

            print(f"✅ Loaded {filename} → statement_id={statement_id} ({len(rolled)} rows)")
            total_loaded += 1

        except Exception as e:
            print(f"❌ Error processing {filename}: {e}")
            total_skipped += 1
            continue

    print(f"\nDone. Loaded {total_loaded} file(s). Skipped {total_skipped} file(s).")


if __name__ == "__main__":
    main()

