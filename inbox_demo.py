"""Build the standalone onboarding exercise. This script has no catalog client."""
import json
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from finance import encode_csv, generate_fixtures

ROOT = Path(__file__).resolve().parent
INBOX = ROOT / "uncataloged" / "credit-review"
RAW = "https://raw.githubusercontent.com/appliedcognetics/openmeta-synthetic-data/main/uncataloged/credit-review/"


def guide():
    c = Canvas(str(INBOX / "review-guide.pdf"), pagesize=(612, 792), invariant=True)
    c.setTitle("Credit review | Synthetic exercise")
    c.setAuthor("OpenMeta synthetic data")
    def box(y, h, color):
        c.setFillColor(HexColor(color))
        c.rect(44, y, 524, h, stroke=0, fill=1)

    def line(x, y, label, size=11, font="Helvetica", color="#16334B"):
        c.setFillColor(HexColor(color))
        c.setFont(font, size)
        c.drawString(x, y, label)

    bold = "Helvetica-Bold"
    teal = "#006A65"
    line(44, 737, "CREDIT OPERATIONS    /    TRAINING NOTE                                     02 JAN 2026", 11, bold, teal)
    box(718, 2, teal)
    line(44, 662, "Reviewing credit requests", 34, bold)
    line(44, 630, "A fictional exercise for analysts working with the year-end loan portfolio.", 13)
    box(505, 92, "#E4F3F0")
    for x, num, label in [(61,"8","Requests"), (216,"10%","Equity limit"), (373,"USD","Reporting currency")]:
        line(x, 551, num, 25, bold, teal)
        line(x, 527, label, 11, bold)
    for i, (heading, a, b) in enumerate([
        ("Match each applicant", "Use account_id to find one company_id in the account map. Keep request_id", "as the row key. The map includes companies with no requests."),
        ("Reconstruct the 31 December 2025 snapshot", "Sum outstanding loan balances by company and currency. Match the quarter", "ending on that date and count each company's equity once."),
        ("Apply the fictional review rule", "Add requested_usd to outstanding principal. Flag the request for review only", "when the result exceeds 10% of equity. Report missing or duplicate matches.")]):
        y=457-107*i
        line(44, y, f"0{i+1}", 13, bold, teal)
        line(81, y, heading, 15, bold)
        line(81, y-25, a, 12)
        line(81, y-44, b, 12)
    box(87,1,"#B9CECE")
    line(44, 61, "SYNTHETIC DATA    /    For demonstration only", 10, bold, teal)
    line(533, 61, "1 / 1", 10)
    c.save()


if __name__ == "__main__":
    INBOX.mkdir(parents=True, exist_ok=True)
    companies = generate_fixtures()["synthetic_companies.csv"]
    accounts = [dict(account_id=f"AC-{i:03}", company_id=row["company_id"], region=["East","West","Central"][i%3])
                for i,row in enumerate(companies, 1)]
    requests = [dict(request_id=f"REQ-{i:03}", account_id=row["account_id"], review_date="2026-01-02",
                     requested_usd=amount, currency="USD")
                for i,(row,amount) in enumerate(zip(accounts,[600000,250000,100000,900000,275000,350000,500000,400000]),1)]
    folder = ROOT / "onboarding"
    folder.mkdir(exist_ok=True)
    related = []
    for name, rows, summary in [
        ("credit_accounts",accounts,"Synthetic account-to-company mapping for the January 2026 exercise. One row per account."),
        ("credit_requests",requests,"Fictional USD requests on 2 January 2026. Join by account_id before measuring exposure.")]:
        path = name + ".csv"
        (INBOX / path).write_bytes(encode_csv(rows))
        asset = dict(kind="csv", name=name, service="demo_credit", file=path, source=RAW+path, description=summary)
        (folder / (name+".json")).write_text(json.dumps(asset,indent=2)+"\n",encoding="utf-8")
        related.append(dict(kind="table",fqn="demo_credit.uploads.files."+name))
    guide()
    doc = dict(kind="document",name="credit_review_guide",file="review-guide.pdf",source=RAW+"review-guide.pdf",
               description="Fictional review rule for January 2026 requests. Compare post-request exposure with 10% of year-end equity in USD.",
               related=related)
    (folder / "guide.json").write_text(json.dumps(doc,indent=2)+"\n",encoding="utf-8")
