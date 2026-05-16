import os
import django
import sys

# Add project root to path if needed (might not be needed if running from root)
sys.path.append(os.getcwd())

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "palakkadewastemanagement.settings")
django.setup()

from palakkade.models import WorkSubmission, CustomUser

print("-" * 30)

# 1. Officers with submitted work
submissions = WorkSubmission.objects.filter(status='SUBMITTED')
officers_with_work = set()
for sub in submissions:
    # Check if employee has an assigned official
    if sub.employee and sub.employee.official:
        officers_with_work.add(f"{sub.employee.official.username} (ID: {sub.employee.official.id})")

print("Officers with pending submitted work:")
if officers_with_work:
    for o in officers_with_work:
        print(f"  • {o}")
else:
    print("  • No pending submissions found.")

print("\n" + "-" * 30)

# 2. Non-Employee Users
# Check ROLE_CHOICES in models.py: ('admin','Admin'), ('official','Official'), ('employee','Employee')
non_employees = CustomUser.objects.exclude(role='employee')
count = non_employees.count()

print(f"Total Users (excluding employees): {count}")
print("List:")
for u in non_employees:
    print(f"  • {u.username} (Role: {u.role}, ID: {u.id})")

print("-" * 30)
