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

def generate_pdf(filename):
    doc = SimpleDocTemplate(filename, pagesize=letter, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=72)
    styles = getSampleStyleSheet()
    
    # Custom styles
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
        fontSize=12,
        leading=16,
        spaceAfter=15,
        alignment=4 # Justify
    )
    
    bold_center_style = ParagraphStyle(
        'BoldCenter',
        parent=styles['Normal'],
        fontSize=12,
        leading=16,
        alignment=1, # Center
        spaceAfter=15,
        fontName='Helvetica-Bold'
    )

    story = []
    
    # Title
    story.append(Paragraph("<b>SALE DEED</b>", title_style))
    story.append(Spacer(1, 12))
    
    # Articles
    story.append(Paragraph(
        "<b>ARTICLES OF THIS SALE DEED</b> is made and entered into at Panvel on this ...... day of February 2021",
        body_style
    ))
    
    story.append(Paragraph("<b><u>BETWEEN</u></b>", bold_center_style))
    
    story.append(Paragraph(
        "<b>MR. RAMLAL PEMARAM GODARA</b>, Age 39years, <b>PAN CARD NO. BEMPG1178Q</b>, UID: 864011121835 Indian Inhabitant, having address at: A/P CHOPRA, PALI PIONCOD- 306104, RAJASTHAN. hereinafter referred to as <b>\"THE SELLER\"</b> (which expression shall unless it be repugnant to the context or meaning thereof and to mean and deemed to include his heirs, executors, administrators and assigns) <b>THE PARTY OF THE FIRST PART.</b>",
        body_style
    ))
    
    story.append(Paragraph("<b><u>AND</u></b>", bold_center_style))
    
    story.append(Paragraph(
        "<b>MR. BHARATSINGH HAKIMSINGH RAJPUT</b>, Age 45 years, <b>PAN CARD NO. AKZPR7280G</b>, UID: 485254893776 Indian Inhabitant, having address at SAI SAGAR APARTMENT, PLOT NO -8/10, SHOP NO -05, SECTOR-23, JUINAGAR NAVI MUMBAI -PINCODE-400706 MAHARASHTRA. hereinafter called <b>\"THE PURCHASER\"</b> (which expression shall unless it be repugnant to the context or meaning thereof be deemed to mean and include his heirs, executors, administrators and assigns) <b>THE PARTY OF THE SECOND PART.</b>",
        body_style
    ))
    
    story.append(Paragraph(
        "AND WHEREAS: <b>THE SELLER</b> is absolutely seized and possessed of or otherwise well and sufficiently entitled to the <b>FLAT NO-301, 3RD FLOOR, OM BUILDING, PLOT NO -232, SECTOR-17, ULWE NAVI MUMBAI, PIN CODE-410206 MAHARASHTRA</b>. ADMEASURES AREA <b>32.413 SQ METER CARPET AREA</b> AND ALONG WITH 4.654 SQ METER AS A FLOOR BASE / FB AND 4.665 SQ METER AS A TERRACE AREA. And is fully seized and possessed of the necessary documents relating thereto.",
        body_style
    ))
    
    doc.build(story)
    print(f"PDF successfully generated at: {filename}")

def seed_db(pdf_path):
    # Check if a document with survey number 232 already exists
    survey_no = "232"
    
    # Read the generated PDF bytes to save in DB
    with open(pdf_path, 'rb') as f:
        pdf_bytes = f.read()
        
    doc, created = TrustedDocument.objects.update_or_create(
        survey_number=survey_no,
        defaults={
            "document_type": "rtc",
            "source_file": ContentFile(pdf_bytes, name="genesis_plot_232.pdf"),
            "owner_name": "Ramlal Pemaram Godara",
            "village": "Ulwe Navi Mumbai",
            "taluk": "Panvel",
            "district": "Navi Mumbai",
            "land_area": "32.413 Sq Mt",
            "is_active": True
        }
    )
    
    if created:
        print(f"Seeded baseline genesis TrustedDocument for Plot {survey_no} owned by Ramlal Pemaram Godara.")
    else:
        print(f"Updated baseline genesis TrustedDocument for Plot {survey_no} owned by Ramlal Pemaram Godara.")

if __name__ == "__main__":
    pdf_output = Path("C:/Users/SRIJAN S RAO/.gemini/antigravity/brain/73a8b922-456b-40e2-8afc-4232d563a9b6/artifacts/sale_deed_ramlal.pdf")
    pdf_output.parent.mkdir(parents=True, exist_ok=True)
    generate_pdf(str(pdf_output))
    seed_db(str(pdf_output))
