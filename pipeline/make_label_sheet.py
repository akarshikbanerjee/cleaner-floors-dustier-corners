"""Build the hand-labelling workbook: 200 papers, 50 per source x period, shown
in random order without dates, sources or LLM codes (blind coding).

Writes data/labeling/label_sheet.xlsx (to fill in) and data/labeling/key.csv
(maps row numbers back to papers). Both stay local: abstracts are copyrighted.
"""
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "labeling"
df = pd.read_parquet(ROOT / "data" / "interim" / "papers.parquet",
                     columns=["openalex_id", "source", "period", "title", "abstract"]).dropna(subset=["abstract"])
df = df[df.period.isin(["pre", "post"])]
s = df.groupby(["source", "period"], observed=True).sample(50, random_state=2026)
s = s.sample(frac=1, random_state=7).reset_index(drop=True)
s["row_id"] = range(1, len(s) + 1)
OUT.mkdir(parents=True, exist_ok=True)
s[["row_id", "openalex_id", "source", "period"]].to_csv(OUT / "key.csv", index=False)

cols = [("contribution_type", ["theory", "empirical", "structural_computational", "mixed"]),
        ("theory_framework", ["TRUE", "FALSE"]),
        ("theory_depth", ["0", "1", "2", "3"]),
        ("identification", ["rct", "did", "iv", "rd", "event_study", "synthetic_control",
                            "structural_estimation", "descriptive_or_correlational", "none", "other"]),
        ("data_type", ["administrative", "survey", "experimental", "text", "financial_market",
                       "simulated", "other_observational", "none"]),
        ("n_specifications_mentioned", None), ("notes", None)]
wb = Workbook()
ws = wb.active
ws.title = "labels"
head = ["row_id", "title", "abstract"] + [c for c, _ in cols]
ws.append(head)
for r in s.itertuples():
    ws.append([r.row_id, r.title, r.abstract] + [None] * len(cols))
for i, (c, opts) in enumerate(cols, start=4):
    letter = ws.cell(1, i).column_letter
    if opts:
        dv = DataValidation(type="list", formula1='"' + ",".join(opts) + '"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"{letter}2:{letter}{len(s) + 1}")
    ws.column_dimensions[letter].width = 20
for c in ws[1]:
    c.font = Font(bold=True)
    c.fill = PatternFill("solid", fgColor="EEEEEE")
ws.column_dimensions["B"].width = 40
ws.column_dimensions["C"].width = 90
for row in ws.iter_rows(min_row=2):
    for c in row[:3]:
        c.alignment = Alignment(wrap_text=True, vertical="top")
ws.freeze_panes = "D2"
cb = wb.create_sheet("codebook")
for line in (ROOT / "docs" / "codebook.md").read_text().splitlines():
    cb.append([line])
cb.column_dimensions["A"].width = 140
wb.save(OUT / "label_sheet.xlsx")
print(len(s), "papers ->", OUT / "label_sheet.xlsx")
