"""Downloadable PDF assessment report generator powered by ReportLab."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image as RLImage
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.schemas.risk import RiskAssessmentResponse

LOGO_PATH = Path(__file__).resolve().parent.parent / "assets" / "disastero-mark.png"


def build_assessment_pdf(assessment: RiskAssessmentResponse) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"DISASTERO Report - {assessment.location.location_name}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DLTitle",
        parent=styles["Heading1"],
        fontSize=17,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=4,
    )
    h2_style = ParagraphStyle(
        "DLH2",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#0369A1"),
        spaceBefore=10,
        spaceAfter=4,
    )
    body = ParagraphStyle(
        "DLBody",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1E293B"),
    )
    small = ParagraphStyle(
        "DLSmall",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#475569"),
    )

    story: list[Any] = []
    title_block = [
        Paragraph("DISASTERO — Risk & Preparedness Intelligence Report", title_style),
        Paragraph(
            f"Assessment ID: <b>{assessment.assessment_id}</b> | Timestamp: {assessment.assessment_timestamp}",
            small,
        ),
    ]
    if LOGO_PATH.exists():
        hdr_tbl = Table(
            [[RLImage(str(LOGO_PATH), width=16 * mm, height=16 * mm), title_block]],
            colWidths=[20 * mm, 154 * mm],
        )
        hdr_tbl.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(hdr_tbl)
    else:
        story.extend(title_block)
    story.append(Spacer(1, 6))

    # Disclaimer banner
    disc_table = Table(
        [[Paragraph(f"<b>IMPORTANT NOTICE:</b> {assessment.disclaimer}", small)]],
        colWidths=[174 * mm],
    )
    disc_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FEF3C7")),
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#D97706")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(disc_table)
    story.append(Spacer(1, 8))

    # Summary Table
    story.append(Paragraph("1. Location & Assessment Overview", h2_style))
    score_display = (
        f"{assessment.risk_index} / 100 ({assessment.risk_category})"
        if assessment.risk_index is not None
        else "Insufficient Data (Score Withheld)"
    )
    summary_rows = [
        ["Location", f"{assessment.location.location_name}, {assessment.location.district}, {assessment.location.state}"],
        ["Coordinates", f"{assessment.location.latitude:.4f}, {assessment.location.longitude:.4f}"],
        ["Disaster Type", f"{assessment.disaster_type.upper()} ({assessment.hazard_support_status})"],
        ["Assessment Mode", assessment.assessment_mode.replace("_", " ").title()],
        ["Risk Indicator", score_display],
        ["Data Coverage", f"{int(assessment.data_coverage.coverage_score * 100)}% ({assessment.data_coverage.status})"],
        ["Model Version", assessment.model_version],
    ]
    t = Table(summary_rows, colWidths=[45 * mm, 129 * mm])
    t.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(t)

    if assessment.sub_scores:
        story.append(Paragraph("2. Component Breakdown (Non-Probability Indicators)", h2_style))
        sub_rows = [
            ["Hazard & Weather Indicator", f"{assessment.sub_scores.hazard_weather_score} / 100"],
            ["Historical Pattern Indicator", f"{assessment.sub_scores.historical_pattern_score} / 100"],
            ["Vulnerability Indicator", f"{assessment.sub_scores.vulnerability_score} / 100"],
            ["Population Exposure Indicator", f"{assessment.sub_scores.exposure_score} / 100"],
        ]
        st = Table(sub_rows, colWidths=[85 * mm, 89 * mm])
        st.setStyle(
            TableStyle(
                [
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F8FAFC")),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(st)

    story.append(Paragraph("3. Explainable Contributing Factors", h2_style))
    if assessment.contributing_factors:
        for f in assessment.contributing_factors[:6]:
            story.append(
                Paragraph(
                    f"• <b>{f.label}</b> ({f.direction.replace('_', ' ')} | SHAP/Contrib {f.contribution:+.3f}): {f.explanation}",
                    body,
                )
            )
    else:
        story.append(Paragraph("No quantitative factor attributions generated due to insufficient coverage.", body))

    story.append(Paragraph("4. Historical Evidence & Provenance", h2_style))
    if assessment.historical_references:
        for ev in assessment.historical_references[:5]:
            tag = "Synthetic (Seed 42)" if ev.is_synthetic else "Verified Historical Record"
            story.append(
                Paragraph(
                    f"• {ev.event_date} — <b>{ev.event_type.title()}</b> ({ev.severity.upper()}, score {ev.severity_score}) [{tag}] — {ev.source}",
                    body,
                )
            )
    else:
        story.append(Paragraph("No matching historical events recorded in dataset for this hazard/location.", body))

    story.append(Paragraph("5. Recommended General Preparedness Actions", h2_style))
    for rec in assessment.preparedness_recommendations:
        story.append(Paragraph(f"• {rec}", body))

    story.append(Paragraph("6. Missing Data, Sources & Limitations", h2_style))
    for lim in assessment.limitations:
        story.append(Paragraph(f"• {lim}", small))
    story.append(Paragraph(f"Sources: {', '.join(assessment.source_attribution)}", small))

    doc.build(story)
    return buf.getvalue()
