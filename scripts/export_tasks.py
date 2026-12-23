"""Export every openspec/changes/*/tasks.md task to docs/plan/tasks.xlsx (one row per task).

Run: uv run --with openpyxl python scripts/export_tasks.py
Overwrites the file: owner/status typed into the sheet are kept by matching the task ID.
"""
import re
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/plan/tasks.xlsx"
# build order, sheet name, readiness
CHANGES = [
    ("setup-foundation", "Project setup", "Waiting: 5 choices"),
    ("identity-and-access", "Login & team", "Ready"),
    ("meta-channel-connection", "Meta connection", "Waiting: planning"),
    ("contacts", "Contacts", "Ready"),
    ("unified-inbox", "Unified inbox", "Ready"),
    ("ai-agent-runtime", "AI agent & controls", "Ready"),
    ("agent-connectors", "Knowledge & offers", "Ready"),
    ("playground", "Playground", "Ready"),
    ("tagging", "Tagging", "Ready"),
    ("campaigns", "Campaigns", "Ready"),
    ("plans-and-usage", "Plans", "Ready"),
    ("multi-business-overview", "Overview dashboard", "Ready"),
    ("platform-ops", "Notifications", "Ready"),
    ("platform-admin", "Platform admin", "Ready"),
]
HEAD = ["ID", "Feature", "Group", "Task", "Owner", "Hours", "Depends on", "Tests first", "Spec", "Status"]
WIDTH = [11, 20, 14, 60, 12, 8, 34, 46, 20, 13]
PEOPLE = "Ashwin,Libin,Ahmed,Akshaj"
STATUS = "To do,In progress,In review,Done,Blocked"

LINE = re.compile(r"^- \[([ x])\] (\d+\.\d+) (.+)$")


def parse(change):
    group, rows = "", []
    for line in (ROOT / "openspec/changes" / change / "tasks.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            group = re.sub(r"^## \d+\.\s*", "", line)
        elif m := LINE.match(line):
            text, sep, meta = m[3].rpartition(" — ")
            parts = [p.strip() for p in meta.split(" · ", 3)]
            hours = re.fullmatch(r"([\d.]+)\s*h", parts[1]) if len(parts) == 4 else None
            if not (sep and hours):
                raise SystemExit(f"{change} {m[2]}: bad task line: {line}")
            rows.append((m[1] == "x", m[2], group, text, float(hours[1]), parts[2], parts[3]))
        elif line.startswith("- ["):
            raise SystemExit(f"{change}: bad task line: {line}")
    return rows


def main():
    kept = {}
    if OUT.exists():
        for r in load_workbook(OUT)["Tasks"].iter_rows(min_row=2, values_only=True):
            kept[r[0]] = (r[4], r[9])
    wb = Workbook()
    ws = wb.active
    ws.title = "Tasks"
    ws.append(HEAD)
    codes = {}
    for n, (change, feature, ready) in enumerate(CHANGES, 1):
        codes[change] = n
        for done, tid, group, text, hours, deps, tests in parse(change):
            key = f"{n:02d}-{tid}"
            owner, status = kept.get(key, (None, None))
            ws.append([key, feature, group, text, owner, hours, deps, tests, ready,
                       "Done" if done else status or "To do"])
    last = ws.max_row
    head_fill, head_font = PatternFill("solid", fgColor="1F3A5F"), Font(bold=True, color="FFFFFF")
    for sheet_row in ws.iter_rows(min_row=2):
        for c in sheet_row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for i, w in enumerate(WIDTH, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "E2"
    ws.auto_filter.ref = f"A1:J{last}"
    for col, options in (("E", PEOPLE), ("J", STATUS)):
        dv = DataValidation(type="list", formula1=f'"{options}"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"{col}2:{col}{last}")
    for text, color in (("Done", "D5EBD8"), ("Blocked", "F6D5D5"), ("In progress", "FFF0C9")):
        ws.conditional_formatting.add(f"J2:J{last}", FormulaRule(formula=[f'$J2="{text}"'], fill=PatternFill("solid", bgColor=color)))
    ws.conditional_formatting.add(f"I2:I{last}", FormulaRule(formula=['LEFT($I2,7)="Waiting"'], fill=PatternFill("solid", bgColor="FFF0C9")))

    s = wb.create_sheet("Summary", 0)
    s.append(["No.", "Feature", "Spec", "Tasks", "Hours", "Hours done", "No owner yet"])
    for change, feature, ready in CHANGES:
        r = s.max_row + 1
        s.append([codes[change], feature, ready,
                  f"=COUNTIF(Tasks!$B$2:$B${last},B{r})",
                  f"=SUMIF(Tasks!$B$2:$B${last},B{r},Tasks!$F$2:$F${last})",
                  f'=SUMIFS(Tasks!$F$2:$F${last},Tasks!$B$2:$B${last},B{r},Tasks!$J$2:$J${last},"Done")',
                  f'=COUNTIFS(Tasks!$B$2:$B${last},B{r},Tasks!$E$2:$E${last},"")'])
    end = s.max_row
    s.append(["", "Total", ""] + [f"=SUM({c}2:{c}{end})" for c in "DEFG"])
    for c in s[s.max_row]:
        c.font = Font(bold=True)
    s.append([])
    s.append(["", "Person", "", "Tasks", "Hours", "Hours done"])
    ph = s.max_row
    for p in PEOPLE.split(","):
        r = s.max_row + 1
        s.append(["", p, "", f"=COUNTIF(Tasks!$E$2:$E${last},B{r})",
                  f"=SUMIF(Tasks!$E$2:$E${last},B{r},Tasks!$F$2:$F${last})",
                  f'=SUMIFS(Tasks!$F$2:$F${last},Tasks!$E$2:$E${last},B{r},Tasks!$J$2:$J${last},"Done")'])
    for sheet, rows in ((ws, [1]), (s, [1, ph])):
        for r in rows:
            for c in sheet[r]:
                c.fill, c.font = head_fill, head_font
                c.alignment = Alignment(wrap_text=True, vertical="center")
    for i, w in enumerate([6, 24, 22, 9, 9, 12, 14], 1):
        s.column_dimensions[get_column_letter(i)].width = w
    s.freeze_panes = "A2"
    wb.save(OUT)
    print(f"{last - 1} tasks -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
