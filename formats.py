"""Build portable downloads from the four canonical CSVs. No external connections."""
import csv
import hashlib
import json
import sqlite3
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import duckdb
from deltalake import write_deltalake, DeltaTable
import pyarrow.csv as arrow_csv
import pyarrow.parquet as pq
from pypdf import PdfReader

from finance import COLUMN_NOTES, FINANCE, generate_fixtures, encode_csv

ROOT = Path(__file__).resolve().parent
RAW = "https://raw.githubusercontent.com/appliedcognetics/openmeta-synthetic-data/main/"
LOANS = "synthetic_corporate_loans"
TABLES = [Path(file).stem for file in generate_fixtures()]


def build():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        with duckdb.connect(str(folder / "portfolio.duckdb")) as db:
            lite = sqlite3.connect(folder / "portfolio.sqlite")
            try:
                for name in TABLES:
                    table = arrow_csv.read_csv(FINANCE / (name+".csv"))
                    pq.write_table(table, folder / (name+".parquet"))
                    db.register("incoming", table)
                    db.execute(f"CREATE TABLE {name} AS SELECT * FROM incoming")
                    db.unregister("incoming")
                    types = {"date32[day]":"TEXT","string":"TEXT","int64":"INTEGER","double":"REAL"}
                    cols = ", ".join(f"{field.name} {types[str(field.type)]}" for field in table.schema)
                    lite.execute(f"CREATE TABLE {name} ({cols})")
                    lite.executemany(f"INSERT INTO {name} VALUES ({','.join('?'*table.num_columns)})",
                                     [tuple(map(str, row.values())) for row in table.to_pylist()])
                    if name == LOANS:
                        delta = folder / "delta" / name
                        write_deltalake(str(delta), table)
                        with ZipFile(folder / "loans-delta.zip","w",ZIP_DEFLATED) as archive:
                            for p in sorted(delta.rglob("*")):
                                if p.is_file():
                                    archive.write(p, p.relative_to(delta))
                lite.commit()
            finally:
                lite.close()
        for file in folder.iterdir():
            if file.is_file():
                (FINANCE / file.name).write_bytes(file.read_bytes())


def describe(path):
    key = path.relative_to(ROOT).as_posix()
    raw = path.read_bytes()
    return dict(path=key, url=RAW+key, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def manifest():
    tables = []
    for name in TABLES:
        file = FINANCE / (name+".csv")
        table = arrow_csv.read_csv(file)
        tables.append(dict(fqn="synthetic_finance.demo.v1."+name, product="fin_"+name,
                           rows=table.num_rows, columns=[dict(name=f.name, type=str(f.type), description=COLUMN_NOTES[f.name])
                                                         for f in table.schema],
                           downloads=[describe(file),describe(file.with_suffix(".parquet"))]))
    return dict(version=1, synthetic=True, tables=tables,
                portfolio=[describe(FINANCE / ("portfolio."+ext)) for ext in ("sqlite","duckdb")],
                delta=dict(table=LOANS, version=0, archive=describe(FINANCE / "loans-delta.zip")),
                examples=[describe(ROOT/"datasets"/name) for name in ("revenue.csv","catalog-agents/revenue-guide.md","sample.sql")],
                onboardingCandidates=[describe(p) for p in sorted((ROOT/"uncataloged").rglob("*")) if p.is_file()])


def verify():
    assert json.loads((ROOT/"manifest.json").read_text(encoding="utf-8")) == manifest()
    lite = sqlite3.connect((FINANCE/"portfolio.sqlite").as_uri()+"?mode=ro", uri=True)
    try:
        with duckdb.connect(str(FINANCE/"portfolio.duckdb"), read_only=True) as db:
            for filename, rows in generate_fixtures().items():
                path = FINANCE/filename
                assert path.read_bytes()==encode_csv(rows)
                table = arrow_csv.read_csv(path)
                assert table.equals(pq.read_table(path.with_suffix(".parquet")))
                query = f"SELECT * FROM {path.stem} ORDER BY ALL"
                expected = sorted([tuple(r.values()) for r in table.to_pylist()])
                assert db.execute(query).fetchall()==expected
                assert sorted(lite.execute(f"SELECT * FROM {path.stem}")) == [
                    tuple(v.isoformat() if hasattr(v,"isoformat") else v for v in row) for row in expected]
            assert lite.execute(f"SELECT sum(outstanding_balance_usd) FROM {LOANS}").fetchone()[0]==312247000
    finally:
        lite.close()
    with tempfile.TemporaryDirectory() as tmp, ZipFile(FINANCE/"loans-delta.zip") as z:
        z.extractall(tmp)
        delta=DeltaTable(tmp)
        assert delta.version()==0
        assert delta.to_pyarrow_table(engine="datafusion").to_pylist()==arrow_csv.read_csv(FINANCE/(LOANS+".csv")).to_pylist()
    inbox=ROOT/"uncataloged"/"credit-review"
    assert "10%" in PdfReader(inbox/"review-guide.pdf").pages[0].extract_text()
    with (inbox/"credit_accounts.csv").open() as f, (inbox/"credit_requests.csv").open() as g:
        accounts=list(csv.DictReader(f))
        requests=list(csv.DictReader(g))
        ids={r["account_id"] for r in accounts}
        assert len(ids)==len(accounts)==20 and len(requests)==8 and all(r["account_id"] in ids for r in requests)
    print("Verified all file hashes, portfolio rows across formats, Delta snapshot, PDF and onboarding joins.")


if __name__ == "__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--build", action="store_true")
    args=parser.parse_args()
    if args.build:
        build()
        (ROOT/"manifest.json").write_text(json.dumps(manifest(),indent=2)+"\n", encoding="utf-8",newline="\n")
    verify()
