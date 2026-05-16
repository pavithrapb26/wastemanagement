import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models import WorkSubmission

print("Starting debug script...")
qs = WorkSubmission.objects.filter(status="SUBMITTED").filter(work_schedule__official_id="4")
print("Regular query found:", qs.count())

submitted_tasks = qs.select_related(
    "employee",
    "work_schedule",
    "work_schedule__cluster",
    "work_schedule__landmark",
)

try:
    count = len(list(submitted_tasks))
    print(f"Select-related query found: {count}")
    
    if count > 0:
        t = list(submitted_tasks)[0]
        print(f"First task ID: {t.id}")
except Exception as e:
    print(f"Error evaluating qs: {e}")
