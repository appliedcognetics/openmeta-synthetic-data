CREATE SCHEMA finance;
SET search_path TO finance;
CREATE TABLE synthetic_companies (
    company_id text PRIMARY KEY, company_name text, sector text, country_code text, currency text
);
CREATE TABLE synthetic_company_financials (
    company_id text REFERENCES synthetic_companies, period_end date, currency text,
    revenue_usd bigint, operating_income_usd bigint, assets_usd bigint,
    liabilities_usd bigint, equity_usd bigint, PRIMARY KEY (company_id, period_end)
);
CREATE TABLE synthetic_corporate_loans (
    loan_id text PRIMARY KEY, company_id text REFERENCES synthetic_companies,
    as_of_date date, sector text, currency text, outstanding_balance_usd bigint,
    interest_rate_pct numeric(6,2), days_past_due integer
);
CREATE TABLE synthetic_loan_sector_summary (
    as_of_date date, sector text, currency text, loan_count integer, outstanding_balance_usd bigint,
    delinquent_balance_usd bigint, delinquency_rate_pct numeric(6,2), PRIMARY KEY (as_of_date, sector, currency)
);
COPY synthetic_companies FROM '/data/synthetic_companies.csv' CSV HEADER;
COPY synthetic_company_financials FROM '/data/synthetic_company_financials.csv' CSV HEADER;
COPY synthetic_corporate_loans FROM '/data/synthetic_corporate_loans.csv' CSV HEADER;
COPY synthetic_loan_sector_summary FROM '/data/synthetic_loan_sector_summary.csv' CSV HEADER;
