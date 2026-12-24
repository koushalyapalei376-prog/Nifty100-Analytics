
from pathlib import Path
import sqlite3
import pandas as pd

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table,
    TableStyle, PageBreak, KeepTogether
)

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "db" / "nifty100.db"
OUTPUT_DIR = ROOT / "output"
OUTPUT_FILE = OUTPUT_DIR / "nifty100_portfolio_report.pdf"

def load_data():
    con = sqlite3.connect(DB_PATH)

    companies = pd.read_sql_query(
        "SELECT id, company_name, roe_percentage, roce_percentage "
        "FROM companies ORDER BY company_name", con
    )

    pl = pd.read_sql_query(
        "SELECT company_id, year, sales, net_profit, eps "
        "FROM profitandloss", con
    )

    ratios = pd.read_sql_query(
        "SELECT company_id, year, debt_to_equity, "
        "return_on_equity_pct, interest_coverage, "
        "free_cash_flow_cr "
        "FROM financial_ratios", con
    )

    sectors = pd.read_sql_query(
        "SELECT company_id, broad_sector, sub_sector "
        "FROM sectors", con
    )

    con.close()
    return companies, pl, ratios, sectors

def number(value, suffix=""):
    if pd.isna(value):
        return "N/A"
    return f"{value:,.2f}{suffix}"

def generate():
    print("STARTING DAY 35 PORTFOLIO REPORT")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    companies, pl, ratios, sectors = load_data()

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CompanyTitle", parent=styles["Title"],
        textColor=colors.HexColor("#17365D"),
        fontSize=19, leading=23, spaceAfter=8
    )
    heading_style = ParagraphStyle(
        "SectionHeading", parent=styles["Heading2"],
        textColor=colors.HexColor("#17365D"),
        fontSize=11, leading=14, spaceBefore=8, spaceAfter=5
    )
    small_style = ParagraphStyle(
        "SmallText", parent=styles["BodyText"],
        fontSize=8, leading=11
    )

    doc = SimpleDocTemplate(
        str(OUTPUT_FILE),
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=13 * mm,
        bottomMargin=13 * mm
    )

    story = []
    generated = 0
    skipped = []

    story.append(Paragraph(
        "NIFTY 100 â€“ PORTFOLIO COMPANY REPORT",
        title_style
    ))
    story.append(Paragraph(
        "Consolidated fundamental and financial overview",
        styles["Normal"]
    ))
    story.append(Spacer(1, 8 * mm))

    annual_years = pl.copy()
    annual_years["year_num"] = pd.to_numeric(
        annual_years["year"], errors="coerce"
    )

    eligible_year_counts = (
        annual_years.dropna(subset=["year_num"])
        .groupby("company_id")["year_num"]
        .nunique()
    )

    eligible_count = sum(
        eligible_year_counts.get(cid, 0) >= 3
        for cid in companies["id"]
    )
    overview = [
        ["Portfolio Metric", "Value"],
        ["Companies in database", str(len(companies))],
        ["Companies with eligible annual history", str(eligible_count)],
        ["Data source", "Nifty100 Analytics SQLite Database"],
    ]

    overview_table = Table(overview, colWidths=[75*mm, 90*mm])
    overview_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17365D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ]))
    story.append(overview_table)
    story.append(Spacer(1, 5 * mm))
    story.append(Paragraph(
        "The following pages provide one-page summaries for companies "
        "with at least three distinct annual financial periods. "
        "Figures are based on the available database records.",
        small_style
    ))
    story.append(PageBreak())

    for _, company in companies.iterrows():
        cid = company["id"]
        name = str(company["company_name"])

        cpl = pl[pl["company_id"] == cid].copy()
        cpl["year_num"] = pd.to_numeric(cpl["year"], errors="coerce")
        cpl = cpl.dropna(subset=["year_num"])
        cpl = cpl.sort_values("year_num")
        cpl = cpl.drop_duplicates(subset=["year_num"], keep="last")

        if cpl["year_num"].nunique() < 3:
            skipped.append(name)
            continue

        latest = cpl.iloc[-1]
        previous = cpl.iloc[-2]

        sales_growth = None
        profit_growth = None

        if pd.notna(previous["sales"]) and previous["sales"] != 0:
            sales_growth = (
                (latest["sales"] / previous["sales"]) - 1
            ) * 100

        if pd.notna(previous["net_profit"]) and previous["net_profit"] != 0:
            profit_growth = (
                (latest["net_profit"] / previous["net_profit"]) - 1
            ) * 100

        cr = ratios[ratios["company_id"] == cid].copy()
        cr["year_num"] = pd.to_numeric(cr["year"], errors="coerce")
        cr = cr.dropna(subset=["year_num"]).sort_values("year_num")
        cr = cr.drop_duplicates(subset=["year_num"], keep="last")
        latest_ratio = cr.iloc[-1] if not cr.empty else None

        sector = sectors[sectors["company_id"] == cid]
        broad_sector = (
            str(sector.iloc[0]["broad_sector"])
            if not sector.empty else "Not Available"
        )
        sub_sector = (
            str(sector.iloc[0]["sub_sector"])
            if not sector.empty else "Not Available"
        )

        story.append(Paragraph(name, title_style))
        story.append(Paragraph(
            f"{broad_sector} | {sub_sector}",
            styles["Normal"]
        ))
        story.append(Spacer(1, 3 * mm))

        story.append(Paragraph("Company Overview", heading_style))
        story.append(Paragraph(
            f"Company: {name}<br/>"
            f"Annual periods available: {cpl['year_num'].nunique()}<br/>"
            f"Latest financial year: {int(latest['year_num'])}",
            small_style
        ))

        story.append(Paragraph("Latest Financial Performance", heading_style))

        performance = [
            ["Metric", "Latest Value", "Previous Value"],
            ["Sales", number(latest["sales"]), number(previous["sales"])],
            ["Net Profit", number(latest["net_profit"]), number(previous["net_profit"])],
            ["EPS", number(latest["eps"]), number(previous["eps"])],
            ["Sales Growth", number(sales_growth, "%"), "Year-on-year"],
            ["Profit Growth", number(profit_growth, "%"), "Year-on-year"],
        ]

        table = Table(
            performance,
            colWidths=[48*mm, 55*mm, 55*mm]
        )
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17365D")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 5),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ]))
        story.append(table)

        story.append(Paragraph("Financial Ratios", heading_style))

        if latest_ratio is not None:
            ratio_data = [
                ["Ratio", "Latest Value"],
                ["Debt to Equity", number(latest_ratio["debt_to_equity"])],
                ["Return on Equity", number(latest_ratio["return_on_equity_pct"], "%")],
                ["Interest Coverage", number(latest_ratio["interest_coverage"], "x")],
                ["Free Cash Flow (Cr)", number(latest_ratio["free_cash_flow_cr"])],
            ]
        else:
            ratio_data = [["Ratio", "Latest Value"], ["Data", "Not Available"]]

        ratio_table = Table(ratio_data, colWidths=[75*mm, 83*mm])
        ratio_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D9EAF7")),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 5),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
        ]))
        story.append(ratio_table)

        story.append(Paragraph("Company-level Return Metrics", heading_style))
        story.append(Paragraph(
            f"ROE: {number(company['roe_percentage'], '%')} | "
            f"ROCE: {number(company['roce_percentage'], '%')}",
            small_style
        ))

        story.append(Spacer(1, 4 * mm))
        story.append(Paragraph(
            "Note: This is an automated financial summary, not an "
            "investment recommendation. Missing values are shown as N/A. "
            "Growth rates compare the latest available annual period "
            "with the previous available annual period.",
            small_style
        ))

        story.append(PageBreak())
        generated += 1

    if story and isinstance(story[-1], PageBreak):
        story.pop()

    doc.build(story)

    print("\nPORTFOLIO REPORT COMPLETED")
    print("Companies in database:", len(companies))
    print("Company pages generated:", generated)
    print("Skipped (<3 annual years):", len(skipped))
    print("Skipped companies:", skipped)
    print("Output:", OUTPUT_FILE)
    print("File size:", OUTPUT_FILE.stat().st_size, "bytes")

if __name__ == "__main__":
    generate()
