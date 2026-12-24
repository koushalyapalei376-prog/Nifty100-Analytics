
from pathlib import Path
import importlib.util
import sqlite3
import sys
import traceback

import pandas as pd

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "db" / "nifty100.db"
COMPANY_OUTPUT = ROOT / "output" / "tearsheets"
SECTOR_OUTPUT = ROOT / "output" / "sector_reports"

COMPANY_OUTPUT.mkdir(parents=True, exist_ok=True)
SECTOR_OUTPUT.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# LOAD EXISTING TESTED TEARSHEET MODULE
# --------------------------------------------------

TEARSHEET_FILE = ROOT / "src" / "reports" / "tearsheet.py"

spec = importlib.util.spec_from_file_location(
    "tearsheet_module", TEARSHEET_FILE
)
tearsheet = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = tearsheet
spec.loader.exec_module(tearsheet)


# --------------------------------------------------
# SECTOR PDF GENERATOR
# --------------------------------------------------

def create_sector_pdf(sector_name, sector_data, filename):
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "SectorTitle",
        parent=styles["Title"],
        textColor=colors.HexColor("#17365D"),
        fontSize=18,
        spaceAfter=10,
    )

    subtitle_style = ParagraphStyle(
        "SectorSubtitle",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#555555"),
    )

    doc = SimpleDocTemplate(
        str(filename),
        pagesize=landscape(A4),
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
    )

    story = []

    story.append(Paragraph(sector_name, title_style))
    story.append(
        Paragraph(
            f"Nifty 100 Analytics | Companies covered: {len(sector_data)}",
            subtitle_style,
        )
    )
    story.append(Spacer(1, 12))

    table_data = [
        ["Company", "Sub-Sector", "Index Weight (%)"]
    ]

    for _, row in sector_data.iterrows():
        company = str(row.get("company_name", "N/A"))
        sub_sector = str(row.get("sub_sector", "N/A"))

        weight = row.get("index_weight_pct")
        if pd.isna(weight):
            weight_text = "N/A"
        else:
            weight_text = f"{float(weight):.2f}"

        table_data.append([company, sub_sector, weight_text])

    report_table = Table(
        table_data,
        colWidths=[85 * mm, 100 * mm, 45 * mm],
        repeatRows=1,
    )

    report_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17365D")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, colors.HexColor("#EAF0F7")]),
            ("ALIGN", (2, 1), (2, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ])
    )

    story.append(report_table)
    doc.build(story)


# --------------------------------------------------
# MAIN BATCH PROCESS
# --------------------------------------------------

def main():
    print("\nSTARTING DAY 34 BATCH REPORT GENERATION")
    print("-" * 55)

    print("Loading analytics data...")
    tables, pros, capital, cash_intelligence = tearsheet.load_data()

    companies = tables["companies"].copy()
    profit_loss = tables["profitandloss"].copy()

    companies["id"] = companies["id"].astype(str)
    profit_loss["company_id"] = profit_loss["company_id"].astype(str)

    # Count annual financial years, excluding TTM.
    profit_loss["year_numeric"] = pd.to_numeric(
        profit_loss["year"], errors="coerce"
    )

    annual_data = profit_loss.dropna(subset=["year_numeric"])

    annual_counts = (
        annual_data.groupby("company_id")["year_numeric"]
        .nunique()
        .to_dict()
    )

    generated = []
    skipped = []
    failed = []
    small_files = []

    print("\nGENERATING COMPANY TEARSHEETS...")

    for _, company in companies.iterrows():
        company_id = str(company["id"])
        years_available = annual_counts.get(company_id, 0)

        if years_available < 3:
            skipped.append((company_id, years_available))
            continue

        try:
            tearsheet.create_tearsheet(
                company_id,
                tables,
                pros,
                capital,
                cash_intelligence,
            )

            pdf_path = COMPANY_OUTPUT / f"{company_id}_tearsheet.pdf"

            if pdf_path.exists():
                size_kb = pdf_path.stat().st_size / 1024

                if size_kb >= 30:
                    generated.append((company_id, size_kb))
                    print(
                        f"CREATED: {company_id}_tearsheet.pdf "
                        f"({size_kb:.1f} KB)"
                    )
                else:
                    small_files.append((company_id, size_kb))
                    print(
                        f"WARNING: {company_id} PDF is below 30 KB"
                    )
            else:
                failed.append((company_id, "PDF file not found"))

        except Exception as exc:
            failed.append((company_id, str(exc)))
            print(f"FAILED: {company_id}: {exc}")

    # --------------------------------------------------
    # GENERATE 10 BROAD-SECTOR REPORTS + OVERVIEW
    # --------------------------------------------------

    print("\nGENERATING SECTOR REPORTS...")

    connection = sqlite3.connect(DB_PATH)

    sector_data = pd.read_sql_query(
        """
        SELECT
            s.company_id,
            s.broad_sector,
            s.sub_sector,
            s.index_weight_pct,
            c.company_name
        FROM sectors s
        LEFT JOIN companies c
            ON CAST(s.company_id AS TEXT) = CAST(c.id AS TEXT)
        ORDER BY s.broad_sector, c.company_name
        """,
        connection,
    )

    connection.close()

    sector_data["broad_sector"] = (
        sector_data["broad_sector"].fillna("Unclassified")
    )

    sector_names = sorted(
        sector_data["broad_sector"].unique().tolist()
    )

    sector_reports_created = []

    for sector_name in sector_names:
        sector_companies = sector_data[
            sector_data["broad_sector"] == sector_name
        ].copy()

        safe_name = (
            sector_name.lower()
            .replace("&", "and")
            .replace(" ", "_")
            .replace("/", "_")
        )

        pdf_path = SECTOR_OUTPUT / f"{safe_name}_sector_report.pdf"

        try:
            create_sector_pdf(
                sector_name,
                sector_companies,
                pdf_path,
            )

            sector_reports_created.append(pdf_path)
            print(
                f"CREATED: {pdf_path.name} "
                f"({len(sector_companies)} companies)"
            )

        except Exception as exc:
            print(f"SECTOR REPORT FAILED: {sector_name}: {exc}")

    # All-sector overview
    overview_path = SECTOR_OUTPUT / "all_sector_overview.pdf"

    try:
        create_sector_pdf(
            "Nifty 100 - All Sector Overview",
            sector_data,
            overview_path,
        )
        sector_reports_created.append(overview_path)
        print("CREATED: all_sector_overview.pdf")

    except Exception as exc:
        print(f"OVERVIEW FAILED: {exc}")

    # --------------------------------------------------
    # FINAL SUMMARY
    # --------------------------------------------------

    print("\n" + "=" * 55)
    print("DAY 34 BATCH GENERATION SUMMARY")
    print("=" * 55)

    print(f"Companies in database: {len(companies)}")
    print(f"Company PDFs >= 30 KB: {len(generated)}")
    print(f"Skipped (< 3 years): {len(skipped)}")
    print(f"Failed company PDFs: {len(failed)}")
    print(f"Company PDFs below 30 KB: {len(small_files)}")

    print(f"\nBroad sectors found: {len(sector_names)}")
    print(f"Sector-related PDFs created: {len(sector_reports_created)}")

    print(f"\nCompany PDF folder: {COMPANY_OUTPUT}")
    print(f"Sector PDF folder: {SECTOR_OUTPUT}")

    if skipped:
        print("\nSKIPPED COMPANIES:")
        for company_id, years in skipped:
            print(f"{company_id}: {years} annual years")

    if failed:
        print("\nFAILED COMPANIES:")
        for company_id, error in failed:
            print(f"{company_id}: {error}")

    if small_files:
        print("\nPDFs BELOW 30 KB:")
        for company_id, size in small_files:
            print(f"{company_id}: {size:.1f} KB")

    if (
        len(generated) == 92
        and len(sector_reports_created) == 11
        and not failed
        and not small_files
    ):
        print("\nALL DAY 34 GENERATION CHECKS PASSED.")
    else:
        print("\nREVIEW THE COUNTS ABOVE BEFORE SIGN-OFF.")


if __name__ == "__main__":
    main()
