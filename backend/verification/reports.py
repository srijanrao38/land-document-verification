from html import escape
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .services.signing import verification_seal


def _text(value) -> str:
    return escape(str(value if value not in (None, "") else "Not available"))


def _footer(canvas, document):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#c9d1cb"))
    canvas.line(18 * mm, 13 * mm, A4[0] - 18 * mm, 13 * mm)
    canvas.setFillColor(colors.HexColor("#66736a"))
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(18 * mm, 8.5 * mm, "Dhara Verify - Decision support only")
    canvas.drawRightString(A4[0] - 18 * mm, 8.5 * mm, f"Page {document.page}")
    canvas.restoreState()


def build_verification_report(job) -> bytes:
    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=20 * mm,
        title=f"Land document verification {job.id}",
        author="Dhara Verify",
    )
    base = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle", parent=base["Title"], fontName="Helvetica-Bold", fontSize=20,
        leading=24, textColor=colors.HexColor("#173d29"), spaceAfter=3 * mm,
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle", parent=base["Normal"], fontSize=8.5, leading=11,
        textColor=colors.HexColor("#657269"), spaceAfter=6 * mm,
    )
    section_style = ParagraphStyle(
        "Section", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=11,
        leading=14, textColor=colors.HexColor("#173d29"), spaceBefore=4 * mm, spaceAfter=2 * mm,
    )
    cell_style = ParagraphStyle("Cell", parent=base["Normal"], fontSize=8.3, leading=11, wordWrap="CJK")
    label_style = ParagraphStyle("Label", parent=cell_style, fontName="Helvetica-Bold", textColor=colors.HexColor("#33463a"))
    note_style = ParagraphStyle("Note", parent=base["Italic"], fontSize=8, leading=11, textColor=colors.HexColor("#5c685f"))
    seal_style = ParagraphStyle("Seal", parent=cell_style, fontName="Courier", fontSize=7, leading=9, wordWrap="CJK")

    result = job.result or {}
    fields = job.extracted_fields or {}
    knowledge = result.get("knowledge_base") or {}
    fraud = result.get("fraud") or {}
    ledger = result.get("blockchain") or {}
    decision = result.get("decision") or {}
    verdict = str(result.get("verdict", job.status)).replace("_", " ").title()

    def P(value, style=cell_style):
        return Paragraph(_text(value), style)

    summary_rows = [
        [P("Verification status", label_style), P(verdict), P("Decision confidence", label_style), P(f"{float(result.get('confidence', 0)) * 100:.1f}%")],
        [P("Owner name", label_style), P(fields.get("owner_name") or "Not extracted"), P("Survey number", label_style), P(fields.get("survey_number") or "Not extracted")],
        [P("Village", label_style), P(fields.get("village") or "Not extracted"), P("Land area", label_style), P(fields.get("land_area") or "Not extracted")],
        [P("Trusted similarity", label_style), P(f"{float(knowledge.get('similarity', 0)) * 100:.1f}%"), P("Fraud risk", label_style), P(f"{float(fraud.get('score', 0)) * 100:.1f}% ({fraud.get('level', 'unknown')})")],
    ]
    summary = Table(summary_rows, colWidths=[35 * mm, 45 * mm, 35 * mm, 45 * mm], repeatRows=0)
    summary.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f4f6f2")),
        ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#c6cec8")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))

    evidence_rows = [[P("Evidence", label_style), P("Status / score", label_style), P("Engine", label_style)]]
    evidence_rows.extend([
        [P("OCR"), P(f"{float(result.get('ocr', {}).get('confidence', 0)) * 100:.1f}%"), P(result.get("ocr", {}).get("engine"))],
        [P("Trusted knowledge base"), P("Matched" if knowledge.get("matched") else "Not matched"), P("field_similarity")],
        [P("Ledger hash"), P("Verified" if ledger.get("verified") is True else "Not found" if ledger.get("verified") is False else "Unavailable"), P(ledger.get("backend"))],
        [P("Duplicate ownership"), P("Possible duplicate" if result.get("duplicate_ownership", {}).get("detected") else result.get("duplicate_ownership", {}).get("status", "not run")), P(result.get("duplicate_ownership", {}).get("engine"))],
        [P("Boundary"), P(result.get("boundary", {}).get("status", "not run").replace("_", " ")), P(result.get("boundary", {}).get("engine"))],
    ])
    evidence = Table(evidence_rows, colWidths=[55 * mm, 50 * mm, 55 * mm], repeatRows=1)
    evidence.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dfe9e1")),
        ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#c6cec8")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))

    signal_messages = [item.get("message", str(item)) if isinstance(item, dict) else str(item) for item in (fraud.get("signals") or [])]
    reason_messages = decision.get("reasons") or []
    limitations = result.get("limitations") or []
    story = [
        Paragraph("Land Document Verification Report", title_style),
        Paragraph(f"Verification ID: {_text(job.id)} | Pipeline: {_text(job.pipeline_version)} | Completed: {_text(job.completed_at.isoformat() if job.completed_at else None)}", subtitle_style),
        summary,
        Paragraph("Verification evidence", section_style),
        evidence,
        Paragraph("Decision basis", section_style),
        Paragraph("<br/>".join(f"- {_text(item)}" for item in (reason_messages or ["No decision reason recorded"])), cell_style),
        Paragraph("Review signals", section_style),
        Paragraph("<br/>".join(f"- {_text(item)}" for item in (signal_messages or ["No rule-based risk signals"])), cell_style),
        Paragraph("Integrity and provenance", section_style),
        KeepTogether(Table([
            [P("Document SHA-256", label_style), P(job.content_hash, seal_style)],
            [P("Ledger transaction", label_style), P(ledger.get("transaction_id") or "Not found", seal_style)],
            [P("Application integrity seal", label_style), P(verification_seal(job), seal_style)],
        ], colWidths=[45 * mm, 115 * mm], style=TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#c6cec8")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))),
        Spacer(1, 4 * mm),
        Paragraph("Runtime limitations: " + "; ".join(_text(item) for item in limitations), note_style),
        Spacer(1, 2 * mm),
        Paragraph(
            "This report is decision support based on the configured trusted dataset. "
            "The application integrity seal detects changes to this system record; it is not a government digital signature, title certificate, or legal opinion.",
            note_style,
        ),
    ]
    document.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return output.getvalue()
