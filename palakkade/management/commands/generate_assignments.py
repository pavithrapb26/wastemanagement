

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

from palakkade.services.auto_assignment import generate_daily_assignments
from palakkade.models import Official

User = get_user_model()

class Command(BaseCommand):
    help = "Generate daily GIS work assignments"

    def handle(self, *args, **options):
        official = Official.objects.first()

        if not official:
            self.stdout.write(self.style.ERROR("No official found"))
            return

        count = generate_daily_assignments(official)

        self.stdout.write(
            self.style.SUCCESS(
                f"Assignments generated successfully: {count}"
            )
        )
