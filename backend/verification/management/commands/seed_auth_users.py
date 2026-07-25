from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from verification.models import UserProfile


class Command(BaseCommand):
    help = "Seed demo accounts for Lawyer and Sub-Registrar roles"

    def handle(self, *args, **options):
        users_data = [
            {
                "username": "advocate_rajesh",
                "password": "password123",
                "email": "rajesh.advocate@karnataka.gov.in",
                "full_name": "Adv. Rajesh Kumar",
                "role": "lawyer",
                "official_id": "LAW-8821",
            },
            {
                "username": "registrar_sharma",
                "password": "password123",
                "email": "subregistrar.blr@karnataka.gov.in",
                "full_name": "S. K. Sharma (Sub-Registrar)",
                "role": "sub_registrar",
                "official_id": "REG-01",
            },
        ]

        for data in users_data:
            user, created = User.objects.get_or_create(
                username=data["username"],
                defaults={"email": data["email"]}
            )
            user.set_password(data["password"])
            user.email = data["email"]
            user.save()

            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.role = data["role"]
            profile.full_name = data["full_name"]
            profile.official_id = data["official_id"]
            profile.save()

            status_str = "Created" if created else "Updated"
            self.stdout.write(self.style.SUCCESS(f"{status_str} demo user: {data['username']} ({data['role']})"))
