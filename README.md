# OpenMeta synthetic data

Fictional datasets for OpenMetadata onboarding and analytics demos. Start with the [download manifest](https://raw.githubusercontent.com/appliedcognetics/openmeta-synthetic-data/main/manifest.json) for direct URLs, catalog names, column definitions, row counts and SHA-256 checksums. No sign-in or database is required for the file downloads.

## 1. Analyze a portfolio

[Download SQLite](https://raw.githubusercontent.com/appliedcognetics/openmeta-synthetic-data/main/datasets/financial-services/v1/portfolio.sqlite) · [Download DuckDB](https://raw.githubusercontent.com/appliedcognetics/openmeta-synthetic-data/main/datasets/financial-services/v1/portfolio.duckdb) · [Download Delta Lake loans](https://raw.githubusercontent.com/appliedcognetics/openmeta-synthetic-data/main/datasets/financial-services/v1/loans-delta.zip)

Each database contains all four tables in the `synthetic_finance.demo.v1` catalog namespace. The filenames without extensions are the SQL table names. Unzip the Delta archive and open the directory containing `_delta_log` as a Delta table. It includes both the transaction log and data file.

| Table | Rows | CSV | Parquet |
| --- | ---: | --- | --- |
| Companies | 20 | [CSV](https://raw.githubusercontent.com/appliedcognetics/openmeta-synthetic-data/main/datasets/financial-services/v1/synthetic_companies.csv) | [Parquet](https://raw.githubusercontent.com/appliedcognetics/openmeta-synthetic-data/main/datasets/financial-services/v1/synthetic_companies.parquet) |
| Quarterly financials | 160 | [CSV](https://raw.githubusercontent.com/appliedcognetics/openmeta-synthetic-data/main/datasets/financial-services/v1/synthetic_company_financials.csv) | [Parquet](https://raw.githubusercontent.com/appliedcognetics/openmeta-synthetic-data/main/datasets/financial-services/v1/synthetic_company_financials.parquet) |
| Loans at 31 Dec 2025 | 120 | [CSV](https://raw.githubusercontent.com/appliedcognetics/openmeta-synthetic-data/main/datasets/financial-services/v1/synthetic_corporate_loans.csv) | [Parquet](https://raw.githubusercontent.com/appliedcognetics/openmeta-synthetic-data/main/datasets/financial-services/v1/synthetic_corporate_loans.parquet) |
| Sector totals | 5 | [CSV](https://raw.githubusercontent.com/appliedcognetics/openmeta-synthetic-data/main/datasets/financial-services/v1/synthetic_loan_sector_summary.csv) | [Parquet](https://raw.githubusercontent.com/appliedcognetics/openmeta-synthetic-data/main/datasets/financial-services/v1/synthetic_loan_sector_summary.parquet) |

Try asking an agent with file access to find the corporate loan table in OpenMetadata and check the proportion of outstanding principal at least 30 days overdue. Use the CSV or run this query in either database.

```sql
SELECT currency, COUNT(*) AS loans, SUM(outstanding_balance_usd) AS balance,
       ROUND(100.0 * SUM(CASE WHEN days_past_due >= 30 THEN outstanding_balance_usd ELSE 0 END)
             / NULLIF(SUM(outstanding_balance_usd), 0), 2) AS overdue_pct
FROM synthetic_corporate_loans GROUP BY currency;
```

Expect 120 loans, USD 312,247,000 and 42.48%. The sector summary is derived from the loans. Avoid double counting by keeping those totals separate. When joining to financials, aggregate loans by company, snapshot and currency first, then match the same quarter end.

## 2. Discover and onboard new files

> Inspect [the credit review folder](uncataloged/credit-review). Identify the grain and potential keys in each CSV. Read the PDF. Check the target catalog for duplicates and propose two tables and a linked document. Stop after preview.

The [two CSVs and guide](uncataloged/credit-review) are deliberately excluded from the starter catalog. Folder placement expresses intent. Always check the current catalog before registration.

1. Download just those files to a dedicated approved inbox, or set `OPENMETADATA_INBOX` in the onboarding server to the absolute path of `uncataloged/credit-review` in a checkout. The server reads local files. A remote agent needs a separate file tool to fetch them.
2. Use the [example inputs](onboarding) as the `asset` argument to `preview_asset`. Check the source, fields, counts (20 accounts, 8 requests) and target. The document preview fingerprints bytes, so inspect the PDF separately.
3. When authorized to register, pass each reviewed asset and its own current digest to `register_asset`. Verify both tables first, then check the guide's related table names before registering it. Verify the links with `describe_asset` and `related_pages`. For a repeat demo, use a fresh sandbox or change the service and related references together, plus the page name.
4. Apply the guide to the requests and portfolio. Request REQ-001 adds USD 600,000 to USD 20,356,000 and exceeds the fictional limit by USD 76,000.

For a new exercise, add a separate folder under `uncataloged/` with reviewed synthetic files and regenerate the manifest. Keep candidate files out of database initialization and catalog seeds. The example onboarding tools handle CSV and documents. Use format-aware readers or a supported database connector for other sources.

## 3. Start disposable PostgreSQL databases

```sh
git clone https://github.com/appliedcognetics/openmeta-synthetic-data.git
cd openmeta-synthetic-data
docker compose up -d --wait
docker compose exec -T finance psql -U analyst -d finance -c "SELECT * FROM synthetic_loan_sector_summary"
docker compose exec -T sales psql -U analyst -d sample_analytics -c "SELECT * FROM sales.customer_revenue"
docker compose down
```

To start only one database, append `finance` or `sales` to the up command. For local SQL clients use host `127.0.0.1`, user `analyst` and public demo password `demo-only`. The role has SELECT access to the demo tables. Keep the ports on loopback. The servers use temporary storage and reset on stop.

| Service | Port override | Default port | Database | Schema |
| --- | --- | ---: | --- | --- |
| finance | FINANCE_PORT | 55434 | finance | finance |
| sales | SALES_PORT | 55433 | sample_analytics | sales |

The [sales seed](datasets/sample.sql) has two orders and a revenue view. The independent [revenue CSV](datasets/revenue.csv) has three orders and its own [field guide](datasets/catalog-agents/revenue-guide.md). Keep them separate.

## Verify or rebuild

With Python 3.13 in a virtual environment, install `python -m pip install -r requirements.txt` and run `python formats.py` to verify the downloads. For regeneration run `python finance.py`, `python inbox_demo.py`, then `python formats.py --build`. Database and archive bytes can vary between builds. Check the regenerated manifest before publishing. For reproducible links replace `main` in raw URLs with the exact Git commit.

The portfolio is generated from a fixed seed with no vendor observations. All rules, balances and identities are illustrative. This repository contains demonstration material only.
