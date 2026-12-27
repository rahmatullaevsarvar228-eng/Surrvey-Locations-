"""Excel export: seven sheets with raw numbers for further analysis."""
from __future__ import annotations

from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from openpyxl import Workbook
from openpyxl.drawing.spreadsheet_drawing import SpreadsheetDrawing
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet._writer import WorksheetWriter
from openpyxl.writer.excel import ExcelWriter

from core import calculations as calc
from core.debt import amortize
from core.models import HORIZON_MONTHS
from core.strategies import compare_strategies, run_scenarios
from shared.formatting import (insights, loan_name, month_rows, scenario_description,
                           strategy_rows, summary_rows)

SHEETS = ["Household Profile", "Income & Expenses", "Loans", "Monthly Simulation",
          "Scenario Comparison", "Strategy Comparison", "Summary"]


class _InMemoryWriter(ExcelWriter):
    """openpyxl normally spools each sheet to a temporary file on disk.

    User data must not reach the server's disk, so sheets are built in memory.
    """

    def write_worksheet(self, ws):
        ws._drawing = SpreadsheetDrawing()
        out = BytesIO()
        writer = WorksheetWriter(ws, out=out)
        writer.write()
        ws._rels = writer._rels
        self._archive.writestr(ws.path[1:], out.getvalue())
        self.manifest.append(ws)


def _write(ws, header, rows):
    ws.append(header)
    for row in rows:
        ws.append(row)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="0F766E")
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            if isinstance(cell.value, str):
                cell.data_type = "s"  # user text is never treated as a formula
            elif isinstance(cell.value, (int, float)):
                cell.number_format = "#,##0.##" if cell.value % 1 else "#,##0"
    for index, column in enumerate(ws.columns, 1):
        width = max(len(str(c.value or "")) for c in column)
        ws.column_dimensions[get_column_letter(index)].width = min(max(width + 2, 12), 60)
    ws.freeze_panes = "A2"


def build_excel(h, shock, cash_buffer, tr, profile: dict) -> bytes:
    results = run_scenarios(h, shock)
    outcomes = compare_strategies(h, shock, cash_buffer)
    wb = Workbook()
    wb.remove(wb.active)
    ws = {name: wb.create_sheet(name) for name in SHEETS}
    pair = [tr("metric"), tr("value")]
    target = calc.reserve_target(h)

    _write(ws["Household Profile"], pair, [
        [tr("members"), profile.get("members", 1)],
        [tr("available_savings"), h.available_savings],
        [tr("protected_savings"), h.protected_savings],
        [tr("total_savings"), calc.total_savings(h)],
        [tr("reserve_months"), h.reserve_months],
        [tr("reserve_target"), target],
        [tr("income_drop"), shock.income_drop_pct],
        [tr("income_months"), shock.income_drop_months],
        [tr("expense_up"), shock.expense_increase_pct],
        [tr("expense_start"), shock.expense_start_month],
        [tr("expense_duration"), shock.expense_duration_months],
        [tr("cash_buffer"), cash_buffer],
    ])

    rows = [[tr("income"), tr(key), getattr(h, key)] for key in
            ("main_income", "additional_income", "other_income")]
    if h.include_irregular:
        rows.append([tr("income"), tr("irregular_income"), h.irregular_income])
    rows += [[tr("essential" if e.essential else "discretionary"), e.name, e.amount]
             for e in h.expenses]
    _write(ws["Income & Expenses"], [tr("metric"), tr("category"), tr("amount")], rows)

    loans = []
    for i, l in enumerate(h.loans):
        s = amortize(l)
        loans.append([loan_name(l, i, tr), l.original_amount, l.balance, l.annual_rate,
                      l.monthly_payment, l.remaining_months, l.next_payment_date,
                      l.prepayment_fee_pct, l.prepayment_fee_fixed, tr("annuity"),
                      round(s.total_interest), round(s.balance_after(HORIZON_MONTHS)),
                      s.months])
    _write(ws["Loans"], [tr(k) for k in (
        "loan_name", "original_amount", "balance", "annual_rate", "monthly_payment",
        "remaining_months", "next_date", "fee_pct", "fee_fixed", "schedule_type",
        "total_interest", "balance_12", "payoff_period")], loans)

    header, rows = None, []
    runs = [(r, tr("no_early")) for r, _ in results] + [(o.result, tr(o.strategy)) for o in outcomes]
    for result, strategy in runs:
        for record in month_rows(result, tr):
            header = header or [tr("scenario"), tr("strategy")] + list(record)
            rows.append([tr(f"scn_{result.scenario.code}"), strategy, *record.values()])
    _write(ws["Monthly Simulation"], header, rows)

    columns = [summary_rows(s, tr) for _, s in results]
    _write(ws["Scenario Comparison"],
           [tr("metric")] + [tr(f"scn_{c}") for c in "ABC"],
           [[columns[0][i][0]] + [c[i][1] for c in columns]
            for i in range(len(columns[0]))])

    columns = [strategy_rows(o, tr) for o in outcomes]
    _write(ws["Strategy Comparison"],
           [tr("metric")] + [f"{o.scenario_code}: {tr(o.strategy)}" for o in outcomes],
           [[columns[0][i][0]] + [c[i][1] for c in columns]
            for i in range(len(columns[0]))])

    burden = calc.debt_burden(h)
    months = calc.reserve_in_months(h)
    rows = [
        [tr("total_income"), calc.total_income(h)],
        [tr("total_expenses"), calc.total_expenses(h)],
        [tr("monthly_cash_flow"), calc.monthly_cash_flow(h)],
        [tr("total_debt"), calc.total_debt(h)],
        [tr("debt_burden") + ", %", tr("na") if burden is None else round(burden, 1)],
        [tr("reserve_in_months"), tr("na") if months is None else round(months, 1)],
    ]
    rows += [[tr("insights"), text] for text in insights(h, results, tr)]
    rows += [[tr(f"scn_{c}"), scenario_description(c, shock, tr)] for c in "ABC"]
    rows += [[tr("assumptions"), tr(f"as_{i}")] for i in range(1, 6)]
    rows.append([tr("assumptions"), tr("disclaimer")])
    _write(ws["Summary"], pair, rows)

    buffer = BytesIO()
    archive = ZipFile(buffer, "w", ZIP_DEFLATED, allowZip64=True)
    _InMemoryWriter(wb, archive).save()
    return buffer.getvalue()
