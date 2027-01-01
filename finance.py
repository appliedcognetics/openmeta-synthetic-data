"""Create the fictional financial services CSVs with the Python standard library."""
import csv
import io
from pathlib import Path
import random
import sqlite3

FINANCE = Path(__file__).resolve().parent / "datasets" / "financial-services" / "v1"
SUMMARY_SQL = """SELECT as_of_date, sector, currency,
       COUNT(*) AS loan_count,
       SUM(outstanding_balance_usd) AS outstanding_balance_usd,
       SUM(CASE WHEN days_past_due >= 30 THEN outstanding_balance_usd ELSE 0 END)
           AS delinquent_balance_usd,
       ROUND(100.0 * SUM(CASE WHEN days_past_due >= 30
                             THEN outstanding_balance_usd ELSE 0 END)
             / NULLIF(SUM(outstanding_balance_usd), 0), 2) AS delinquency_rate_pct
FROM synthetic_corporate_loans
GROUP BY as_of_date, sector, currency
ORDER BY as_of_date, sector, currency"""

COLUMN_NOTES = {
    "company_id": "Synthetic join key shared with synthetic_companies; not a vendor or legal entity identifier.",
    "company_name": "Explicitly fictional company name.",
    "sector": "Illustrative sector category; not an industry-standard classification code.",
    "country_code": "Illustrative country code; every generated company uses US.",
    "currency": "Currency of amounts in this fixture; all rows use USD.",
    "period_end": "Calendar quarter end. Income fields cover the quarter; balance-sheet fields are at period end.",
    "revenue_usd": "Invented quarterly revenue in whole USD; not observed vendor or company data.",
    "operating_income_usd": "Invented quarterly operating income in whole USD.",
    "assets_usd": "Invented period-end assets in whole USD.",
    "liabilities_usd": "Invented period-end liabilities in whole USD.",
    "equity_usd": "Assets minus liabilities in whole USD, enforced by the generator.",
    "loan_id": "Unique synthetic loan identifier; no real account is represented.",
    "as_of_date": "Fixed synthetic portfolio snapshot date: 2025-12-31.",
    "outstanding_balance_usd": "Outstanding principal in whole USD; grouped sum on the summary table.",
    "interest_rate_pct": "Invented annual nominal rate in percentage points, not a decimal fraction.",
    "days_past_due": "Invented overdue days; the demo defines delinquency as at least 30 days.",
    "loan_count": "Number of synthetic loan rows in the date/sector/currency group.",
    "delinquent_balance_usd": "Sum of balances for loans at least 30 days past due, in whole USD.",
    "delinquency_rate_pct": "100 times delinquent balance divided by total balance, rounded to two decimals.",
}


def generate_fixtures():
    rng = random.Random(20261210)
    sectors = ["Technology", "Manufacturing", "Retail", "Healthcare", "Financial Services"]
    companies = [dict(company_id=f"SYN-C{i:03d}", company_name=f"Synthetic Company {i:03d}",
                      sector=sectors[(i - 1) % 5], country_code="US", currency="USD")
                 for i in range(1, 21)]
    financials = []
    for company in companies:
        base = rng.randint(10, 120) * 1_000_000
        for year in (2024, 2025):
            for quarter, suffix in enumerate(("03-31", "06-30", "09-30", "12-31"), 1):
                revenue = base + (year - 2024) * 2_000_000 + quarter * 250_000
                assets = base * rng.randint(3, 6)
                liabilities = assets * rng.randint(25, 70) // 100
                financials.append(dict(company_id=company["company_id"], period_end=f"{year}-{suffix}",
                                       currency="USD", revenue_usd=revenue,
                                       operating_income_usd=revenue * rng.randint(5, 25) // 100,
                                       assets_usd=assets, liabilities_usd=liabilities,
                                       equity_usd=assets - liabilities))
    loans = []
    for i in range(1, 121):
        company = companies[(i - 1) % len(companies)]
        loans.append(dict(loan_id=f"SYN-L{i:04d}", company_id=company["company_id"],
                          as_of_date="2025-12-31", sector=company["sector"], currency="USD",
                          outstanding_balance_usd=rng.randint(100, 5000) * 1000,
                          interest_rate_pct=f"{rng.randint(350, 1200) / 100:.2f}",
                          days_past_due=rng.choice([0, 0, 0, 0, 15, 30, 60, 90])))
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE synthetic_corporate_loans (loan_id TEXT, company_id TEXT, "
                   "as_of_date TEXT, sector TEXT, currency TEXT, outstanding_balance_usd INTEGER, "
                   "interest_rate_pct REAL, days_past_due INTEGER)")
        db.executemany("INSERT INTO synthetic_corporate_loans VALUES (?,?,?,?,?,?,?,?)",
                       [tuple(row.values()) for row in loans])
        cursor = db.execute(SUMMARY_SQL)
        columns = [column[0] for column in cursor.description]
        summary = [dict(zip(columns, row)) for row in cursor.fetchall()]
    return {"synthetic_companies.csv": companies, "synthetic_company_financials.csv": financials,
            "synthetic_corporate_loans.csv": loans, "synthetic_loan_sector_summary.csv": summary}


def encode_csv(rows):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


if __name__ == "__main__":
    FINANCE.mkdir(parents=True, exist_ok=True)
    for filename, rows in generate_fixtures().items():
        (FINANCE / filename).write_bytes(encode_csv(rows))
