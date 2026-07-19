import hashlib
import hmac
import json
from html import escape
from io import BytesIO

from django.conf import settings
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from verification.models import LedgerEntry


def _text(value) -> str:
    return escape(str(value if value not in (None, "") else "Not available"))


def _footer(canvas, document):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#c9d1cb"))
    canvas.line(18 * mm, 13 * mm, A4[0] - 18 * mm, 13 * mm)
    canvas.setFillColor(colors.HexColor("#66736a"))
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(18 * mm, 8.5 * mm, "LandGuard AI - Decision support only")
    canvas.drawRightString(A4[0] - 18 * mm, 8.5 * mm, f"Page {document.page}")
    canvas.restoreState()


def transfer_seal(request) -> str:
    payload = json.dumps({
        "id": str(request.id),
        "hash": request.content_hash,
        "result": request.verification_result,
        "completed_at": request.completed_at.isoformat() if request.completed_at else None,
    }, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hmac.new(settings.SECRET_KEY.encode("utf-8"), payload, hashlib.sha256).hexdigest()


def build_ownership_transfer_verification_report(request) -> bytes:
    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=20 * mm,
        title=f"Ownership Transfer Report {request.id}",
        author="LandGuard AI",
    )
    base = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle", parent=base["Title"], fontName="Helvetica-Bold", fontSize=18,
        leading=22, textColor=colors.HexColor("#173d29"), spaceAfter=3 * mm,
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

    result = request.verification_result or {}
    status_label = str(request.get_status_display())

    def P(value, style=cell_style):
        return Paragraph(_text(value), style)

    # 1. Summary details table
    summary_rows = [
        [P("Transfer Request ID", label_style), P(str(request.id)), P("Request Status", label_style), P(status_label)],
        [P("Survey Number", label_style), P(request.survey_number), P("Verification Score", label_style), P(f"{result.get('verification_score', 0.0):.1f}%")],
        [P("Proposed Seller", label_style), P(request.seller_name), P("Intended Buyer", label_style), P(request.buyer_name)],
        [P("OCR Confidence", label_style), P(f"{result.get('ocr_confidence', 0.0) * 100:.1f}%"), P("Fraud Risk Score", label_style), P(f"{result.get('fraud_score', 0.0):.1f}%")],
    ]

    summary = Table(summary_rows, colWidths=[40 * mm, 45 * mm, 40 * mm, 45 * mm], repeatRows=0)
    summary.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f4f6f2")),
        ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#c6cec8")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))

    # 2. AI Validation Checklist
    anomalies = result.get("fraud_anomalies") or []
    anomaly_text = "; ".join(anomalies) if anomalies else "None detected"

    checklist_rows = [
        [P("Verification Check", label_style), P("Result / Findings", label_style)],
        [P("Ownership Eligibility"), P("Passed (Seller is current registered owner)" if result.get("seller_matched") else f"Failed (Registered owner: {result.get('current_owner')})")],
        [P("OCR Processing"), P(f"Completed using {result.get('ocr_engine', 'Standard Extraction')}")],
        [P("Anomaly / Fraud Check"), P(f"Scored {result.get('fraud_score', 0.0):.1f}%. Flags: {anomaly_text}")],
    ]
    checklist = Table(checklist_rows, colWidths=[50 * mm, 120 * mm], repeatRows=1)
    checklist.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dfe9e1")),
        ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#c6cec8")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))

    # 3. Blockchain Anchoring Block info (only if approved/has ledger block)
    ledger_rows = [
        [P("Block Attribute", label_style), P("Value", label_style)]
    ]

    ledger_entry = LedgerEntry.objects.filter(content_hash=request.content_hash).first()
    if ledger_entry:
        ledger_rows.extend([
            [P("Blockchain Transaction ID"), P(ledger_entry.transaction_id)],
            [P("Anchored Document Hash"), P(ledger_entry.content_hash)],
            [P("Previous Block Hash"), P(ledger_entry.previous_block_hash or "Genesis Link")],
            [P("Registrar ID Reference"), P(ledger_entry.registrar_id or "Not Recorded")],
            [P("Anchoring Timestamp"), P(ledger_entry.created_at.strftime("%Y-%m-%d %H:%M:%S UTC"))],
        ])
    else:
        ledger_rows.append([P("Ledger Block Info"), P("This transaction has not yet been approved or anchored to the blockchain.")])

    ledger_table = Table(ledger_rows, colWidths=[55 * mm, 115 * mm], repeatRows=1)
    ledger_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
        ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#cbd5e1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))

    # 4. Integrity Seal
    seal = transfer_seal(request)
    seal_table = Table([[P("Verification Integrity Seal", label_style), P(seal, seal_style)]], colWidths=[45 * mm, 125 * mm])
    seal_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
        ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#e2e8f0")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))

    story = [
        Paragraph("LandGuard AI", subtitle_style),
        Paragraph("Ownership Transfer Verification Report", title_style),
        Paragraph("This document provides automated AI verification results and registrar audit records for the proposed land ownership transfer. It is designed for integrity checking and does not constitute a legal property deed.", subtitle_style),
        Spacer(1, 4 * mm),
        Paragraph("1. Transfer Request Overview", section_style),
        summary,
        Spacer(1, 6 * mm),
        Paragraph("2. AI Verification Assessment", section_style),
        checklist,
        Spacer(1, 6 * mm),
        Paragraph("3. Immutable Ledger Status", section_style),
        ledger_table,
        Spacer(1, 6 * mm),
        Paragraph("4. Registrar Approval Audit", section_style),
        Paragraph(f"<b>Registrar Notes:</b> {request.registrar_notes or 'No registrar comments entered.'}", cell_style),
        Spacer(1, 4 * mm),
        KeepTogether([
            Paragraph("System Integrity Information", section_style),
            Paragraph("The seal below is generated mathematically based on the transfer payload and the application secret key. Any modifications to this document can be detected by verifying the seal.", note_style),
            Spacer(1, 2 * mm),
            seal_table,
        ]),
    ]

    document.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return output.getvalue()
