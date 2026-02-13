from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict
from datetime import datetime, date
from typing import List, Optional

import pdfplumber


# ----------------------------
# Models
# ----------------------------
@dataclass
class Charge:
    category: str
    label_raw: str
    property_amount: float  # positive cost at PROPERTY level
    owner_amount: float     # positive cost at OWNER level


@dataclass
class Record:
    operator: str
    owner: str
    check_number: Optional[str]
    check_date: Optional[date]
    check_amount: Optional[float]
    check_type: Optional[str]

    property_id: str
    property_name: str
    state: str
    county: str
    api: Optional[str]
    doi: Optional[str]

    product: str
    prod_month: date

    # Property Values
    btu: Optional[float] = None
    property_volume: Optional[float] = None
    volume_uom: Optional[str] = None
    price: Optional[float] = None
    property_value: Optional[float] = None

    # Owner share
    owner_interest: Optional[float] = None
    distribution_interest: Optional[float] = None
    owner_volume: Optional[float] = None
    owner_value: Optional[float] = None

    deductions: List[Charge] = field(default_factory=list)
    taxes: List[Charge] = field(default_factory=list)

    def owner_deductions_total(self) -> float:
        return sum(c.owner_amount for c in self.deductions)

    def owner_taxes_total(self) -> float:
        return sum(c.owner_amount for c in self.taxes)

    def property_deductions_total(self) -> float:
        return sum(c.property_amount for c in self.deductions)

    def property_taxes_total(self) -> float:
        return sum(c.property_amount for c in self.taxes)

    def owner_net(self) -> Optional[float]:
        if self.owner_value is None:
            return None
        return self.owner_value - self.owner_deductions_total() - self.owner_taxes_total()

    def property_net(self) -> Optional[float]:
        if self.property_value is None:
            return None
        return self.property_value - self.property_deductions_total() - self.property_taxes_total()


# ----------------------------
# Helpers
# ----------------------------
MONTH_MAP = {
    "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4,
    "May": 5, "Jun": 6, "Jul": 7, "Aug": 8,
    "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12
}

def parse_prod_month(mon_yy: str) -> date:
    m, yy = mon_yy.split()
    month = MONTH_MAP[m]
    year = 2000 + int(yy)
    return date(year, month, 1)

def parse_float(s: str) -> float:
    return float(s.replace(",", ""))

def parse_money(s: str) -> float:
    s = s.strip()
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()").replace(",", "")
    v = float(s)
    return -v if neg else v

def to_positive_cost(v: float) -> float:
    return -v if v < 0 else v

def norm_charge_label(label: str) -> str:
    u = label.upper()
    if "SEVERANCE" in u and "TAX" in u:
        return "severance_tax"
    if "GATHER" in u:
        return "gathering"
    if "PROCESS" in u:
        return "processing"
    if "MARKET" in u:
        return "marketing"
    if "TAX" in u:
        return "other_tax"
    return "other"


def extract_pdf_text(pdf_path: str) -> str:
    chunks: List[str] = []
    with pdfplumber.open(pdf_path) as pdf:
        for p in pdf.pages:
            chunks.append(p.extract_text() or "")
    return "\n".join(chunks)


# ----------------------------
# Patterns (Expand EnergyLink)
# ----------------------------
RE_CHECK_NUM = re.compile(r"Check Number\s+(?P<check>\S+)")
RE_CHECK_AMT = re.compile(r"Check Amount\s+(?P<amt>[\d,]+\.\d{2})")
RE_CHECK_DATE = re.compile(r"Check Date\s+(?P<date>[A-Za-z]+\s+\d{1,2},\s+\d{4})")
RE_CHECK_TYPE = re.compile(r"Check Type\s+(?P<type>\S+)")

RE_OPERATOR = re.compile(r"\bOperator\b\s*\n.*\n(?P<op>[A-Z0-9&\.,\-\(\) ]{5,})\s*\n")
RE_OWNER_LINE = re.compile(r"^\s*\d+\s+(?P<owner>.+?)\s+[A-Z]{2,}\s+Check Number", re.MULTILINE)

RE_PROPERTY = re.compile(
    r"Property:\s*(?P<propid>[0-9.\-]+)\s+(?P<propname>.+?),\s*State:\s*(?P<state>[A-Z]{2}),\s*County:\s*(?P<county>[A-Z]+)\s*Operator API#\s*-\s*(?P<api>\d+)",
    re.IGNORECASE
)

RE_DOI = re.compile(r"DOI:\s*(?P<doi>\S+)")

# Product headers are standalone lines in your extracted text
RE_PRODUCT = re.compile(r"^(GAS|NGL|OIL)\s*$", re.IGNORECASE)

# GAS royalty row (includes BTU)
# ROYALTY INTEREST Nov 25 1.0651 11,975.74 3.18 38,095.24 0.00000106 0.00000105 0.01 0.04
RE_ROYALTY_GAS = re.compile(
    r"^ROYALTY\s+INTEREST\s+(?P<mon>[A-Z][a-z]{2}\s+\d{2})\s+"
    r"(?P<btu>[\d,]+\.\d+)\s+(?P<pvol>[\d,]+\.\d{2})\s+(?P<price>[\d,]+\.\d{2})\s+(?P<pval>[\d,]+\.\d{2})\s+"
    r"(?P<oi>0\.\d+)\s+(?P<di>0\.\d+)\s+(?P<ovol>[\d,]+\.\d{2})\s+(?P<oval>[\d,]+\.\d{2})\s*$",
    re.IGNORECASE
)

# NGL / OIL royalty row (often no BTU; plant products are GAL, oil is BBL)
# Typical shape:
# ROYALTY INTEREST Nov 25 927.68 0.56 519.50 0.00000106 0.00000105 0.00 0.00
RE_ROYALTY_LIQ = re.compile(
    r"^ROYALTY\s+INTEREST\s+(?P<mon>[A-Z][a-z]{2}\s+\d{2})\s+"
    r"(?P<pvol>[\d,]+\.\d{2})\s+(?P<price>[\d,]+\.\d{2})\s+(?P<pval>[\d,]+\.\d{2})\s+"
    r"(?P<oi>0\.\d+)\s+(?P<di>0\.\d+)\s+(?P<ovol>[\d,]+\.\d{2})\s+(?P<oval>[\d,]+\.\d{2})\s*$",
    re.IGNORECASE
)

# Charges (same for all products)
# GATHERING Nov 25 (12,895.37) 0.00000106 0.00000105 (0.01)
RE_CHARGE = re.compile(
    r"^(?P<label>[A-Z ]+?)\s+(?P<mon>[A-Z][a-z]{2}\s+\d{2})\s+"
    r"(?P<amt>\([\d,]+\.\d{2}\)|[\d,]+\.\d{2})\s+"
    r"(?P<oi>0\.\d+)\s+(?P<di>0\.\d+)\s+(?P<owner_amt>\([\d,]+\.\d{2}\)|[\d,]+\.\d{2})\s*$",
    re.IGNORECASE
)

# Unit-of-measure helper line appears in your text
RE_UOM_HINT = re.compile(r"Represented Unit of Measure:", re.IGNORECASE)


def product_uom(product: str) -> str:
    p = product.upper()
    if p == "GAS":
        return "MCF"
    if p == "NGL":
        return "GAL"
    if p == "OIL":
        return "BBL"
    return ""


def parse_energylink(text: str) -> List[Record]:
    # header
    operator = "UNKNOWN"
    m = RE_OPERATOR.search(text)
    if m:
        operator = m.group("op").strip()

    owner = "UNKNOWN"
    m = RE_OWNER_LINE.search(text)
    if m:
        owner = m.group("owner").strip()

    check_number = None
    m = RE_CHECK_NUM.search(text)
    if m:
        check_number = m.group("check").strip()

    check_amount = None
    m = RE_CHECK_AMT.search(text)
    if m:
        check_amount = parse_float(m.group("amt"))

    check_date = None
    m = RE_CHECK_DATE.search(text)
    if m:
        try:
            check_date = datetime.strptime(m.group("date"), "%B %d, %Y").date()
        except ValueError:
            check_date = None

    check_type = None
    m = RE_CHECK_TYPE.search(text)
    if m:
        check_type = m.group("type").strip()

    # Split by properties
    starts = [m.start() for m in re.finditer(r"(?i)\bProperty:", text)]
    starts.append(len(text))

    records: List[Record] = []

    for i in range(len(starts) - 1):
        block = text[starts[i]:starts[i+1]]
        pm = RE_PROPERTY.search(block)
        if not pm:
            continue

        propid = pm.group("propid").strip()
        propname = pm.group("propname").strip()
        state = pm.group("state").strip().upper()
        county = pm.group("county").strip().title()
        api = pm.group("api").strip()

        current_product: Optional[str] = None
        current_doi: Optional[str] = None
        current_record: Optional[Record] = None

        for raw_line in block.splitlines():
            line = raw_line.strip()
            if not line:
                continue

            # product header
            mp = RE_PRODUCT.match(line)
            if mp:
                current_product = mp.group(1).upper()
                current_doi = None
                current_record = None
                continue

            # DOI line
            md = RE_DOI.search(line)
            if md:
                current_doi = md.group("doi").strip()
                continue

            # Royalty: try GAS first, then LIQ
            if current_product:
                mr_g = RE_ROYALTY_GAS.match(line)
                mr_l = RE_ROYALTY_LIQ.match(line)

                if mr_g:
                    prod_month = parse_prod_month(mr_g.group("mon"))
                    current_record = Record(
                        operator=operator,
                        owner=owner,
                        check_number=check_number,
                        check_date=check_date,
                        check_amount=check_amount,
                        check_type=check_type,
                        property_id=propid,
                        property_name=propname,
                        state=state,
                        county=county,
                        api=api,
                        doi=current_doi,
                        product=current_product,
                        prod_month=prod_month,
                        btu=parse_float(mr_g.group("btu")),
                        property_volume=parse_float(mr_g.group("pvol")),
                        volume_uom=product_uom(current_product),
                        price=parse_float(mr_g.group("price")),
                        property_value=parse_float(mr_g.group("pval")),
                        owner_interest=parse_float(mr_g.group("oi")),
                        distribution_interest=parse_float(mr_g.group("di")),
                        owner_volume=parse_float(mr_g.group("ovol")),
                        owner_value=parse_float(mr_g.group("oval")),
                    )
                    records.append(current_record)
                    continue

                if mr_l:
                    prod_month = parse_prod_month(mr_l.group("mon"))
                    current_record = Record(
                        operator=operator,
                        owner=owner,
                        check_number=check_number,
                        check_date=check_date,
                        check_amount=check_amount,
                        check_type=check_type,
                        property_id=propid,
                        property_name=propname,
                        state=state,
                        county=county,
                        api=api,
                        doi=current_doi,
                        product=current_product,
                        prod_month=prod_month,
                        btu=None,  # typically not present
                        property_volume=parse_float(mr_l.group("pvol")),
                        volume_uom=product_uom(current_product),
                        price=parse_float(mr_l.group("price")),
                        property_value=parse_float(mr_l.group("pval")),
                        owner_interest=parse_float(mr_l.group("oi")),
                        distribution_interest=parse_float(mr_l.group("di")),
                        owner_volume=parse_float(mr_l.group("ovol")),
                        owner_value=parse_float(mr_l.group("oval")),
                    )
                    records.append(current_record)
                    continue

            # Charges attach to the most recent royalty record
            mc = RE_CHARGE.match(line)
            if mc and current_record:
                label = mc.group("label").strip()
                cat = norm_charge_label(label)

                prop_amt = parse_money(mc.group("amt"))
                owner_amt = parse_money(mc.group("owner_amt"))

                prop_cost = to_positive_cost(prop_amt)
                owner_cost = to_positive_cost(owner_amt)

                charge = Charge(cat, label, prop_cost, owner_cost)

                if "TAX" in label.upper():
                    current_record.taxes.append(charge)
                else:
                    current_record.deductions.append(charge)

    return records


def records_to_rows(records: List[Record]) -> List[dict]:
    rows: List[dict] = []
    for r in records:
        d = asdict(r)

        d["property_deductions_total"] = r.property_deductions_total()
        d["property_taxes_total"] = r.property_taxes_total()
        d["property_net"] = r.property_net()

        d["owner_deductions_total"] = r.owner_deductions_total()
        d["owner_taxes_total"] = r.owner_taxes_total()
        d["owner_net"] = r.owner_net()

        d["deductions_detail"] = "; ".join(
            [f"{c.category}:prop={c.property_amount:.2f},owner={c.owner_amount:.2f}({c.label_raw})"
             for c in r.deductions]
        )
        d["taxes_detail"] = "; ".join(
            [f"{c.category}:prop={c.property_amount:.2f},owner={c.owner_amount:.2f}({c.label_raw})"
             for c in r.taxes]
        )

        d.pop("deductions")
        d.pop("taxes")
        rows.append(d)
    return rows
