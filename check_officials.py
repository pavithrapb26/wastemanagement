import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models import Official, CustomUser

print("--- Officials and Designations ---")
officials = Official.objects.all().select_related('user')
for off in officials:
    print(f"User: {off.user.username}, Role: {off.user.role}, Designation: '{off.designation}'")

print("\n--- Users without Official Profile ---")
users = CustomUser.objects.filter(role='official').exclude(official__isnull=False)
for u in users:
    print(f"User: {u.username}, Role: {u.role} (NO PROFILE)")
