import os
import sys
from pathlib import Path
from django.core.files.base import ContentFile

# Setup Django path and settings
WORKSPACE_BACKEND = Path("d:/land-doc/backend").resolve()
sys.path.insert(0, str(WORKSPACE_BACKEND))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
django.setup()

from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from verification.models import TrustedDocument

def generate_rtc_pdf(filename):
    doc = SimpleDocTemplate(filename, pagesize=letter, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=72)
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'TitleStyle',
        parent=styles['Heading1'],
        alignment=1, # Center
        spaceAfter=15
    )
    
    body_style = ParagraphStyle(
        'BodyStyle',
        parent=styles['BodyText'],
        fontSize=11,
        leading=15,
        spaceAfter=10
    )

    story = []
    
    story.append(Paragraph("<b>GOVERNMENT OF KARNATAKA - REVENUE DEPARTMENT</b>", title_style))
    story.append(Paragraph("<b>COMPUTER GENERATED LAND RECORD (RTC)</b>", title_style))
    story.append(Spacer(1, 10))
    
    story.append(Paragraph("RTC Number: RTC-BLR-SMP-10001", body_style))
    story.append(Paragraph("Year: 2025-26", body_style))
    story.append(Paragraph("Date of Issue: 15-08-2025", body_style))
    
    story.append(Paragraph("District: Bangalore Rural", body_style))
    story.append(Paragraph("Taluk:<br/>Hobli:<br/>Village:<br/>Nelamangala<br/>Tyamagondlu<br/>Hulivagu", body_style))
    story.append(Spacer(1, 10))
    
    story.append(Paragraph("<b>A - LAND DETAILS</b>", styles['Heading2']))
    story.append(Paragraph("Survey Number: 189/3", body_style))
    story.append(Paragraph("Hissa Number: 2", body_style))
    story.append(Paragraph("Land Area: 1 Acre 15 Guntas", body_style))
    story.append(Paragraph("Land Type: Agricultural", body_style))
    story.append(Paragraph("Property ID: PID-77615", body_style))
    story.append(Paragraph("Khata Number: KH-10215", body_style))
    story.append(Spacer(1, 10))
    
    story.append(Paragraph("<b>B - OWNER DETAILS</b>", styles['Heading2']))
    story.append(Paragraph("Owner Name RAMLAL GODARA Share", body_style))
    story.append(Paragraph("Father's Name: PEMARAM GODARA", body_style))
    story.append(Paragraph("Address: #123, Main Road, New Layout, Hulivajore Rural Dist. - 562132", body_style))
    story.append(Spacer(1, 10))
    
    story.append(Paragraph("<b>C - MUTATION DETAILS</b>", styles['Heading2']))
    story.append(Paragraph("Mutation Number: MR-2001", body_style))
    story.append(Paragraph("Nature of Mutation: Inheritance", body_style))
    story.append(Paragraph("Registration Number REG-581235", body_style))
    story.append(Spacer(1, 10))
    
    doc.build(story)
    print(f"RTC PDF successfully generated at: {filename}")

def generate_sale_deed_pdf(filename):
    doc = SimpleDocTemplate(filename, pagesize=letter, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=72)
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'TitleStyle',
        parent=styles['Heading1'],
        alignment=1, # Center
        spaceAfter=20,
        underline=True
    )
    
    body_style = ParagraphStyle(
        'BodyStyle',
        parent=styles['BodyText'],
        fontSize=11,
        leading=15,
        spaceAfter=12,
        alignment=4 # Justify
    )
    
    bold_center_style = ParagraphStyle(
        'BoldCenter',
        parent=styles['Normal'],
        fontSize=11,
        leading=15,
        alignment=1, # Center
        spaceAfter=12,
        fontName='Helvetica-Bold'
    )

    story = []
    
    story.append(Paragraph("<b>SALE DEED</b>", title_style))
    story.append(Spacer(1, 12))
    
    story.append(Paragraph(
        "<b>ARTICLES OF THIS SALE DEED</b> is made and entered into at Panvel on this ...... day of February 2021",
        body_style
    ))
    
    story.append(Paragraph("<b><u>BETWEEN</u></b>", bold_center_style))
    
    story.append(Paragraph(
        "<b>MR. RAMLAL GODARA</b>, Age 39 years, <b>PAN CARD NO. BEMPG1178Q</b>, UID: 864011121835 Indian Inhabitant, having address at: A/P CHOPRA, PALI [new PINCODE- 306104], RAJASTHAN. hereinafter referred to as <b>\"THE SELLER\"</b> THE PARTY OF THE FIRST PART.",
        body_style
    ))
    
    story.append(Paragraph("<b><u>AND</u></b>", bold_center_style))
    
    story.append(Paragraph(
        "<b>MR. RAJU</b>, Age 43 years, <b>PAN CARD NO. ABCDE1234F</b>, UID: 123456789012 Indian Inhabitant having address at: 5, SHANTI NAGAR, RAJKOT, GUJARAT-360001. hereinafter called <b>\"THE PURCHASER\"</b> THE PARTY OF THE SECOND PART.",
        body_style
    ))
    
    story.append(Paragraph(
        "AND WHEREAS: <b>THE SELLER</b> is absolutely seized and possessed of or otherwise well and sufficiently entitled to the <b>FLAT NO-301, 3RD FLOOR, OM BUILDING, PLOT NO -232, SECTOR-17, ULWE NAVI MUMBAI, PIN CODE-410206 MAHARASHTRA</b>. ADMEASURES AREA <b>32.413 SQ METER CARPET AREA</b> AND ALONG WITH 4.654 SQ METER AS A FLOOR BASE / FB AND 4.665 SQ METER AS A TERRACE AREA. And is fully seized and possessed of the necessary documents relating thereto.",
        body_style
    ))
    
    doc.build(story)
    print(f"Sale Deed PDF successfully generated at: {filename}")

def seed_db(rtc_pdf_path):
    survey_no = "189/3"
    
    with open(rtc_pdf_path, 'rb') as f:
        pdf_bytes = f.read()
        
    doc, created = TrustedDocument.objects.update_or_create(
        survey_number=survey_no,
        defaults={
            "document_type": "rtc",
            "source_file": ContentFile(pdf_bytes, name="genesis_rtc_189_3.pdf"),
            "owner_name": "RAMLAL GODARA",
            "village": "Hulivagu",
            "taluk": "Nelamangala",
            "district": "Bangalore Rural",
            "land_area": "1 Acre 15 Guntas",
            "mutation_number": "MR-2001",
            "registration_number": "REG-581235",
            "is_active": True
        }
    )
    
    if created:
        print(f"Seeded baseline genesis TrustedDocument for Survey {survey_no} owned by RAMLAL GODARA.")
    else:
        print(f"Updated baseline genesis TrustedDocument for Survey {survey_no} owned by RAMLAL GODARA.")

if __name__ == "__main__":
    media_dir = WORKSPACE_BACKEND / "media"
    media_dir.mkdir(exist_ok=True)
    
    rtc_pdf = media_dir / "rtc_hulivagu.pdf"
    deed_pdf = media_dir / "sale_deed_raju.pdf"
    
    generate_rtc_pdf(str(rtc_pdf))
    generate_sale_deed_pdf(str(deed_pdf))
    
    seed_db(str(rtc_pdf))
    
    # Train the knowledge base so the similarity and autoencoder run properly
    print("\nTraining knowledge base...")
    from django.core.management import call_command
    call_command("train_knowledge_base")
    print("Knowledge base trained successfully.")
