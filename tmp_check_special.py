import os
import django
import sys

# Set up Django environment
sys.path.append(r'c:\pavithra\django project\palakkadewastemanagement')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palakkadewastemanagement.settings')
django.setup()

from palakkade.models_special import SpecialWork, SpecialWorkSubmission
from palakkade.models import Employee, Official

print("--- Special Work Check ---")
works = SpecialWork.objects.all().order_by('-created_at')[:10]
for w in works:
    print(f"ID: {w.id}, Employee: {w.employee.user.username}, Officer: {w.official.user.username if w.official else 'N/A'}, Status: {w.status}, Date: {w.date}")
    try:
        sub = SpecialWorkSubmission.objects.get(special_work=w)
        print(f"  -> Submission ID: {sub.id}, Submitted At: {sub.submitted_at}")
    except SpecialWorkSubmission.DoesNotExist:
        print("  -> No submission found")

print("\n--- Summary of SUBMITTED Special Work ---")
submitted = SpecialWork.objects.filter(status='SUBMITTED')
print(f"Count: {submitted.count()}")
for s in submitted:
    print(f"Work ID: {s.id}, Employee: {s.employee.user.username}, Assigned Official: {s.official.user.username}")

print("\n--- Officials with 'Health Inspector' or 'Chief Officer' designation ---")
officials = Official.objects.filter(designation__in=['Health Inspector', 'Chief Officer'])
for o in officials:
    print(f"Username: {o.user.username}, Designation: {o.designation}")
