
from pathlib import Path
import sqlite3
import tempfile
import warnings

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image, PageBreak, KeepTogether
)

warnings.filterwarnings("ignore")

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "db" / "nifty100.db"
OUTPUT_DIR = BASE_DIR / "output" / "tearsheets"

PROS_FILE = BASE_DIR / "output" / "pros_cons_generated.csv"
CAPITAL_FILE = BASE_DIR / "output" / "capital_allocation_analysis.xlsx"
CASHFLOW_FILE = BASE_DIR / "output" / "cashflow_intelligence.xlsx"

TEST_COMPANIES = ["TCS", "HDFCBANK", "RELIANCE", "SUNPHARMA", "TATASTEEL"]

NAVY = colors.HexColor("#142D4E")
BLUE = colors.HexColor("#2874A6")
LIGHT_BLUE = colors.HexColor("#EAF2F8")
LIGHT_GREY = colors.HexColor("#F3F5F7")
DARK = colors.HexColor("#263238")
GREEN = colors.HexColor("#198754")
RED = colors.HexColor("#C0392B")


def load_data():
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    conn = sqlite3.connect(DB_PATH)

    tables = {}
    for name in [
        "companies", "profitandloss", "balancesheet",
        "cashflow", "financial_ratios"
    ]:
        tables[name] = pd.read_sql_query(
            f"SELECT * FROM {name}", conn
        )

    conn.close()

    pros = pd.read_csv(PROS_FILE) if PROS_FILE.exists() else pd.DataFrame()
    capital = (
        pd.read_excel(CAPITAL_FILE, sheet_name="Annual Patterns")
        if CAPITAL_FILE.exists() else pd.DataFrame()
    )
    cash_intelligence = (
        pd.read_excel(CASHFLOW_FILE, sheet_name="Cash Flow Intelligence")
        if CASHFLOW_FILE.exists() else pd.DataFrame()
    )

    return tables, pros, capital, cash_intelligence


def clean_year_data(df):
    if df.empty or "year" not in df.columns:
        return df

    result = df.copy()
    result["year"] = pd.to_numeric(result["year"], errors="coerce")
    result = result.dropna(subset=["year"])
    result["year"] = result["year"].astype(int)
    result = result.sort_values("year")
    result = result.drop_duplicates(subset=["company_id", "year"], keep="last")

    return result


def number(value, suffix=""):
    try:
        if pd.isna(value):
            return "N/A"
        return f"{float(value):,.2f}{suffix}"
    except (ValueError, TypeError):
        return "N/A"


def make_chart(df, x, y_columns, labels, title, path, ylabel="Value"):
    fig, ax = plt.subplots(figsize=(7.2, 2.5))

    plotted = False
    for column, label in zip(y_columns, labels):
        if column in df.columns:
            values = pd.to_numeric(df[column], errors="coerce")
            if values.notna().any():
                ax.plot(df[x], values, marker="o", linewidth=1.8, label=label)
                plotted = True

    ax.set_title(title, fontsize=11, fontweight="bold")
    ax.set_xlabel("Year")
    ax.set_ylabel(ylabel)
    ax.grid(True, alpha=0.25)

    if plotted:
        ax.legend(fontsize=8)

    fig.tight_layout()
    fig.savefig(path, dpi=140, bbox_inches="tight")
    plt.close(fig)


def make_dual_axis_chart(df, path, roce_value=None):
    fig, ax1 = plt.subplots(figsize=(7.2, 2.5))

    if "return_on_equity_pct" in df.columns:
        roe = pd.to_numeric(df["return_on_equity_pct"], errors="coerce")
        ax1.plot(df["year"], roe, marker="o", label="ROE (%)")
    ax1.set_xlabel("Year")
    ax1.set_ylabel("ROE (%)")
    ax1.grid(True, alpha=0.25)

    ax2 = ax1.twinx()
    if roce_value is not None and pd.notna(roce_value):
        ax2.axhline(
            float(roce_value),
            linestyle="--",
            linewidth=1.8,
            label="Company ROCE reference"
        )
        ax2.set_ylabel("ROCE (%)")
    else:
        ax2.set_ylabel("ROCE unavailable")

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    if lines1 or lines2:
        ax1.legend(lines1 + lines2, labels1 + labels2, fontsize=8)

    ax1.set_title("ROE trend and reported ROCE reference", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=140, bbox_inches="tight")
    plt.close(fig)


def make_balance_chart(row, path):
    labels = ["Fixed Assets", "CWIP", "Investments", "Other Assets"]
    asset_cols = ["fixed_assets", "cwip", "investments", "other_asset"]

    values = []
    for col in asset_cols:
        value = row.get(col, 0)
        values.append(0 if pd.isna(value) else max(float(value), 0))

    fig, ax = plt.subplots(figsize=(7.2, 2.3))
    bottom = 0

    for label, value in zip(labels, values):
        ax.bar(["Assets"], [value], bottom=bottom, label=label)
        bottom += value

    ax.set_title("Latest Available Balance Sheet – Asset Composition")
    ax.set_ylabel("Amount")
    ax.legend(fontsize=8, loc="upper right")
    fig.tight_layout()
    fig.savefig(path, dpi=140, bbox_inches="tight")
    plt.close(fig)


def make_cashflow_chart(row, path):
    labels = ["Operating", "Investing", "Financing", "Net Cash"]
    columns = [
        "operating_activity", "investing_activity",
        "financing_activity", "net_cash_flow"
    ]

    values = []
    for col in columns:
        value = row.get(col, 0)
        values.append(0 if pd.isna(value) else float(value))

    fig, ax = plt.subplots(figsize=(7.2, 2.3))
    bars = ax.bar(labels, values)

    for bar, value in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value,
            f"{value:,.0f}",
            ha="center",
            va="bottom" if value >= 0 else "top",
            fontsize=8
        )

    ax.axhline(0, color="black", linewidth=0.7)
    ax.set_title("Cash Flow Overview")
    ax.set_ylabel("Amount")
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()
    fig.savefig(path, dpi=140, bbox_inches="tight")
    plt.close(fig)


def make_styles():
    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="CompanyTitle",
        parent=styles["Title"],
        textColor=colors.white,
        fontSize=19,
        leading=23,
        alignment=TA_LEFT
    ))

    styles.add(ParagraphStyle(
        name="SectionHeading",
        parent=styles["Heading2"],
        textColor=NAVY,
        fontSize=11,
        leading=14,
        spaceBefore=5,
        spaceAfter=5
    ))

    styles.add(ParagraphStyle(
        name="SmallText",
        parent=styles["BodyText"],
        fontSize=7.5,
        leading=10,
        textColor=DARK
    ))

    styles.add(ParagraphStyle(
        name="InsightText",
        parent=styles["BodyText"],
        fontSize=8,
        leading=11,
        spaceAfter=3
    ))

    return styles


def header_table(company_name, company_id):
    title = Paragraph(
        f"{company_name}<br/><font size='9'>Company ID: {company_id}</font>",
        make_styles()["CompanyTitle"]
    )

    table = Table([[title]], colWidths=[174 * mm], rowHeights=[20 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return table


def kpi_table(company, pl, ratios):
    latest_pl = pl.iloc[-1] if not pl.empty else pd.Series(dtype=object)
    latest_ratio = ratios.iloc[-1] if not ratios.empty else pd.Series(dtype=object)

    items = [
        ("Latest Sales", number(latest_pl.get("sales"))),
        ("Net Profit", number(latest_pl.get("net_profit"))),
        ("ROE", number(company.get("roe_percentage"), "%")),
        ("ROCE", number(company.get("roce_percentage"), "%")),
        ("EPS", number(latest_pl.get("eps"))),
        ("P/E", number(latest_ratio.get("pe_ratio"))),
    ]

    cells = []
    for label, value in items:
        cells.append(
            Paragraph(
                f"<b>{label}</b><br/><font color='#2874A6' size='11'>{value}</font>",
                make_styles()["SmallText"]
            )
        )

    data = [cells[:3], cells[3:]]
    table = Table(data, colWidths=[58 * mm] * 3, rowHeights=[15 * mm, 15 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BLUE),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.white),
        ("INNERGRID", (0, 0), (-1, -1), 2, colors.white),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
    ]))
    return table


def create_tearsheet(company_id, tables, pros, capital, cash_intelligence):
    companies = tables["companies"]
    matched = companies[
        companies["id"].astype(str).str.upper() == company_id.upper()
    ]

    if matched.empty:
        matched = companies[
            companies["company_name"].astype(str).str.upper().str.contains(
                company_id.upper(), na=False
            )
        ]

    if matched.empty:
        print(f"SKIPPED: Company not found - {company_id}")
        return False

    company = matched.iloc[0]
    actual_id = str(company["id"])
    company_name = str(company["company_name"])

    def get_company_data(table_name):
        df = tables[table_name]
        df = df[df["company_id"].astype(str) == actual_id]
        return clean_year_data(df)

    pl = get_company_data("profitandloss")
    bs = get_company_data("balancesheet")
    cf = get_company_data("cashflow")
    ratios = get_company_data("financial_ratios")

    if pl["year"].nunique() < 3:
        print(f"SKIPPED: Less than 3 years of P&L data - {actual_id}")
        return False

    pl = pl.tail(10)
    ratios = ratios.tail(10)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    safe_name = "".join(
        char if char.isalnum() or char in "-_" else "_"
        for char in actual_id
    )
    pdf_path = OUTPUT_DIR / f"{safe_name}_tearsheet.pdf"

    styles = make_styles()
    story = []

    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)

        revenue_chart = temp / "revenue.png"
        roe_chart = temp / "roe.png"
        balance_chart = temp / "balance.png"
        cash_chart = temp / "cashflow.png"

        make_chart(
            pl, "year", ["sales", "net_profit"],
            ["Revenue", "Net Profit"],
            "Revenue and Net Profit – 10 Year Trend",
            revenue_chart
        )

        make_dual_axis_chart(
            ratios, roe_chart, company.get("roce_percentage")
        )

        latest_bs = bs.iloc[-1] if not bs.empty else pd.Series(dtype=object)
        latest_cf = cf.iloc[-1] if not cf.empty else pd.Series(dtype=object)

        make_balance_chart(latest_bs, balance_chart)
        make_cashflow_chart(latest_cf, cash_chart)

        # PAGE 1
        story.append(header_table(company_name, actual_id))
        story.append(Spacer(1, 5 * mm))
        story.append(Paragraph("Company Snapshot", styles["SectionHeading"]))
        story.append(kpi_table(company, pl, ratios))
        story.append(Spacer(1, 3 * mm))

        story.append(Paragraph("Financial Performance", styles["SectionHeading"]))
        story.append(Image(str(revenue_chart), width=170 * mm, height=59 * mm))
        story.append(Spacer(1, 2 * mm))
        story.append(Image(str(roe_chart), width=170 * mm, height=58 * mm))

        story.append(Paragraph(
            "Note: ROCE is displayed as the company-level reported reference "
            "because annual ROCE history is not available in the source tables.",
            styles["SmallText"]
        ))

        # PAGE 2
        story.append(PageBreak())
        story.append(header_table(company_name, actual_id))
        story.append(Spacer(1, 4 * mm))

        story.append(Paragraph("Balance Sheet Analysis", styles["SectionHeading"]))
        if not bs.empty:
            story.append(Paragraph(
                f"Latest available year: {int(latest_bs['year'])}",
                styles["SmallText"]
            ))
        story.append(Image(str(balance_chart), width=170 * mm, height=52 * mm))

        story.append(Paragraph("Cash Flow Analysis", styles["SectionHeading"]))
        if not cf.empty:
            story.append(Paragraph(
                f"Latest available year: {int(latest_cf['year'])}",
                styles["SmallText"]
            ))
        story.append(Image(str(cash_chart), width=170 * mm, height=50 * mm))

        story.append(Paragraph("Pros and Cons", styles["SectionHeading"]))

        company_insights = (
            pros[pros["company_id"].astype(str) == actual_id]
            if not pros.empty and "company_id" in pros.columns
            else pd.DataFrame()
        )

        pros_list = company_insights[
            company_insights["insight_type"].str.lower() == "pro"
        ].head(4) if not company_insights.empty else pd.DataFrame()

        cons_list = company_insights[
            company_insights["insight_type"].str.lower() == "con"
        ].head(4) if not company_insights.empty else pd.DataFrame()

        insight_rows = [[
            Paragraph("<b>Strengths</b>", styles["SmallText"]),
            Paragraph("<b>Risks / Concerns</b>", styles["SmallText"])
        ]]

        max_rows = max(len(pros_list), len(cons_list), 1)

        for i in range(max_rows):
            pro_text = (
                str(pros_list.iloc[i]["insight"])
                if i < len(pros_list) else "No pro insight available."
            )
            con_text = (
                str(cons_list.iloc[i]["insight"])
                if i < len(cons_list) else "No con insight available."
            )
            insight_rows.append([
                Paragraph("• " + pro_text, styles["SmallText"]),
                Paragraph("• " + con_text, styles["SmallText"])
            ])

        insight_table = Table(
            insight_rows, colWidths=[85 * mm, 85 * mm], repeatRows=1
        )
        insight_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BLUE),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(insight_table)

        story.append(Spacer(1, 3 * mm))
        story.append(Paragraph(
            "Capital Allocation Intelligence",
            styles["SectionHeading"]
        ))

        pattern = "Not available"
        confidence = "N/A"

        if not cash_intelligence.empty:
            row = cash_intelligence[
                cash_intelligence["company_id"].astype(str) == actual_id
            ]
            if not row.empty:
                pattern = str(row.iloc[0].get("capital_allocation", pattern))
                confidence = number(
                    row.iloc[0].get("capital_allocation_confidence"), "%"
                )

        allocation = Table([[
            Paragraph(
                f"<b>{pattern}</b><br/>Confidence: {confidence}",
                styles["SmallText"]
            )
        ]], colWidths=[170 * mm])

        allocation.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BLUE),
            ("BOX", (0, 0), (-1, -1), 1, BLUE),
            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))
        story.append(allocation)

        doc = SimpleDocTemplate(
            str(pdf_path),
            pagesize=A4,
            rightMargin=18 * mm,
            leftMargin=18 * mm,
            topMargin=12 * mm,
            bottomMargin=12 * mm,
            title=f"{company_name} - Company Tearsheet",
            author="Nifty100 Analytics"
        )

        doc.build(story)

    print(f"CREATED: {pdf_path.name} ({pdf_path.stat().st_size:,} bytes)")
    return True


def main():
    print("STARTING COMPANY TEARSHEET GENERATION")
    print("Loading database and analytics files...")

    tables, pros, capital, cash_intelligence = load_data()

    print("Database loaded.")
    print("Generating test company PDFs...")

    success = 0
    for company_id in TEST_COMPANIES:
        try:
            if create_tearsheet(
                company_id, tables, pros, capital, cash_intelligence
            ):
                success += 1
        except Exception as exc:
            print(f"ERROR for {company_id}: {exc}")

    print("\nTEARSHEET GENERATION FINISHED")
    print(f"Successfully generated: {success}/{len(TEST_COMPANIES)}")
    print(f"Output folder: {OUTPUT_DIR}")

    pdf_files = list(OUTPUT_DIR.glob("*.pdf"))
    print(f"PDF files currently present: {len(pdf_files)}")

    for pdf in pdf_files:
        print(f"{pdf.name}: {pdf.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
