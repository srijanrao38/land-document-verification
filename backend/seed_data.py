import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from verification.models import TrustedDocument

# Create superuser if it doesn't exist
User = get_user_model()
if not User.objects.filter(username="admin").exists():
    User.objects.create_superuser("admin", "admin@example.com", "adminpass")
    print("Superuser 'admin' created (password: adminpass)")
else:
    print("Superuser 'admin' already exists")

# Create a sample trusted document if none exists
if TrustedDocument.objects.count() == 0:
    TrustedDocument.objects.create(
        document_type="rtc",
        source_file=ContentFile(b"%PDF-1.4\nsample trusted document bytes", name="trusted.pdf"),
        owner_name="Ramesh Gowda",
        survey_number="45",
        village="Mandya",
        land_area="3 Acres",
        is_active=True
    )
    print("Sample trusted document created for Ramesh Gowda")
else:
    print("Trusted documents already exist in DB")
