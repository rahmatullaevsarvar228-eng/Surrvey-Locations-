"""PDF report. Charts are drawn with ReportLab, no browser is required."""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.graphics.charts.legends import Legend
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

from core import calculations as calc
from core.debt import amortize
from core.strategies import compare_strategies, run_scenarios
from ui.formatting import (display, insights, loan_name, money, percent,
                           scenario_description, strategy_rows, summary_rows)

FONTS = Path(__file__).resolve().parents[1] / "assets" / "fonts"
TEAL = colors.HexColor("#0F766E")
GRID = colors.HexColor("#E2E8F0")
SERIES = [colors.HexColor(c) for c in
          ("#0F766E", "#B45309", "#BE123C", "#2563EB", "#7C3AED", "#475569")]
WIDTH = A4[0] - 30 * mm


def _register_fonts():
    if "Report" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("Report", str(FONTS / "DejaVuSans.ttf")))
        pdfmetrics.registerFont(TTFont("ReportBold", str(FONTS / "DejaVuSans-Bold.ttf")))


BODY = ParagraphStyle("body", fontName="Report", fontSize=9, leading=13)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=7.5, leading=9.5)
HEAD = ParagraphStyle("head", parent=CELL, fontName="ReportBold", textColor=colors.white)
H1 = ParagraphStyle("h1", fontName="ReportBold", fontSize=16, leading=20, textColor=TEAL)
H2 = ParagraphStyle("h2", fontName="ReportBold", fontSize=11.5, leading=15,
                    spaceBefore=12, spaceAfter=6, keepWithNext=True)


def _p(text, style=BODY):
    return Paragraph(escape(str(text)), style)


def _table(rows, first_width=0.36):
    n = len(rows[0])
    widths = [WIDTH * first_width] + [WIDTH * (1 - first_width) / (n - 1)] * (n - 1)
    data = [[_p(v, HEAD if i == 0 else CELL) for v in row] for i, row in enumerate(rows)]
    table = Table(data, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TEAL),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, GRID),
        ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return table


def _chart(title, series, tr):
    """series: list of (name, values for months 0..12)."""
    legend_rows = len(series)
    drawing = Drawing(WIDTH, 170 + 11 * legend_rows)
    top = drawing.height
    drawing.add(String(0, top - 10, f"{title}, {tr('uzs')}", fontName="ReportBold", fontSize=9))
    plot = LinePlot()
    plot.x, plot.y = 55, 25 + 11 * legend_rows
    plot.width, plot.height = WIDTH - 70, 120
    plot.data = [list(enumerate(values)) for _, values in series]
    high = max((v for _, values in series for v in values), default=0)
    plot.yValueAxis.valueMin = 0
    plot.yValueAxis.valueMax = high * 1.08 if high > 0 else 1
    plot.yValueAxis.labelTextFormat = lambda v: (
        f"{v / 1e6:,.1f}M" if high >= 1e6 else money(v))
    plot.yValueAxis.labels.fontName = plot.xValueAxis.labels.fontName = "Report"
    plot.yValueAxis.labels.fontSize = plot.xValueAxis.labels.fontSize = 7
    plot.yValueAxis.visibleGrid = True
    plot.yValueAxis.gridStrokeColor = GRID
    plot.xValueAxis.valueMin, plot.xValueAxis.valueMax = 0, 12
    plot.xValueAxis.valueSteps = list(range(13))
    for i in range(len(series)):
        plot.lines[i].strokeColor = SERIES[i % len(SERIES)]
        plot.lines[i].strokeWidth = 1.8
        # different dashes keep coinciding lines visible
        plot.lines[i].strokeDashArray = [None, [6, 3], [2, 2]][i % 3]
    drawing.add(plot)
    legend = Legend()
    legend.x, legend.y = 55, 11 * legend_rows
    legend.fontName, legend.fontSize = "Report", 7
    legend.columnMaximum = legend_rows
    legend.dx = legend.dy = 7
    legend.deltay = 11
    legend.yGap = 0
    legend.alignment = "right"
    legend.colorNamePairs = [(SERIES[i % len(SERIES)], name)
                             for i, (name, _) in enumerate(series)]
    drawing.add(legend)
    return drawing


def build_pdf(h, shock, cash_buffer, tr, profile: dict) -> bytes:
    _register_fonts()
    results = run_scenarios(h, shock)
    outcomes = compare_strategies(h, shock, cash_buffer)
    story = [_p(tr("report_title"), H1)]
    if profile.get("household_name"):
        story.append(_p(profile["household_name"]))
    story += [Spacer(1, 6), _p(tr("disclaimer"), CELL), _p(tr("inputs"), H2)]

    pair = [tr("metric"), tr("value")]
    target = calc.reserve_target(h)
    burden = calc.debt_burden(h)
    story.append(_table([pair] + [[label, value] for label, value in [
        (tr("members"), profile.get("members", 1)),
        (tr("total_income"), money(calc.total_income(h))),
        (tr("total_essential"), money(calc.essential_expenses(h))),
        (tr("total_discretionary"), money(calc.discretionary_expenses(h))),
        (tr("monthly_cash_flow"), money(calc.monthly_cash_flow(h))),
        (tr("available_savings"), money(h.available_savings)),
        (tr("protected_savings"), money(h.protected_savings)),
        (tr("reserve_target"), money(target)),
        (tr("total_coverage"), percent(calc.coverage(calc.total_savings(h), target), tr)),
        (tr("available_coverage"), percent(calc.coverage(h.available_savings, target), tr)),
        (tr("debt_burden"), tr("na") if burden is None else f"{burden:.1f}%"),
        (tr("cash_buffer"), money(cash_buffer)),
    ]], 0.55))

    expenses = [[e.name, tr("essential" if e.essential else "discretionary"),
                 money(e.amount)] for e in h.expenses if e.amount]
    if expenses:
        story += [_p(tr("expenses"), H2),
                  _table([[tr("category"), "", tr("amount")]] + expenses, 0.5)]
    if h.loans:
        rows = [[tr("loan_name"), tr("balance"), tr("annual_rate"), tr("monthly_payment"),
                 tr("remaining_months"), tr("total_interest")]]
        for i, l in enumerate(h.loans):
            rows.append([loan_name(l, i, tr), money(l.balance), f"{l.annual_rate:g}",
                         money(l.monthly_payment), l.remaining_months,
                         money(amortize(l).total_interest)])
        story += [_p(tr("nav_loans"), H2), _table(rows, 0.25)]

    story.append(_p(tr("scenarios"), H2))
    story += [_p(f"{tr('scn_' + c)}. {scenario_description(c, shock, tr)}") for c in "ABC"]
    columns = [summary_rows(s, tr) for _, s in results]
    story += [Spacer(1, 6), _table(
        [[tr("metric")] + [tr(f"scn_{c}") for c in "ABC"]]
        + [[columns[0][i][0]] + [display(c[i][1]) for c in columns]
           for i in range(len(columns[0]))])]
    story.append(_p(tr("no_prepay_note"), CELL))

    story.append(_p(tr("insights"), H2))
    story += [_p("• " + text) for text in insights(h, results, tr)]

    story.append(_p(tr("nav_strategy"), H2))
    for code in "ABC":
        a, b = [o for o in outcomes if o.scenario_code == code]
        rows_a, rows_b = strategy_rows(a, tr), strategy_rows(b, tr)
        story.append(KeepTogether([
            _p(tr(f"scn_{code}"), BODY),
            _table([[tr("metric"), tr(a.strategy), tr(b.strategy)]]
                   + [[x[0], display(x[1]), display(y[1])] for x, y in zip(rows_a, rows_b)],
                   0.46),
            Spacer(1, 8)]))
    story.append(_p(tr("tradeoff_note"), CELL))

    cash = [(tr(f"scn_{r.scenario.code}"),
             [r.initial_cash] + [m.ending_cash for m in r.months]) for r, _ in results]
    story.append(KeepTogether(_chart(tr("ch_cash"), cash, tr)))
    for result, _ in results:
        n = len(result.months) + 1
        story.append(KeepTogether(_chart(
            f"{tr('ch_recovery')}: {tr('scn_' + result.scenario.code)}",
            [(tr("available_savings"),
              [result.initial_cash] + [m.ending_cash for m in result.months]),
             (tr("total_savings"),
              [result.initial_total_savings] + [m.total_savings for m in result.months]),
             (tr("reserve_target"), [result.reserve_target] * n),
             (tr("initial_level"), [result.initial_cash] * n)], tr)))
    if h.loans:
        base = results[0][0]
        story.append(KeepTogether(_chart(tr("ch_debt"), [
            (loan_name(l, i, tr), [l.balance] + [m.loan_balances[i] for m in base.months])
            for i, l in enumerate(h.loans)], tr)))

    story.append(_p(tr("assumptions"), H2))
    story += [_p(f"• {tr(f'as_{i}')}") for i in range(1, 6)]

    buffer = BytesIO()
    SimpleDocTemplate(buffer, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm,
                      topMargin=14 * mm, bottomMargin=14 * mm,
                      title=tr("report_title")).build(story)
    return buffer.getvalue()
